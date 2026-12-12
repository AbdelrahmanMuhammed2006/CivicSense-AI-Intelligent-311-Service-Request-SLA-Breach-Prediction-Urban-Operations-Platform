"""Population drift diagnostics for locally monitored intake and score batches."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import numpy as np
import pandas as pd

from civicsense.config import CATEGORICAL_FEATURES, NUMERIC_FEATURES

PSI_STABLE_MAX = 0.10
PSI_MODERATE_MAX = 0.25


def _severity(value: float) -> str:
    if value < PSI_STABLE_MAX:
        return "STABLE"
    if value < PSI_MODERATE_MAX:
        return "MODERATE SHIFT"
    return "CRITICAL DRIFT — RETRAINING ADVISED"


def compute_psi(
    reference_counts: list[int] | np.ndarray,
    incoming_counts: list[int] | np.ndarray,
    epsilon: float = 1e-6,
) -> float:
    """Compute PSI from counts aligned to the same fixed histogram bins."""
    expected = np.asarray(reference_counts, dtype=float)
    actual = np.asarray(incoming_counts, dtype=float)
    if expected.ndim != 1 or actual.ndim != 1 or expected.size != actual.size:
        raise ValueError("Reference and incoming counts must be aligned 1-D arrays.")
    if expected.size == 0 or np.any(expected < 0) or np.any(actual < 0):
        raise ValueError("Counts must be non-empty and non-negative.")
    if expected.sum() == 0 or actual.sum() == 0:
        raise ValueError("Reference and incoming counts must each have positive totals.")
    expected_share = np.clip(expected / expected.sum(), epsilon, None)
    actual_share = np.clip(actual / actual.sum(), epsilon, None)
    expected_share = expected_share / expected_share.sum()
    actual_share = actual_share / actual_share.sum()
    return float(np.sum((actual_share - expected_share) * np.log(actual_share / expected_share)))


def compute_tvd(
    reference_counts: dict[str, int],
    incoming_counts: dict[str, int],
) -> float:
    """Compute total variation distance over the union of category values."""
    if not reference_counts or not incoming_counts:
        raise ValueError("Reference and incoming category counts must be non-empty.")
    if any(value < 0 for value in (*reference_counts.values(), *incoming_counts.values())):
        raise ValueError("Category counts must be non-negative.")
    reference_total = sum(reference_counts.values())
    incoming_total = sum(incoming_counts.values())
    if reference_total == 0 or incoming_total == 0:
        raise ValueError("Reference and incoming category totals must be positive.")
    categories = set(reference_counts) | set(incoming_counts)
    return float(
        0.5
        * sum(
            abs(
                reference_counts.get(category, 0) / reference_total
                - incoming_counts.get(category, 0) / incoming_total
            )
            for category in categories
        )
    )


def build_drift_reference(
    reference_features: pd.DataFrame,
    numeric_features: list[str] | None = None,
    categorical_features: list[str] | None = None,
    bins: int = 10,
) -> dict[str, Any]:
    """Create training-only histogram and category-count profiles."""
    if reference_features.empty:
        raise ValueError("Reference features cannot be empty.")
    if bins < 2:
        raise ValueError("At least two numeric bins are required.")
    numeric_columns = numeric_features or [
        column for column in NUMERIC_FEATURES if column in reference_features
    ]
    categorical_columns = categorical_features or [
        column for column in CATEGORICAL_FEATURES if column in reference_features
    ]
    numeric_profiles: dict[str, dict[str, Any]] = {}
    categorical_profiles: dict[str, dict[str, int]] = {}

    for column in numeric_columns:
        if column not in reference_features:
            raise ValueError(f"Missing numeric reference column: {column}")
        values = pd.to_numeric(reference_features[column], errors="coerce").dropna().to_numpy()
        if values.size == 0:
            raise ValueError(f"Numeric reference column has no values: {column}")
        quantiles = np.unique(np.quantile(values, np.linspace(0, 1, bins + 1)))
        edges = (
            np.array([-np.inf, np.inf])
            if quantiles.size < 2
            else np.concatenate(([-np.inf], quantiles[1:-1], [np.inf]))
        )
        counts, _ = np.histogram(values, bins=edges)
        numeric_profiles[column] = {
            "edges": ["-inf" if np.isneginf(edge) else "inf" if np.isposinf(edge) else float(edge) for edge in edges],
            "counts": counts.astype(int).tolist(),
            "reference_non_missing": int(values.size),
        }

    for column in categorical_columns:
        if column not in reference_features:
            raise ValueError(f"Missing categorical reference column: {column}")
        values = reference_features[column].fillna("Unknown").astype(str)
        categorical_profiles[column] = {
            str(category): int(count)
            for category, count in values.value_counts(dropna=False).items()
        }

    return {
        "version": 1,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "reference_rows": len(reference_features),
        "numeric": numeric_profiles,
        "categorical": categorical_profiles,
    }


def monitor_drift(
    incoming_features: pd.DataFrame,
    reference_profile: dict[str, Any],
) -> dict[str, Any]:
    """Compare an incoming batch with stored training-reference distributions."""
    if incoming_features.empty:
        raise ValueError("Incoming features cannot be empty.")
    numeric_results: dict[str, dict[str, Any]] = {}
    categorical_results: dict[str, dict[str, Any]] = {}

    for column, profile in reference_profile.get("numeric", {}).items():
        if column not in incoming_features:
            raise ValueError(f"Missing incoming numeric column: {column}")
        values = pd.to_numeric(incoming_features[column], errors="coerce").dropna().to_numpy()
        if values.size == 0:
            raise ValueError(f"Incoming numeric column has no values: {column}")
        edges = np.asarray(
            [
                -np.inf if edge == "-inf" else np.inf if edge == "inf" else float(edge)
                for edge in profile["edges"]
            ],
            dtype=float,
        )
        actual_counts, _ = np.histogram(values, bins=edges)
        psi = compute_psi(profile["counts"], actual_counts)
        numeric_results[column] = {
            "psi": psi,
            "severity": _severity(psi),
            "reference_rows": int(profile["reference_non_missing"]),
            "incoming_rows": int(values.size),
        }

    for column, reference_counts in reference_profile.get("categorical", {}).items():
        if column not in incoming_features:
            raise ValueError(f"Missing incoming categorical column: {column}")
        values = incoming_features[column].fillna("Unknown").astype(str)
        incoming_counts = {
            str(category): int(count)
            for category, count in values.value_counts(dropna=False).items()
        }
        tvd = compute_tvd(reference_counts, incoming_counts)
        categorical_results[column] = {
            "tvd": tvd,
            "severity": "CATEGORICAL SHIFT DETECTED" if tvd > 0 else "NO OBSERVED SHIFT",
            "reference_rows": sum(reference_counts.values()),
            "incoming_rows": len(values),
        }

    severities = [result["severity"] for result in numeric_results.values()]
    overall = (
        "CRITICAL DRIFT — RETRAINING ADVISED"
        if "CRITICAL DRIFT — RETRAINING ADVISED" in severities
        else "MODERATE SHIFT"
        if "MODERATE SHIFT" in severities
        else "STABLE"
    )
    return {
        "overall_severity": overall,
        "numeric": numeric_results,
        "categorical": categorical_results,
        "categorical_shift_detected": any(
            result["tvd"] > 0 for result in categorical_results.values()
        ),
        "reference_rows": int(reference_profile.get("reference_rows", 0)),
        "incoming_rows": len(incoming_features),
        "interpretation": (
            "Distribution shift is a monitoring signal, not proof of model decay, "
            "causal change, or a retraining decision."
        ),
    }
