"""Transparent natural-language analytics over the locally loaded 311 sample."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

from civicsense.predict import predict_requests

MIN_GROUP_RESOLVED = 25
MAX_EVIDENCE_ROWS = 10


@dataclass(frozen=True)
class AssistantReply:
    """A concise answer with optional privacy-limited supporting aggregates."""

    text: str
    evidence: pd.DataFrame | None = None
    evidence_label: str | None = None


def _contains_entity(question: str, entity: str) -> bool:
    normalized = " ".join(str(entity).casefold().split())
    return bool(
        normalized
        and re.search(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)", question)
    )


def _find_entity(question: str, values: pd.Series) -> str | None:
    candidates = sorted(
        {str(value) for value in values.dropna().unique()},
        key=lambda value: len(value),
        reverse=True,
    )
    return next(
        (value for value in candidates if _contains_entity(question, value)), None
    )


def _dimension(question: str) -> str:
    if any(word in question for word in ("borough", "area", "neighborhood")):
        return "borough"
    if any(word in question for word in ("complaint", "category", "problem type")):
        return "complaint_type"
    return "borough"


def _outcomes(records: pd.DataFrame) -> pd.DataFrame:
    frame = records.copy()
    frame["_assistant_target"] = pd.to_numeric(
        frame.get("sla_breach", pd.Series(pd.NA, index=frame.index)),
        errors="coerce",
    )
    if "closed_date" in frame:
        frame["_assistant_open"] = frame["closed_date"].isna()
    else:
        frame["_assistant_open"] = frame["_assistant_target"].isna()
    return frame


def _group_evidence(
    frame: pd.DataFrame, dimension: str, measure: str
) -> pd.DataFrame:
    if dimension not in frame.columns:
        return pd.DataFrame()
    working = frame.copy()
    working["_assistant_group"] = (
        working[dimension].fillna("Unknown").astype(str)
    )
    grouped = (
        working.groupby("_assistant_group", dropna=False)
        .agg(
            request_count=("_assistant_group", "size"),
            resolved_count=("_assistant_target", "count"),
            benchmark_breaches=("_assistant_target", "sum"),
            open_count=("_assistant_open", "sum"),
        )
        .reset_index(names=dimension)
    )
    grouped["benchmark_rate"] = (
        grouped["benchmark_breaches"] / grouped["resolved_count"].replace(0, pd.NA)
    )
    if measure == "open":
        sort_column = "open_count"
    elif measure == "volume":
        sort_column = "request_count"
    else:
        sort_column = "benchmark_rate"
        supported = grouped.loc[grouped["resolved_count"] >= MIN_GROUP_RESOLVED]
        if not supported.empty:
            grouped = supported
    return grouped.sort_values(
        [sort_column, "request_count"], ascending=[False, False]
    ).head(MAX_EVIDENCE_ROWS).reset_index(drop=True)


def _filtered_records(
    frame: pd.DataFrame, question: str
) -> tuple[pd.DataFrame, str | None]:
    filters: list[tuple[str, str]] = []
    for column in ("borough", "complaint_type"):
        if column in frame:
            value = _find_entity(question, frame[column])
            if value:
                filters.append((column, value))
    selected = frame
    for column, value in filters:
        selected = selected.loc[selected[column].fillna("Unknown").astype(str) == value]
    label = " and ".join(f"{value} {column.replace('_', ' ')}" for column, value in filters)
    return selected, label or None


def answer_question(
    question: str,
    records: pd.DataFrame,
    model=None,
) -> AssistantReply:
    """Answer supported portfolio questions from actual local sample rows only."""
    if not question or not question.strip():
        return AssistantReply("Enter a question about this loaded NYC 311 sample.")
    if records.empty:
        return AssistantReply("The local sample contains no records to analyze.")

    text = " ".join(question.casefold().replace("-", " ").split())
    frame = _outcomes(records)
    selected, selected_label = _filtered_records(frame, text)
    scope = f" for {selected_label}" if selected_label else " in the loaded sample"
    open_question = any(word in text for word in ("open", "unresolved", "unknown outcome"))
    risk_question = any(word in text for word in ("risk", "priorit", "highest score"))

    if risk_question:
        if model is None:
            return AssistantReply(
                "The saved model is not available, so I cannot rank open requests. "
                "Run `python -m civicsense.train` first."
            )
        open_cases = selected.loc[
            selected["_assistant_open"] & selected["created_date"].notna()
        ]
        if open_cases.empty:
            return AssistantReply(f"There are no scorable open requests{scope}.")
        scored = predict_requests(model, open_cases).sort_values(
            "risk_score", ascending=False
        )
        visible_columns = [
            column
            for column in (
                "unique_key",
                "complaint_type",
                "borough",
                "created_date",
                "risk_score",
                "risk_category",
            )
            if column in scored
        ]
        return AssistantReply(
            f"These are the highest-ranked {min(MAX_EVIDENCE_ROWS, len(scored)):,} "
            f"scorable open sampled requests{scope}. Scores are uncalibrated rankings; "
            "open outcomes remain unknown. Human review is required.",
            scored[visible_columns].head(MAX_EVIDENCE_ROWS).reset_index(drop=True),
            "Open-case model ranking",
        )

    if open_question:
        open_count = int(selected["_assistant_open"].sum())
        resolved_count = int(selected["_assistant_target"].notna().sum())
        if any(
            phrase in text
            for phrase in ("by borough", "by category", "by complaint", "each borough", "each category")
        ):
            dimension = _dimension(text)
            groups = _group_evidence(selected, dimension, "open")
            return AssistantReply(
                f"{open_count:,} of {len(selected):,} sampled requests{scope} are currently "
                "open and outcome-unknown. Counts by group are shown below.",
                groups,
                f"Open requests by {dimension.replace('_', ' ')}",
            )
        return AssistantReply(
            f"{open_count:,} of {len(selected):,} sampled requests{scope} have no "
            "closure timestamp. Their eventual outcomes are unknown, not negative labels. "
            f"{resolved_count:,} requests have valid resolved outcomes."
        )

    benchmark_question = any(
        word in text
        for word in (
            "benchmark",
            "breach",
            "over 30",
            "more than 30",
            "30 day",
            "delay rate",
        )
    )
    if benchmark_question:
        dimension = _dimension(text)
        entity_match = _find_entity(question.casefold(), selected[dimension]) if dimension in selected else None
        if entity_match and not selected_label:
            selected = selected.loc[
                selected[dimension].fillna("Unknown").astype(str) == entity_match
            ]
            selected_label = f"{entity_match} {dimension.replace('_', ' ')}"
            scope = f" for {selected_label}"
        resolved = selected["_assistant_target"].dropna()
        if resolved.empty:
            return AssistantReply(f"There are no valid resolved outcomes{scope}.")
        rate = float(resolved.mean())
        overall = (
            f"{rate:.1%} of {len(resolved):,} valid resolved sampled requests{scope} "
            "exceeded the 30-calendar-day research benchmark. This is not an official "
            "NYC SLA rate."
        )
        if any(word in text for word in ("which", "highest", "top", "compare", "by borough", "by category")):
            groups = _group_evidence(selected, dimension, "benchmark")
            return AssistantReply(
                overall,
                groups,
                f"Benchmark rates by {dimension.replace('_', ' ')} "
                f"(groups show resolved support; minimum preferred support {MIN_GROUP_RESOLVED})",
            )
        return AssistantReply(overall)

    if any(word in text for word in ("median", "resolution time", "how long")):
        durations = pd.to_numeric(
            selected.get("duration_days", pd.Series(dtype=float)), errors="coerce"
        ).dropna()
        durations = durations.loc[durations >= 0]
        if durations.empty:
            return AssistantReply(f"There are no valid resolution durations{scope}.")
        return AssistantReply(
            f"The median elapsed resolution time across {len(durations):,} valid resolved "
            f"sampled requests{scope} is {durations.median():.2f} calendar days."
        )

    volume_question = any(
        word in text for word in ("volume", "most common", "most requests", "highest count")
    )
    if volume_question:
        dimension = _dimension(text)
        groups = _group_evidence(selected, dimension, "volume")
        if groups.empty:
            return AssistantReply(f"No {dimension.replace('_', ' ')} values are available{scope}.")
        leader = groups.iloc[0]
        return AssistantReply(
            f"{leader[dimension]} has the most sampled requests{scope} "
            f"({int(leader['request_count']):,}). This capped sample is not citywide-representative.",
            groups,
            f"Request volume by {dimension.replace('_', ' ')}",
        )

    return AssistantReply(
        "I can answer questions about the 30-day benchmark rate, median resolution time, "
        "open requests, borough/category request volume, benchmark comparisons, or model-ranked "
        "open-case review. Try asking “Which borough has the highest benchmark rate?” "
        "The assistant analyzes only the locally loaded sample."
    )
