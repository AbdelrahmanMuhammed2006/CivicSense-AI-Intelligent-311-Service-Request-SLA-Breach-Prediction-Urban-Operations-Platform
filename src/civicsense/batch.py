"""In-memory validation and safe export for user-supplied batch prediction files."""

from __future__ import annotations

import pandas as pd

from civicsense.config import CATEGORICAL_FEATURES

MAX_BATCH_ROWS = 100_000
MAX_BATCH_BYTES = 20 * 1024 * 1024
EXPORT_COLUMNS = [
    "unique_key",
    "created_date",
    "complaint_type",
    "agency",
    "borough",
    "risk_score",
    "risk_category",
    "score_interpretation",
]


def validate_batch(records: pd.DataFrame) -> pd.DataFrame:
    """Validate prediction-time fields and fill omitted categories as explicitly unknown."""
    if records.empty:
        raise ValueError("The uploaded CSV contains no request rows.")
    if len(records) > MAX_BATCH_ROWS:
        raise ValueError(f"Batch contains more than {MAX_BATCH_ROWS:,} rows.")
    if "created_date" not in records.columns:
        raise ValueError("Required column `created_date` is missing.")

    validated = records.copy()
    parsed_dates = pd.to_datetime(validated["created_date"], errors="coerce")
    invalid_dates = parsed_dates.isna()
    if invalid_dates.any():
        raise ValueError(
            f"`created_date` is missing or invalid for {int(invalid_dates.sum()):,} row(s)."
        )
    validated["created_date"] = parsed_dates

    for column in CATEGORICAL_FEATURES:
        if column not in validated.columns:
            validated[column] = "Unknown"
        validated[column] = validated[column].fillna("Unknown").astype(str)
    return validated


def prediction_export(predictions: pd.DataFrame) -> pd.DataFrame:
    """Limit downloads to request context and scores, excluding raw coordinates/outcome fields."""
    return predictions.loc[:, [column for column in EXPORT_COLUMNS if column in predictions]]
