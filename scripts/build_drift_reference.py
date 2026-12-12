"""Build training-period-only reference distributions for drift monitoring."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from civicsense.config import CATEGORICAL_FEATURES, MODEL_METADATA_DIR, NUMERIC_FEATURES
from civicsense.data import build_training_data
from civicsense.drift import build_drift_reference, monitor_drift
from civicsense.predict import build_ood_reference_stats, load_model
from civicsense.train import chronological_partitions

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "raw" / "nyc_311_sample.csv"
DRIFT_PATH = MODEL_METADATA_DIR / "drift_reference.json"
OOD_PATH = MODEL_METADATA_DIR / "ood_reference_stats.json"


def build_references(raw: pd.DataFrame) -> dict[str, object]:
    features, target, labeled, _ = build_training_data(raw)
    partitions, boundaries = chronological_partitions(features, target, labeled)
    train_features, _, _ = partitions["train"]
    test_features, _, _ = partitions["test"]
    model = load_model()
    train_scores = model.predict_proba(train_features)[:, 1]
    test_scores = model.predict_proba(test_features)[:, 1]
    drift_train = train_features.copy()
    drift_test = test_features.copy()
    drift_train["raw_model_score"] = train_scores
    drift_test["raw_model_score"] = test_scores

    reference = build_drift_reference(
        drift_train,
        numeric_features=[*NUMERIC_FEATURES, "raw_model_score"],
        categorical_features=CATEGORICAL_FEATURES,
    )
    reference["training_period"] = {
        "start_date": boundaries["train"]["start_date"],
        "end_date": boundaries["train"]["end_date"],
        "rows": boundaries["train"]["rows"],
        "score_note": "The stored model scores are uncalibrated and used only as a drift signal.",
    }
    diagnostic = monitor_drift(drift_test, reference)
    ood = build_ood_reference_stats(train_features)
    return {
        "drift_reference": reference,
        "holdout_diagnostic": diagnostic,
        "ood_reference": ood,
    }


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Local sample is missing: {DATA_PATH}")
    raw = pd.read_csv(DATA_PATH, dtype={"unique_key": "string"}, low_memory=False)
    result = build_references(raw)
    MODEL_METADATA_DIR.mkdir(parents=True, exist_ok=True)
    DRIFT_PATH.write_text(
        json.dumps(result["drift_reference"], indent=2, allow_nan=False),
        encoding="utf-8",
    )
    OOD_PATH.write_text(
        json.dumps(result["ood_reference"], indent=2, allow_nan=False),
        encoding="utf-8",
    )
    print(f"Training-only drift reference saved: {DRIFT_PATH}")
    print(f"Training-only OOD reference saved: {OOD_PATH}")
    print(
        "Historical holdout-vs-training drift diagnostic: "
        f"{result['holdout_diagnostic']['overall_severity']}"
    )


if __name__ == "__main__":
    main()
