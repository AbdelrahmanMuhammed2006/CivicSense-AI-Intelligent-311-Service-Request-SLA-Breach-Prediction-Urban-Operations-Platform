"""Train, compare, tune, evaluate, and serialize a chronological 311 risk pipeline."""

from __future__ import annotations

import inspect
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from civicsense.config import (
    CATEGORICAL_FEATURES,
    DATASET_ID,
    FEATURE_COLUMNS,
    MODEL_DIR,
    MODEL_METADATA_DIR,
    NUMERIC_FEATURES,
    RANDOM_STATE,
    REPORT_DIR,
    TARGET_THRESHOLD_DAYS,
)
from civicsense.data import (
    assert_feature_contract,
    build_training_data,
    data_quality_summary,
)

LOGGER = logging.getLogger("civicsense.train")
RAW_DATA = Path(__file__).resolve().parents[2] / "data" / "raw" / "nyc_311_sample.csv"
MODEL_PATH = MODEL_DIR / "civicsense_pipeline.joblib"
METADATA_PATH = MODEL_METADATA_DIR / "model_metadata.json"
METRICS_PATH = REPORT_DIR / "model_metrics.json"
QUALITY_PATH = REPORT_DIR / "data_quality.json"
LOGISTIC_HAS_ALPHA = "alpha" in inspect.signature(LogisticRegression).parameters


def _logistic_classifier(c_value: float = 1.0) -> LogisticRegression:
    options: dict[str, Any] = {
        "max_iter": 500,
        "class_weight": "balanced",
    }
    if LOGISTIC_HAS_ALPHA:
        options["alpha"] = 1 / c_value
    else:
        options["C"] = c_value
    return LogisticRegression(**options)


def make_preprocessor() -> ColumnTransformer:
    numeric = Pipeline([("scale", StandardScaler())])
    categorical = OneHotEncoder(
        handle_unknown="ignore",
        min_frequency=25,
        max_categories=40,
        sparse_output=False,
    )
    return ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def make_pipeline(classifier: Any) -> Pipeline:
    return Pipeline(
        [
            ("preprocessor", make_preprocessor()),
            ("classifier", classifier),
        ]
    )


def chronological_partitions(
    features: pd.DataFrame,
    target: pd.Series,
    records: pd.DataFrame,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
) -> tuple[dict[str, tuple[pd.DataFrame, pd.Series, pd.DataFrame]], dict[str, Any]]:
    if not 0 < train_fraction < 1 or not 0 < validation_fraction < 1:
        raise ValueError("Train and validation fractions must be between zero and one.")
    if train_fraction + validation_fraction >= 1:
        raise ValueError("Train and validation fractions must leave a non-empty test partition.")
    ordered = records["created_date"].sort_values(kind="stable").index
    features = features.loc[ordered].reset_index(drop=True)
    target = target.loc[ordered].reset_index(drop=True)
    dates = records.loc[ordered, "created_date"].reset_index(drop=True)
    count = len(features)
    group_counts = dates.value_counts().sort_index()
    cumulative = group_counts.cumsum()
    train_cutoff_index = next(
        index for index, value in enumerate(cumulative) if value >= count * train_fraction
    )
    validation_cutoff_index = next(
        index
        for index, value in enumerate(cumulative)
        if value >= count * (train_fraction + validation_fraction)
    )
    if validation_cutoff_index <= train_cutoff_index:
        raise ValueError("The chronological split cannot preserve unique timestamp groups.")
    train_cutoff = cumulative.index[train_cutoff_index]
    validation_cutoff = cumulative.index[validation_cutoff_index]
    masks = {
        "train": dates <= train_cutoff,
        "validation": (dates > train_cutoff) & (dates <= validation_cutoff),
        "test": dates > validation_cutoff,
    }
    partitions: dict[str, tuple[pd.DataFrame, pd.Series, pd.DataFrame]] = {}
    boundaries: dict[str, Any] = {}
    for name, mask in masks.items():
        x_part = features.loc[mask].copy()
        y_part = target.loc[mask].copy()
        date_part = dates.loc[mask].copy()
        if x_part.empty or y_part.nunique() != 2:
            raise ValueError(
                f"The chronological {name} partition is empty or lacks one target class."
            )
        partitions[name] = (x_part, y_part, date_part.to_frame(name="created_date"))
        boundaries[name] = {
            "rows": len(x_part),
            "start_date": date_part.min().isoformat(),
            "end_date": date_part.max().isoformat(),
            "positive_count": int(y_part.sum()),
            "positive_rate": float(y_part.mean()),
        }
    return partitions, boundaries


def timestamp_aware_cv_splits(
    dates: pd.Series, n_splits: int = 3
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Split unique timestamps first so simultaneous requests cannot cross CV folds."""
    date_values = pd.to_datetime(dates).reset_index(drop=True)
    unique_dates = pd.Series(date_values.drop_duplicates().sort_values().tolist())
    splitter = TimeSeriesSplit(n_splits=n_splits)
    splits = []
    for train_times, validation_times in splitter.split(unique_dates):
        train_cutoff = unique_dates.iloc[train_times[-1]]
        validation_cutoff = unique_dates.iloc[validation_times[-1]]
        train_indices = np.flatnonzero((date_values <= train_cutoff).to_numpy())
        validation_indices = np.flatnonzero(
            ((date_values > train_cutoff) & (date_values <= validation_cutoff)).to_numpy()
        )
        if train_indices.size == 0 or validation_indices.size == 0:
            raise ValueError("A timestamp-aware CV fold is empty.")
        splits.append((train_indices, validation_indices))
    return splits


def select_f1_threshold(model: Pipeline, features: pd.DataFrame, target: pd.Series) -> float:
    """Choose a classification threshold on validation data, never on the held-out test."""
    scores = model.predict_proba(features)[:, 1]
    precision, recall, thresholds = precision_recall_curve(target, scores)
    if len(thresholds) == 0:
        raise ValueError("Cannot choose a decision threshold from an empty validation set.")
    f1_values = 2 * precision[1:] * recall[1:] / (precision[1:] + recall[1:] + 1e-12)
    return float(thresholds[int(f1_values.argmax())])


def _metrics(
    model: Pipeline,
    features: pd.DataFrame,
    target: pd.Series,
    threshold: float = 0.5,
) -> dict[str, Any]:
    scores = model.predict_proba(features)[:, 1]
    calibrated_labels = np.asarray(target, dtype=int)
    bin_edges = np.linspace(0.0, 1.0, 11)
    bin_ids = np.digitize(scores, bin_edges[1:-1], right=True)
    calibration_bins = []
    ece = 0.0
    for bin_id in range(10):
        in_bin = bin_ids == bin_id
        count = int(in_bin.sum())
        if count:
            mean_score = float(scores[in_bin].mean())
            observed_rate = float(calibrated_labels[in_bin].mean())
            weight = count / len(scores)
            ece += weight * abs(mean_score - observed_rate)
            calibration_bins.append(
                {
                    "bin": bin_id + 1,
                    "lower": float(bin_edges[bin_id]),
                    "upper": float(bin_edges[bin_id + 1]),
                    "count": count,
                    "mean_score": mean_score,
                    "observed_positive_rate": observed_rate,
                }
            )
    predictions = (scores >= threshold).astype("int8")
    actual = target.to_numpy()
    false_negative_mask = (actual == 1) & (predictions == 0)
    false_positive_mask = (actual == 0) & (predictions == 1)
    subgroup_metrics = {}
    if "borough" in features.columns:
        for borough, group in features.groupby("borough", dropna=False):
            mask = features.index.isin(group.index)
            subgroup_target = actual[mask]
            subgroup_prediction = predictions[mask]
            positives = int((subgroup_target == 1).sum())
            subgroup_metrics[str(borough)] = {
                "rows": int(mask.sum()),
                "positive_count": positives,
                "recall": (
                    float(recall_score(subgroup_target, subgroup_prediction, zero_division=0))
                    if positives
                    else None
                ),
            }
    return {
        "accuracy": float(accuracy_score(target, predictions)),
        "precision": float(precision_score(target, predictions, zero_division=0)),
        "recall": float(recall_score(target, predictions, zero_division=0)),
        "f1": float(f1_score(target, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(target, scores)),
        "average_precision": float(average_precision_score(target, scores)),
        "brier_score": float(brier_score_loss(target, scores)),
        "expected_calibration_error": float(ece),
        "calibration_bins": calibration_bins,
        "confusion_matrix": confusion_matrix(target, predictions, labels=[0, 1]).tolist(),
        "positive_count": int(target.sum()),
        "negative_count": int((target == 0).sum()),
        "decision_threshold": threshold,
        "predicted_positive_count": int(predictions.sum()),
        "false_positive_count": int(false_positive_mask.sum()),
        "false_negative_count": int(false_negative_mask.sum()),
        "false_negative_complaint_types": (
            features.loc[false_negative_mask, "complaint_type"]
            .value_counts()
            .head(10)
            .astype(int)
            .to_dict()
            if "complaint_type" in features.columns
            else {}
        ),
        "borough_recall": subgroup_metrics,
        "thresholded_error_counts": {
            "false_positives": int(false_positive_mask.sum()),
            "false_negatives": int(false_negative_mask.sum()),
        },
        "score_note": "Uncalibrated model score; not a calibrated probability.",
    }


def _fit_and_measure(
    name: str,
    classifier: Any,
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_validation: pd.DataFrame,
    y_validation: pd.Series,
) -> tuple[Pipeline, dict[str, Any]]:
    model = make_pipeline(classifier)
    started = time.perf_counter()
    model.fit(x_train, y_train)
    elapsed = time.perf_counter() - started
    result = _metrics(model, x_validation, y_validation)
    result.update(
        {
            "model": name,
            "fit_seconds": round(elapsed, 3),
            "tuned": False,
            "estimator_parameters": classifier.get_params(),
        }
    )
    return model, result


def _curve_data(model: Pipeline, features: pd.DataFrame, target: pd.Series) -> dict[str, Any]:
    scores = model.predict_proba(features)[:, 1]
    false_positive_rate, true_positive_rate, _ = roc_curve(target, scores)
    precision, recall, _ = precision_recall_curve(target, scores)
    return {
        "roc": {
            "false_positive_rate": false_positive_rate.tolist(),
            "true_positive_rate": true_positive_rate.tolist(),
        },
        "precision_recall": {
            "recall": recall.tolist(),
            "precision": precision.tolist(),
        },
    }


def train_from_csv(
    raw_path: Path = RAW_DATA,
    model_path: Path = MODEL_PATH,
    metadata_path: Path = METADATA_PATH,
    metrics_path: Path = METRICS_PATH,
    quality_path: Path = QUALITY_PATH,
) -> dict[str, Any]:
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw NYC 311 sample not found at {raw_path}. Run `python -m civicsense.ingest` first."
        )
    raw = pd.read_csv(raw_path, dtype={"unique_key": "string"}, low_memory=False)
    features, target, labeled, quality = build_training_data(raw)
    assert_feature_contract(features)
    partitions, split = chronological_partitions(features, target, labeled)
    x_train, y_train, train_dates = partitions["train"]
    x_validation, y_validation, _ = partitions["validation"]
    x_test, y_test, _ = partitions["test"]

    model_specs = [
        ("majority_baseline", DummyClassifier(strategy="most_frequent")),
        ("logistic_regression", _logistic_classifier()),
        (
            "extra_trees",
            ExtraTreesClassifier(
                n_estimators=160,
                min_samples_leaf=3,
                class_weight="balanced",
                n_jobs=-1,
                random_state=RANDOM_STATE,
            ),
        ),
        (
            "hist_gradient_boosting",
            HistGradientBoostingClassifier(
                max_iter=100,
                max_leaf_nodes=15,
                l2_regularization=1.0,
                random_state=RANDOM_STATE,
            ),
        ),
    ]
    candidates: list[tuple[str, Pipeline, dict[str, Any]]] = []
    for name, classifier in model_specs:
        model, result = _fit_and_measure(
            name, classifier, x_train, y_train, x_validation, y_validation
        )
        candidates.append((name, model, result))
        LOGGER.info(
            "%s validation AP=%.4f F1=%.4f (%.1fs)",
            name,
            result["average_precision"],
            result["f1"],
            result["fit_seconds"],
        )

    time_cv = timestamp_aware_cv_splits(train_dates["created_date"], n_splits=3)
    regularization_parameter = "alpha" if LOGISTIC_HAS_ALPHA else "C"
    regularization_values = [10.0, 1.0, 0.2] if LOGISTIC_HAS_ALPHA else [0.1, 1.0, 5.0]
    tuned_search = GridSearchCV(
        make_pipeline(_logistic_classifier()),
        param_grid={f"classifier__{regularization_parameter}": regularization_values},
        scoring="average_precision",
        cv=time_cv,
        n_jobs=1,
        refit=True,
        error_score="raise",
    )
    tune_started = time.perf_counter()
    tuned_search.fit(x_train, y_train)
    tuned = tuned_search.best_estimator_
    tuned_metrics = _metrics(tuned, x_validation, y_validation)
    tuned_metrics.update(
        {
            "model": "tuned_logistic_regression",
            "fit_seconds": round(time.perf_counter() - tune_started, 3),
            "tuned": True,
            "best_parameters": tuned_search.best_params_,
            "time_series_cv_average_precision": float(tuned_search.best_score_),
            "cv_splits": len(time_cv),
        }
    )
    candidates.append(("tuned_logistic_regression", tuned, tuned_metrics))

    selected_name, _, _ = max(candidates, key=lambda item: item[2]["average_precision"])
    selected_validation_model = next(
        candidate_model for name, candidate_model, _ in candidates if name == selected_name
    )
    decision_threshold = select_f1_threshold(
        selected_validation_model, x_validation, y_validation
    )
    x_development = pd.concat([x_train, x_validation], ignore_index=True)
    y_development = pd.concat([y_train, y_validation], ignore_index=True)
    if selected_name == "tuned_logistic_regression":
        best_value = float(tuned_search.best_params_[f"classifier__{regularization_parameter}"])
        final_classifier = _logistic_classifier(
            c_value=1 / best_value if LOGISTIC_HAS_ALPHA else best_value
        )
    else:
        final_classifier = dict(model_specs)[selected_name]
    final_model = make_pipeline(final_classifier)
    final_model.fit(x_development, y_development)
    test_metrics = _metrics(final_model, x_test, y_test, threshold=decision_threshold)
    test_metrics.update(
        {
            "model": selected_name,
            "test_rows": len(x_test),
            "curves": _curve_data(final_model, x_test, y_test),
        }
    )
    inference_sample = x_validation.head(min(100, len(x_validation)))
    inference_started = time.perf_counter()
    final_model.predict_proba(inference_sample)
    inference_ms_per_row = (time.perf_counter() - inference_started) * 1000 / len(inference_sample)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    quality_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, model_path)
    sample_quality = data_quality_summary(raw)

    metadata = {
        "model_version": "0.1.0",
        "trained_at": datetime.now().astimezone().isoformat(),
        "dataset_id": DATASET_ID,
        "training_rows": len(x_development),
        "feature_schema": FEATURE_COLUMNS,
        "target": f"closed after more than {TARGET_THRESHOLD_DAYS} calendar days",
        "target_is_official_sla": False,
        "train_validation_test_boundaries": split,
        "split_strategy": "chronological with identical creation timestamps kept within one partition",
        "selected_model": selected_name,
        "selection_metric": "validation average precision",
        "decision_threshold": decision_threshold,
        "threshold_selection": "F1-maximizing threshold selected on validation scores only",
        "validation_comparison": [entry[2] for entry in candidates],
        "test_metrics": test_metrics,
        "calibrated": False,
        "calibration_note": "Raw predict_proba scores have not been calibrated.",
        "inference_latency_ms_per_row_on_100_validation_rows": inference_ms_per_row,
        "artifact_size_bytes": model_path.stat().st_size,
        "libraries": {"scikit_learn": sklearn.__version__, "pandas": pd.__version__},
        "artifact": str(model_path),
    }
    metrics_document = {
        "comparison": [entry[2] for entry in candidates],
        "selected_model": selected_name,
        "test_metrics": test_metrics,
        "split_boundaries": split,
    }
    metrics_path.write_text(json.dumps(metrics_document, indent=2), encoding="utf-8")
    quality_path.write_text(
        json.dumps(
            {"sample_quality": sample_quality, "supervised_training_quality": quality},
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    LOGGER.info("Selected %s; held-out test AP=%.4f", selected_name, test_metrics["average_precision"])
    LOGGER.info("Saved complete pipeline to %s", model_path)
    return metadata


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    metadata = train_from_csv()
    test = metadata["test_metrics"]
    summary = {
        key: test[key]
        for key in (
            "model",
            "test_rows",
            "accuracy",
            "precision",
            "recall",
            "f1",
            "roc_auc",
            "average_precision",
            "decision_threshold",
            "false_positive_count",
            "false_negative_count",
        )
    }
    summary["confusion_matrix"] = test["confusion_matrix"]
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
