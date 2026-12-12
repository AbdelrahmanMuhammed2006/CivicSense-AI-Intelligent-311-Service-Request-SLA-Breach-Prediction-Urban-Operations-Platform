"""Transparent natural-language analytics over the locally loaded 311 sample."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import pandas as pd

from civicsense.predict import predict_requests

MIN_GROUP_RESOLVED = 25
MAX_EVIDENCE_ROWS = 10


def generate_triage_briefing(
    record: dict[str, Any],
    telemetry: dict[str, Any],
    shap_drivers: list[dict[str, Any]],
    counterfactuals: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a deterministic supervisor brief without causal or SLA overclaims."""
    tier = str(telemetry.get("risk_tier", "UNAVAILABLE"))
    score = telemetry.get("raw_model_score")
    complaint = str(record.get("complaint_type") or "request")
    agency = str(record.get("agency") or "the assigned agency")
    if tier == "CRITICAL":
        protocol = "Tier-1 Immediate Supervisor Review (not automatic dispatch)"
    elif tier in {"HIGH", "MODERATE"}:
        protocol = "Tier-2 Proactive Supervisor Watch"
    else:
        protocol = "Tier-3 Standard Human-Reviewed Queue"

    score_text = f"{float(score):.1%} model score" if score is not None else "unavailable model score"
    reason_codes = [
        {
            "code": f"RC-{index:02d}",
            "feature": str(driver.get("feature", "unknown feature")),
            "shap_value": float(driver.get("shap_value", 0.0)),
            "interpretation": "predictive association, not a causal effect",
        }
        for index, driver in enumerate(shap_drivers[:3], start=1)
    ]
    action_supported = any(
        item.get("changed_feature") for item in counterfactuals
    )
    return {
        "headline": f"{tier} review flag for {complaint}: {score_text}; human verification required.",
        "escalation_protocol": protocol,
        "sla_buffer_recommendation": (
            "Set the next review checkpoint using the agency-approved service target; "
            "this 30-day research benchmark is not an official SLA."
        ),
        "supervisor_action_items": [
            f"Verify the intake details and routing for {complaint} with {agency}.",
            "Review the top local reason codes against the original request; they are associations, not causes.",
            "Apply the agency's approved service target and crew policy before changing dispatch priority.",
        ],
        "reason_codes": reason_codes,
        "counterfactual_status": (
            "A candidate is available for human review."
            if action_supported
            else "No empirically validated operational intervention is available."
        ),
        "scientific_caveat": (
            "The shipped model emits uncalibrated scores. SHAP drivers describe fitted-model "
            "associations, not causal proof; use this output for human review, not automated dispatch."
        ),
    }


def parse_natural_language_triage_query(
    query: str,
    available_boroughs: list[str],
    available_complaints: list[str],
) -> dict[str, Any]:
    """Extract deterministic queue filters; risk thresholds refer to raw scores."""
    text = " ".join(query.casefold().split())
    borough = next(
        (
            value
            for value in sorted(available_boroughs, key=len, reverse=True)
            if re.search(r"(?<!\w)" + re.escape(value.casefold()) + r"(?!\w)", text)
        ),
        None,
    )
    borough_aliases = {
        "the bronx": "BRONX",
        "bronx": "BRONX",
        "staten island": "STATEN ISLAND",
    }
    if borough is None:
        for alias, canonical in borough_aliases.items():
            if alias in text:
                borough = next(
                    (value for value in available_boroughs if value.casefold() == canonical.casefold()),
                    canonical,
                )
                break

    complaint = next(
        (
            value
            for value in sorted(available_complaints, key=len, reverse=True)
            if value.casefold() in text
        ),
        None,
    )
    risk_match = re.search(
        r"\b(?:above|over|at least|greater than|>=)\s*(\d+(?:\.\d+)?)\s*(%)?",
        text,
    )
    min_risk = None
    if risk_match:
        parsed = float(risk_match.group(1))
        min_risk = parsed / 100 if risk_match.group(2) or parsed > 1 else parsed
        min_risk = min(max(min_risk, 0.0), 1.0)
    elif re.search(r"\bcritical\b", text):
        min_risk = 0.75
    elif re.search(r"\bhigh(?:est)?\b", text):
        min_risk = 0.5
    elif re.search(r"\bmoderate\b", text):
        min_risk = 0.25

    hour_range: list[list[int]] = []
    if "night" in text or "overnight" in text:
        hour_range = [[0, 5], [20, 23]]
    else:
        hour_match = re.search(
            r"\b(?:after|at|around)\s+(\d{1,2})(?::\d{2})?\s*(am|pm)\b",
            text,
        )
        if hour_match:
            hour = int(hour_match.group(1)) % 12
            if hour_match.group(2) == "pm":
                hour += 12
            hour_range = [[hour, 23] if "after" in text else [hour, hour]]
        else:
            exact_hour = re.search(r"\b(\d{1,2})\s*(am|pm)\b", text)
            if exact_hour:
                hour = int(exact_hour.group(1)) % 12
                if exact_hour.group(2) == "pm":
                    hour += 12
                hour_range = [[hour, hour]]

    return {
        "borough": borough,
        "complaint_type": complaint,
        "min_risk": min_risk,
        "hour_range": hour_range,
        "weekend_only": bool(
            re.search(r"\b(weekend|weekends|saturday|sunday)\b", text)
        ),
        "action_mode": "simulate" if re.search(r"\bsimulat(?:e|ion|ing)\b", text) else "filter",
        "risk_measure": "uncalibrated_model_score",
    }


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
