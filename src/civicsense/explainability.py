"""SHAP explanations computed from the actual fitted pipeline and raw feature schema."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from civicsense.config import CATEGORICAL_FEATURES, FEATURE_COLUMNS, NUMERIC_FEATURES
from civicsense.data import make_features


def find_counterfactual_interventions(
    pipeline: Any,
    record: dict[str, Any],
    target_threshold: float = 0.45,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """Return a governance notice when no causal intervention is supported.

    The training data contains intake attributes and observed outcomes, not
    operational actions or treatment assignments. Editing intake facts in a
    counterfactual would therefore be a model sensitivity exercise, not a
    validated intervention recommendation.
    """
    if not 0 <= target_threshold <= 1:
        raise ValueError("target_threshold must be between 0 and 1.")
    if top_k < 1:
        raise ValueError("top_k must be at least 1.")
    if not hasattr(pipeline, "predict_proba"):
        raise TypeError("The supplied pipeline must implement predict_proba.")

    features = make_features(pd.DataFrame([record]))
    if list(features.columns) != FEATURE_COLUMNS:
        raise ValueError("Counterfactual input does not match the model feature contract.")
    score = float(pipeline.predict_proba(features)[0, 1])
    return [
        {
            "intervention_title": "No validated operational counterfactual",
            "changed_feature": None,
            "from_value": None,
            "to_value": None,
            "baseline_risk": score,
            "new_risk": score,
            "delta_pct": 0.0,
            "crosses_safe_threshold": False,
            "target_threshold": target_threshold,
            "score_type": "uncalibrated_model_score",
            "operational_rationale": (
                "The training data contains no recorded intervention or treatment variable. "
                "Changing borough, complaint type, submission time, or agency would alter "
                "observed intake facts rather than simulate a proven action; no causal risk "
                "reduction is claimed."
            ),
        }
    ][:top_k]


def _category_maps(model: Any) -> dict[str, list[Any]]:
    encoder = model.named_steps["preprocessor"].named_transformers_["categorical"]
    return {
        column: list(categories)
        for column, categories in zip(CATEGORICAL_FEATURES, encoder.categories_)
    }


def _encode_for_shap(features: pd.DataFrame, model: Any) -> pd.DataFrame:
    encoded = features.loc[:, FEATURE_COLUMNS].copy()
    categories = _category_maps(model)
    for column in NUMERIC_FEATURES:
        encoded[column] = pd.to_numeric(encoded[column], errors="raise").astype(float)
    for column in CATEGORICAL_FEATURES:
        mapping = {value: index for index, value in enumerate(categories[column])}
        encoded[column] = encoded[column].map(mapping).fillna(-1).astype(float)
    return encoded


def _predict_positive_probability(
    model: Any, values: np.ndarray, category_maps: dict[str, list[Any]]
) -> np.ndarray:
    rows = pd.DataFrame(values, columns=FEATURE_COLUMNS)
    for column in CATEGORICAL_FEATURES:
        codes = np.rint(rows[column].to_numpy(dtype=float)).astype(int)
        categories = category_maps[column]
        rows[column] = [
            categories[code] if 0 <= code < len(categories) else "Unknown"
            for code in codes
        ]
    return model.predict_proba(rows)[:, 1]


def shap_explanations(
    model: Any,
    records: pd.DataFrame,
    background: pd.DataFrame,
    max_rows: int = 100,
) -> Any:
    """Return real permutation-SHAP attributions in the original intake feature space."""
    import shap

    feature_rows = _encode_for_shap(make_features(records), model)
    background_rows = _encode_for_shap(make_features(background), model)
    if feature_rows.empty or background_rows.empty:
        raise ValueError("SHAP needs at least one request and one background record.")
    if len(feature_rows) > max_rows:
        feature_rows = feature_rows.sample(n=max_rows, random_state=42)
    background_rows = background_rows.sample(n=min(30, len(background_rows)), random_state=42)
    masker = shap.maskers.Independent(background_rows)
    category_maps = _category_maps(model)
    explainer = shap.PermutationExplainer(
        lambda values: _predict_positive_probability(model, values, category_maps),
        masker,
        feature_names=FEATURE_COLUMNS,
    )
    return explainer(
        feature_rows,
        max_evals=2 * len(FEATURE_COLUMNS) + 1,
        silent=True,
    )


def global_shap_importance(explanation: Any) -> pd.DataFrame:
    values = np.asarray(explanation.values)
    if values.ndim == 3:
        values = values[..., -1]
    if values.ndim != 2:
        raise ValueError(f"Unexpected SHAP value shape: {values.shape}")
    result = pd.DataFrame(
        {
            "feature": list(explanation.feature_names),
            "mean_absolute_shap": np.abs(values).mean(axis=0),
        }
    )
    if not np.isfinite(result["mean_absolute_shap"]).all():
        raise ValueError("SHAP returned non-finite attribution values.")
    return result.sort_values("mean_absolute_shap", ascending=False, ignore_index=True)


def local_shap_reasons(explanation: Any, row: int = 0, top_n: int = 5) -> pd.DataFrame:
    values = np.asarray(explanation.values)
    if values.ndim == 3:
        values = values[..., -1]
    if row < 0 or row >= values.shape[0]:
        raise IndexError("Requested SHAP row is outside the explanation.")
    reasons = pd.DataFrame(
        {"feature": list(explanation.feature_names), "shap_value": values[row]}
    )
    if not np.isfinite(reasons["shap_value"]).all():
        raise ValueError("SHAP returned non-finite local attribution values.")
    return (
        reasons.assign(abs_value=reasons["shap_value"].abs())
        .sort_values("abs_value", ascending=False)
        .head(top_n)
        .drop(columns="abs_value")
        .reset_index(drop=True)
    )
