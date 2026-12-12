import numpy as np
import pandas as pd
import pytest

from civicsense.assistant import (
    generate_triage_briefing,
    parse_natural_language_triage_query,
)
from civicsense.drift import build_drift_reference, compute_psi, compute_tvd, monitor_drift
from civicsense.explainability import find_counterfactual_interventions
from civicsense.predict import (
    build_ood_reference_stats,
    check_input_ood_flags,
    compute_prediction_telemetry,
)


def test_telemetry_never_calls_an_uncalibrated_score_a_probability():
    uncalibrated = compute_prediction_telemetry(0.82, threshold=0.5)
    calibrated = compute_prediction_telemetry(0.5, calibrated=True)

    assert uncalibrated["risk_tier"] == "CRITICAL"
    assert uncalibrated["breach_probability"] is None
    assert uncalibrated["shannon_entropy"] is None
    assert "UNCALIBRATED" in uncalibrated["confidence_band"]
    assert calibrated["shannon_entropy"] == pytest.approx(1.0)
    assert calibrated["confidence_band"] == "BORDERLINE — HUMAN REVIEW RECOMMENDED"
    with pytest.raises(ValueError, match="between 0 and 1"):
        compute_prediction_telemetry(1.1)


def test_ood_flags_identify_unseen_categories_and_combinations():
    training = pd.DataFrame(
        {
            "agency": ["NYPD", "NYPD", "DSNY"],
            "complaint_type": ["Noise", "Noise", "Sanitation"],
            "borough": ["BROOKLYN", "BROOKLYN", "QUEENS"],
        }
    )
    reference = build_ood_reference_stats(
        training, min_category_count=2, min_joint_count=2
    )
    flags = check_input_ood_flags(
        {
            "agency": "UnknownAgency",
            "complaint_type": "Noise",
            "borough": "BROOKLYN",
        },
        reference,
    )

    assert any("Unseen agency" in flag for flag in flags)
    assert any("Unseen combination" in flag for flag in flags)


def test_query_parser_extracts_filters_and_labels_score_threshold():
    parsed = parse_natural_language_triage_query(
        "Show critical Brooklyn heating tickets after 9 PM on weekends above 70%",
        ["BROOKLYN", "QUEENS"],
        ["Heating", "Noise"],
    )

    assert parsed["borough"] == "BROOKLYN"
    assert parsed["complaint_type"] == "Heating"
    assert parsed["min_risk"] == pytest.approx(0.7)
    assert parsed["hour_range"] == [[21, 23]]
    assert parsed["weekend_only"] is True
    assert parsed["risk_measure"] == "uncalibrated_model_score"


def test_briefing_uses_human_review_and_association_language():
    briefing = generate_triage_briefing(
        {"agency": "NYPD", "complaint_type": "Noise"},
        {"risk_tier": "HIGH", "raw_model_score": 0.62},
        [{"feature": "created_hour", "shap_value": 0.12}],
        [],
    )

    assert briefing["escalation_protocol"] == "Tier-2 Proactive Supervisor Watch"
    assert briefing["reason_codes"][0]["code"] == "RC-01"
    assert "not causal proof" in briefing["scientific_caveat"]
    assert len(briefing["supervisor_action_items"]) == 3


def test_counterfactual_is_governance_notice_not_a_fake_action():
    class Model:
        def predict_proba(self, features):
            return np.asarray([[0.4, 0.6]])

    record = {
        "created_date": "2025-01-01T22:00:00",
        "agency": "NYPD",
        "complaint_type": "Noise",
        "borough": "BROOKLYN",
        "location_type": "Street/Sidewalk",
        "open_data_channel_type": "ONLINE",
    }
    result = find_counterfactual_interventions(Model(), record)

    assert result[0]["changed_feature"] is None
    assert result[0]["baseline_risk"] == result[0]["new_risk"] == 0.6
    assert "no causal risk reduction is claimed" in result[0]["operational_rationale"]


def test_drift_uses_fixed_reference_bins_and_category_tvd():
    reference = pd.DataFrame(
        {"created_hour": [0, 1, 2, 3, 4, 5, 6, 7], "agency": ["A"] * 4 + ["B"] * 4}
    )
    profile = build_drift_reference(
        reference, numeric_features=["created_hour"], categorical_features=["agency"], bins=4
    )
    stable = monitor_drift(reference, profile)
    shifted = monitor_drift(
        pd.DataFrame({"created_hour": [20, 21, 22, 23], "agency": ["C"] * 4}),
        profile,
    )

    assert stable["numeric"]["created_hour"]["psi"] == pytest.approx(0.0)
    assert compute_psi([5, 5], [5, 5]) == pytest.approx(0.0)
    assert compute_tvd({"A": 1}, {"B": 1}) == pytest.approx(1.0)
    assert shifted["overall_severity"] == "CRITICAL DRIFT — RETRAINING ADVISED"
    assert shifted["categorical"]["agency"]["tvd"] > 0
