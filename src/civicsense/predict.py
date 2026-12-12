"""Prediction helpers using the saved complete preprocessing/model pipeline."""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd

from civicsense.config import FEATURE_COLUMNS, MODEL_DIR
from civicsense.data import assert_feature_contract, make_features

DEFAULT_MODEL = MODEL_DIR / "civicsense_pipeline.joblib"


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
