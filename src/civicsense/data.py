"""NYC 311 cleaning, target construction, feature engineering, and quality checks."""

from __future__ import annotations

from typing import Any

import pandas as pd

from civicsense.config import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    TARGET_THRESHOLD_DAYS,
)

MISSING_CATEGORY = "Unknown"


def _parse_local_datetime(values: pd.Series) -> pd.Series:
    """Parse Socrata's NYC wall-clock timestamps without shifting their local hour."""
    parsed = pd.to_datetime(values, errors="coerce")
    if isinstance(parsed.dtype, pd.DatetimeTZDtype):
        parsed = parsed.dt.tz_convert("America/New_York").dt.tz_localize(None)
    return parsed


def clean_records(records: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Normalize required source fields and report row-level quality evidence."""
    if records.empty:
        raise ValueError("The NYC 311 data contains no records.")

    frame = records.copy()
    initial_rows = len(frame)
    missing_before_cleaning = {}
    for column in records.columns:
        missing_mask = records[column].isna()
        if records[column].dtype == object:
            missing_mask = missing_mask | records[column].astype(str).str.strip().eq("")
        missing_before_cleaning[column] = int(missing_mask.sum())
    if "unique_key" in frame.columns:
        frame["unique_key"] = frame["unique_key"].astype("string")
        missing_key = frame["unique_key"].isna().sum()
        duplicate_mask = frame["unique_key"].notna() & frame["unique_key"].duplicated(
            keep="first"
        )
        duplicates_removed = int(duplicate_mask.sum())
        frame = frame.loc[~duplicate_mask].copy()
    else:
        missing_key = 0
        duplicates_removed = 0

    for column in (
        "created_date",
        "closed_date",
        "due_date",
        "resolution_action_updated_date",
    ):
        if column not in frame.columns:
            frame[column] = pd.NaT
        frame[column] = _parse_local_datetime(frame[column])

    missing_created = int(frame["created_date"].isna().sum())
    missing_closed = int(frame["closed_date"].isna().sum())
    negative_duration = (
        frame["closed_date"].notna()
        & frame["created_date"].notna()
        & (frame["closed_date"] < frame["created_date"])
    )
    negative_duration_count = int(negative_duration.sum())
    frame["duration_days"] = (
        (frame["closed_date"] - frame["created_date"]).dt.total_seconds() / 86400
    )

    for column in CATEGORICAL_FEATURES:
        if column not in frame.columns:
            frame[column] = MISSING_CATEGORY
        frame[column] = frame[column].fillna(MISSING_CATEGORY).astype(str).str.strip()
        frame.loc[frame[column].isin(["", "nan", "None"]), column] = MISSING_CATEGORY

    invalid_coordinates = 0
    for column in ("latitude", "longitude"):
        if column in frame.columns:
            original = frame[column]
            numeric = pd.to_numeric(original, errors="coerce")
            invalid_coordinates += int((original.notna() & numeric.isna()).sum())
            frame[column] = numeric

    valid_outcome = (
        frame["created_date"].notna()
        & frame["closed_date"].notna()
        & ~negative_duration
    )
    frame["sla_breach"] = pd.Series(pd.NA, index=frame.index, dtype="Int64")
    frame.loc[valid_outcome, "sla_breach"] = (
        frame.loc[valid_outcome, "duration_days"] > TARGET_THRESHOLD_DAYS
    ).astype("int64")

    quality: dict[str, Any] = {
        "rows_received": int(initial_rows),
        "rows_after_duplicate_removal": len(frame),
        "duplicate_request_ids_removed": duplicates_removed,
        "missing_request_ids": int(missing_key),
        "missing_values_before_cleaning": missing_before_cleaning,
        "missing_created_date": missing_created,
        "missing_closed_date_right_censored": missing_closed,
        "closed_before_created_invalid": negative_duration_count,
        "invalid_coordinate_values": invalid_coordinates,
        "eligible_resolved_records": int(valid_outcome.sum()),
        "excluded_from_supervised_outcome": int((~valid_outcome).sum()),
        "target_definition": (
            f"closed more than {TARGET_THRESHOLD_DAYS} calendar days after creation"
        ),
    }
    return frame, quality


def make_features(records: pd.DataFrame) -> pd.DataFrame:
    """Return only fields available at the request-creation prediction moment."""
    if "created_date" not in records.columns:
        raise ValueError("Input records must include created_date.")
    created = _parse_local_datetime(records["created_date"])
    if created.isna().any():
        raise ValueError("Cannot create prediction features for rows with invalid created_date.")

    features = pd.DataFrame(index=records.index)
    features["created_hour"] = created.dt.hour.astype("int8")
    features["created_weekday"] = created.dt.dayofweek.astype("int8")
    features["created_month"] = created.dt.month.astype("int8")
    features["created_is_weekend"] = (created.dt.dayofweek >= 5).astype("int8")

    for column in CATEGORICAL_FEATURES:
        values = (
            records[column]
            if column in records.columns
            else pd.Series(MISSING_CATEGORY, index=records.index)
        )
        features[column] = values.fillna(MISSING_CATEGORY).astype(str).str.strip()
        features.loc[features[column].isin(["", "nan", "None"]), column] = MISSING_CATEGORY

    return features.loc[:, FEATURE_COLUMNS]


def build_training_data(
    records: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame, dict[str, Any]]:
    """Create supervised training rows from resolved records with valid dates only."""
    cleaned, quality = clean_records(records)
    eligible = cleaned["sla_breach"].notna()
    labeled = cleaned.loc[eligible].copy()
    if labeled.empty:
        raise ValueError("No resolved records with valid creation and closure dates.")

    features = make_features(labeled)
    target = labeled["sla_breach"].astype("int8")
    quality["target_counts"] = {
        "within_30_days": int((target == 0).sum()),
        "over_30_days": int((target == 1).sum()),
    }
    quality["target_prevalence"] = float(target.mean())
    return features, target, labeled, quality


def data_quality_summary(records: pd.DataFrame) -> dict[str, Any]:
    """Build measured quality counts and percentages for the supplied sample."""
    cleaned, quality = clean_records(records)
    denominator = max(quality["rows_received"], 1)
    quality["missing_created_date_pct"] = quality["missing_created_date"] / denominator
    quality["right_censored_pct"] = (
        quality["missing_closed_date_right_censored"] / denominator
    )
    quality["duplicate_request_ids_pct"] = (
        quality["duplicate_request_ids_removed"] / denominator
    )
    quality["date_relationship_invalid_pct"] = (
        quality["closed_before_created_invalid"] / denominator
    )
    quality["borough_counts"] = (
        cleaned["borough"].value_counts(dropna=False).head(20).astype(int).to_dict()
    )
    quality["complaint_type_distinct"] = int(cleaned["complaint_type"].nunique())
    quality["agency_distinct"] = int(cleaned["agency"].nunique())
    quality["column_types_after_cleaning"] = {
        column: str(dtype) for column, dtype in cleaned.dtypes.items()
    }
    quality["distinct_non_null_values"] = {
        column: int(records[column].nunique(dropna=True)) for column in records.columns
    }
    quality["rare_category_counts_below_25"] = {
        column: int((cleaned[column].value_counts() < 25).sum())
        for column in CATEGORICAL_FEATURES
    }
    valid_durations = cleaned.loc[
        cleaned["duration_days"].notna() & (cleaned["duration_days"] >= 0),
        "duration_days",
    ]
    if not valid_durations.empty:
        quality["resolution_duration_summary_days"] = {
            "min": float(valid_durations.min()),
            "median": float(valid_durations.median()),
            "q1": float(valid_durations.quantile(0.25)),
            "q3": float(valid_durations.quantile(0.75)),
            "max": float(valid_durations.max()),
        }
    return quality


def assert_feature_contract(features: pd.DataFrame) -> None:
    """Fail loudly if the engineered model matrix includes forbidden or missing fields."""
    from civicsense.config import FORBIDDEN_FEATURES

    observed = set(features.columns)
    forbidden = observed.intersection(FORBIDDEN_FEATURES)
    if forbidden:
        raise ValueError(f"Target-leaking or identifying model features found: {sorted(forbidden)}")
    missing = set(FEATURE_COLUMNS).difference(observed)
    extra = observed.difference(FEATURE_COLUMNS)
    if missing or extra:
        raise ValueError(
            f"Feature schema mismatch; missing={sorted(missing)}, extra={sorted(extra)}"
        )
