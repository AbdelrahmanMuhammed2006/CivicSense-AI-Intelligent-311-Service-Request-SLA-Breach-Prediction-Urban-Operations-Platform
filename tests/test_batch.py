import pandas as pd
import pytest

from civicsense.batch import prediction_export, validate_batch


def test_batch_requires_valid_creation_timestamp():
    with pytest.raises(ValueError, match="created_date"):
        validate_batch(pd.DataFrame([{"agency": "DSNY"}]))

    with pytest.raises(ValueError, match="invalid"):
        validate_batch(pd.DataFrame([{"created_date": "not-a-date"}]))


def test_batch_fills_unknown_categories_and_limits_export_fields():
    batch = validate_batch(
        pd.DataFrame(
            [
                {
                    "created_date": "2025-01-01",
                    "agency": None,
                    "latitude": 40.7,
                    "closed_date": "2025-01-20",
                }
            ]
        )
    )
    assert batch.iloc[0]["agency"] == "Unknown"
    exported = prediction_export(
        batch.assign(risk_score=0.4, risk_category="Elevated", score_interpretation="Uncalibrated")
    )
    assert "latitude" not in exported.columns
    assert "closed_date" not in exported.columns
    assert exported.iloc[0]["risk_score"] == 0.4
