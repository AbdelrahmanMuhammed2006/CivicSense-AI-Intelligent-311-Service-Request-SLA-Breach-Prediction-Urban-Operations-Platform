"""Prediction helpers using the saved complete preprocessing/model pipeline."""

from __future__ import annotations

from math import isfinite, log2
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from civicsense.config import CATEGORICAL_FEATURES, FEATURE_COLUMNS, MODEL_DIR
from civicsense.data import assert_feature_contract, make_features

DEFAULT_MODEL = MODEL_DIR / "civicsense_pipeline.joblib"


def compute_prediction_telemetry(
    proba: float,
    threshold: float = 0.5,
    calibrated: bool = False,
) -> dict[str, Any]:
    """Describe a score without implying calibration or epistemic certainty.

    Shannon entropy and confidence bands are emitted only when ``proba`` is a
    validated calibrated probability. For the shipped uncalibrated pipeline,
    the helper reports a score tier and explicitly marks probability entropy
    and confidence as unavailable.
    """
    score = float(proba)
    if not isfinite(score) or not 0 <= score <= 1:
        raise ValueError("proba must be a finite value between 0 and 1.")
    if not isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("threshold must be a finite value between 0 and 1.")

    tier = (
        "CRITICAL" if score >= 0.75 else
        "HIGH" if score >= 0.50 else
        "MODERATE" if score >= 0.25 else
        "LOW"
    )
    entropy = (
        0.0
        if score in (0.0, 1.0)
        else -(score * log2(score) + (1 - score) * log2(1 - score))
    )
    if calibrated:
        confidence_band = (
            "HIGH CERTAINTY" if entropy < 0.45 else
            "MODERATE CERTAINTY" if entropy < 0.80 else
            "BORDERLINE — HUMAN REVIEW RECOMMENDED"
        )
    else:
        confidence_band = "UNAVAILABLE — MODEL SCORE IS UNCALIBRATED"

    return {
        "breach_probability": score if calibrated else None,
        "raw_model_score": score,
        "risk_tier": tier,
        "decision_label": (
            "ESCALATE — SLA-BENCHMARK RISK" if score >= threshold else "STANDARD QUEUE"
        ),
        "shannon_entropy": entropy if calibrated else None,
        "score_entropy": entropy,
        "confidence_band": confidence_band,
        "calibrated": calibrated,
        "interpretation": (
            "Entropy describes Bernoulli outcome uncertainty for a calibrated probability; "
            "it is not a standalone measure of epistemic/model uncertainty."
            if calibrated
            else "Tier and score entropy describe an uncalibrated ranking only; they are not "
            "breach probabilities, confidence, or epistemic uncertainty."
        ),
    }


def build_ood_reference_stats(
    training_features: pd.DataFrame,
    min_category_count: int = 25,
    min_joint_count: int = 50,
) -> dict[str, Any]:
    """Create serializable category and joint support counts from training features."""
    if training_features.empty:
        raise ValueError("OOD reference features cannot be empty.")
    if min_category_count < 1 or min_joint_count < 1:
        raise ValueError("OOD support thresholds must be positive.")
    categorical_counts: dict[str, dict[str, int]] = {}
    for column in CATEGORICAL_FEATURES:
        if column in training_features:
            values = training_features[column].fillna("Unknown").astype(str)
            categorical_counts[column] = {
                str(key): int(value)
                for key, value in values.value_counts(dropna=False).items()
            }

    joint_features = [
        column
        for column in ("agency", "complaint_type", "borough")
        if column in training_features
    ]
    joint_counts: dict[str, int] = {}
    if joint_features:
        grouped = (
            training_features[joint_features]
            .fillna("Unknown")
            .astype(str)
            .value_counts(dropna=False)
        )
        joint_counts = {
            "|".join(map(str, key if isinstance(key, tuple) else (key,))): int(value)
            for key, value in grouped.items()
        }
    return {
        "categorical_counts": categorical_counts,
        "joint_features": joint_features,
        "joint_counts": joint_counts,
        "min_category_count": min_category_count,
        "min_joint_count": min_joint_count,
        "reference_rows": len(training_features),
    }


def check_input_ood_flags(
    record: dict[str, Any],
    reference_stats: dict[str, Any],
) -> list[str]:
    """Flag unseen/rare intake categories and low-support feature combinations."""
    counts_by_column = reference_stats.get("categorical_counts", {})
    min_count = int(reference_stats.get("min_category_count", 25))
    flags: list[str] = []
    normalized: dict[str, str] = {}

    for column in CATEGORICAL_FEATURES:
        if column not in record:
            continue
        value = record[column]
        if value is None or pd.isna(value) or not str(value).strip():
            flags.append(f"Missing {column}; the model will use its Unknown category.")
            value = "Unknown"
        value = str(value).strip()
        normalized[column] = value
        counts = counts_by_column.get(column)
        if counts is None:
            continue
        if value not in counts:
            flags.append(f"Unseen {column} value: {value}.")
        elif int(counts[value]) < min_count:
            flags.append(
                f"Rare {column} value: {value} (training support {int(counts[value])})."
            )

    joint_features = reference_stats.get("joint_features", [])
    joint_counts = reference_stats.get("joint_counts", {})
    if joint_features and all(column in normalized for column in joint_features):
        joint_key = "|".join(normalized[column] for column in joint_features)
        support = joint_counts.get(joint_key)
        min_joint_count = int(reference_stats.get("min_joint_count", 50))
        if support is None:
            flags.append(
                "Unseen combination of "
                + ", ".join(joint_features)
                + "; model behavior may extrapolate."
            )
        elif int(support) < min_joint_count:
            flags.append(
                f"Low-support combination of {', '.join(joint_features)} "
                f"(training support {int(support)})."
            )
    return flags


def load_model(path: Path = DEFAULT_MODEL):
    if not path.exists():
        raise FileNotFoundError(f"Trained model not found at {path}. Run `python -m civicsense.train`.")
    return joblib.load(path)


def predict_requests(model, records: pd.DataFrame) -> pd.DataFrame:
    """Score records while retaining source rows and labeling scores as uncalibrated."""
    features = make_features(records)
    assert_feature_contract(features)
    if list(features.columns) != FEATURE_COLUMNS:
        raise ValueError("Prediction feature schema does not match the saved model contract.")
    if not hasattr(model, "predict_proba"):
        raise TypeError("The saved classifier does not provide decision scores.")
    scores = model.predict_proba(features)[:, 1]
    result = records.copy()
    result["risk_score"] = scores
    result["risk_category"] = pd.cut(
        scores,
        bins=[-0.001, 0.33, 0.66, 1.001],
        labels=["Lower", "Elevated", "Higher"],
        include_lowest=True,
    ).astype(str)
    result["score_interpretation"] = "Uncalibrated model score; not a calibrated probability."
    return result
