"""Privacy-limited aggregate reporting for filtered NYC 311 sample records."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

REPORT_COLUMNS = [
    "created_from",
    "created_to",
    "selected_borough",
    "selected_complaint_type",
    "group_type",
    "group_value",
    "request_count",
    "resolved_count",
    "outcome_unknown_count",
    "invalid_outcome_count",
    "benchmark_breach_count",
    "benchmark_rate",
    "median_resolution_days",
]


def _group_breakdown(frame: pd.DataFrame, dimension: str) -> pd.DataFrame:
    columns = [
        "group_value",
        "request_count",
        "resolved_count",
        "outcome_unknown_count",
        "invalid_outcome_count",
        "benchmark_breach_count",
        "benchmark_rate",
        "median_resolution_days",
    ]
    if frame.empty:
        return pd.DataFrame(columns=columns)

    working = pd.DataFrame(
        {
            "group_value": frame[dimension].fillna("Unknown").astype(str).to_numpy(),
            "target": frame["_report_target"].to_numpy(),
            "duration": frame["_report_duration"].to_numpy(),
            "outcome_unknown": frame["_report_open"].to_numpy(),
            "invalid_outcome": frame["_report_invalid"].to_numpy(),
        }
    )
    grouped = (
        working.groupby("group_value", dropna=False)
        .agg(
            request_count=("group_value", "size"),
            resolved_count=("target", "count"),
            outcome_unknown_count=("outcome_unknown", "sum"),
            invalid_outcome_count=("invalid_outcome", "sum"),
            benchmark_breach_count=("target", "sum"),
            median_resolution_days=("duration", "median"),
        )
        .reset_index()
    )
    grouped["benchmark_breach_count"] = grouped["benchmark_breach_count"].fillna(0).astype(int)
    grouped["benchmark_rate"] = [
        float(breaches / resolved) if resolved else None
        for breaches, resolved in zip(
            grouped["benchmark_breach_count"], grouped["resolved_count"]
        )
    ]
    return grouped.loc[:, columns].sort_values(
        ["request_count", "group_value"], ascending=[False, True]
    ).reset_index(drop=True)


def summarize_filtered_requests(
    records: pd.DataFrame,
    start_date: date | None = None,
    end_date: date | None = None,
    borough: str = "All",
    complaint_type: str = "All",
) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Filter intake dates and summarize counts without exporting request-level data."""
    required = {"created_date", "sla_breach"}
    missing = required.difference(records.columns)
    if missing:
        raise ValueError(f"Report data is missing required columns: {sorted(missing)}")
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValueError("Report start date must be on or before the end date.")

    filtered = records.copy()
    created = pd.to_datetime(filtered["created_date"], errors="coerce")
    if start_date is not None:
        filtered = filtered.loc[created >= pd.Timestamp(start_date)].copy()
        created = created.loc[filtered.index]
    if end_date is not None:
        end_exclusive = pd.Timestamp(end_date + timedelta(days=1))
        filtered = filtered.loc[created < end_exclusive].copy()
    if borough != "All":
        if "borough" not in filtered:
            raise ValueError("Borough filtering is unavailable because the field is missing.")
        filtered = filtered.loc[
            filtered["borough"].fillna("Unknown").astype(str) == borough
        ].copy()
    if complaint_type != "All":
        if "complaint_type" not in filtered:
            raise ValueError(
                "Complaint-type filtering is unavailable because the field is missing."
            )
        filtered = filtered.loc[
            filtered["complaint_type"].fillna("Unknown").astype(str) == complaint_type
        ].copy()

    target = pd.to_numeric(filtered["sla_breach"], errors="coerce")
    if "duration_days" in filtered:
        duration = pd.to_numeric(filtered["duration_days"], errors="coerce")
    else:
        duration = pd.Series(float("nan"), index=filtered.index)
    if "closed_date" in filtered:
        outcome_unknown = filtered["closed_date"].isna()
    else:
        outcome_unknown = target.isna()
    invalid_outcome = target.isna() & ~outcome_unknown
    filtered["_report_target"] = target
    filtered["_report_duration"] = duration.where(target.notna())
    filtered["_report_open"] = outcome_unknown.astype("int8")
    filtered["_report_invalid"] = invalid_outcome.astype("int8")

    resolved = target.dropna()
    valid_duration = duration.loc[target.notna()].dropna()
    breach_count = int(resolved.sum()) if not resolved.empty else 0
    summary = {
        "sample_rows": len(records),
        "request_count": len(filtered),
        "resolved_count": int(target.notna().sum()),
        "outcome_unknown_count": int(outcome_unknown.sum()),
        "invalid_outcome_count": int(invalid_outcome.sum()),
        "benchmark_breach_count": breach_count,
        "benchmark_rate": float(resolved.mean()) if not resolved.empty else None,
        "median_resolution_days": (
            float(valid_duration.median()) if not valid_duration.empty else None
        ),
        "filters": {
            "created_from": start_date.isoformat() if start_date else "All",
            "created_to": end_date.isoformat() if end_date else "All",
            "borough": borough,
            "complaint_type": complaint_type,
        },
    }
    borough_breakdown = (
        _group_breakdown(filtered, "borough") if "borough" in filtered else pd.DataFrame()
    )
    category_breakdown = (
        _group_breakdown(filtered, "complaint_type")
        if "complaint_type" in filtered
        else pd.DataFrame()
    )
    return summary, borough_breakdown, category_breakdown


def aggregate_report_csv(
    summary: dict,
    borough_breakdown: pd.DataFrame,
    category_breakdown: pd.DataFrame,
) -> bytes:
    """Serialize aggregate report rows only; request IDs and coordinates are never included."""
    filters = summary["filters"]
    filter_columns = {
        "created_from": filters["created_from"],
        "created_to": filters["created_to"],
        "selected_borough": filters["borough"],
        "selected_complaint_type": filters["complaint_type"],
    }
    rows = [
        {
            **filter_columns,
            "group_type": "overall",
            "group_value": "Selected sample",
            "request_count": summary["request_count"],
            "resolved_count": summary["resolved_count"],
            "outcome_unknown_count": summary["outcome_unknown_count"],
            "invalid_outcome_count": summary["invalid_outcome_count"],
            "benchmark_breach_count": summary["benchmark_breach_count"],
            "benchmark_rate": summary["benchmark_rate"],
            "median_resolution_days": summary["median_resolution_days"],
        }
    ]
    for group_type, breakdown in (
        ("borough", borough_breakdown),
        ("complaint_type", category_breakdown),
    ):
        for record in breakdown.to_dict(orient="records"):
            rows.append({**filter_columns, "group_type": group_type, **record})
    return pd.DataFrame(rows, columns=REPORT_COLUMNS).to_csv(index=False).encode("utf-8")


def _pdf_table(rows: list[list[str]]) -> Table:
    table = Table(rows, colWidths=[2.5 * inch, 4.35 * inch], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15324B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCD7E0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F8")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def generate_report_pdf(
    summary: dict,
    borough_breakdown: pd.DataFrame,
    category_breakdown: pd.DataFrame,
    model_metrics: dict | None = None,
) -> bytes:
    """Create an in-memory PDF with filtered aggregates and benchmark caveats."""
    styles = getSampleStyleSheet()
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="CivicSense AI Filtered Sample Report",
        author="CivicSense AI",
    )
    story = [
        Paragraph("CivicSense AI - Filtered Request Portfolio Report", styles["Title"]),
        Paragraph(
            "Aggregate analysis of the locally loaded NYC 311 sample. "
            "The 30-calendar-day outcome is a research benchmark, not an official NYC SLA.",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        Paragraph("Generated: " + escape(datetime.now().astimezone().isoformat(timespec="minutes")), styles["Normal"]),
        Paragraph("Selected filters", styles["Heading2"]),
    ]
    filter_rows = [["Filter", "Selection"]]
    filter_labels = {
        "created_from": "Creation date from",
        "created_to": "Creation date to",
        "borough": "Borough",
        "complaint_type": "Complaint type",
    }
    filter_rows.extend(
        [[label, escape(str(summary["filters"][key]))] for key, label in filter_labels.items()]
    )
    story.extend(
        [
            _pdf_table(filter_rows),
            Spacer(1, 10),
            Paragraph("Portfolio summary", styles["Heading2"]),
        ]
    )
    rate = (
        f"{summary['benchmark_rate']:.1%}"
        if summary["benchmark_rate"] is not None
        else "Unavailable (no resolved outcomes)"
    )
    median = (
        f"{summary['median_resolution_days']:.2f} calendar days"
        if summary["median_resolution_days"] is not None
        else "Unavailable"
    )
    summary_rows = [
        ["Measure", "Observed value"],
        ["Requests in loaded sample", f"{summary['sample_rows']:,}"],
        ["Requests matching filters", f"{summary['request_count']:,}"],
        ["Resolved outcomes", f"{summary['resolved_count']:,}"],
        ["Open/outcome-unknown", f"{summary['outcome_unknown_count']:,}"],
        ["Closed but invalid/unlabeled", f"{summary['invalid_outcome_count']:,}"],
        ["Over-30-day benchmark positives", f"{summary['benchmark_breach_count']:,}"],
        ["Benchmark rate among resolved", rate],
        ["Median resolution time", median],
    ]
    story.extend(
        [
            _pdf_table(summary_rows),
            Spacer(1, 10),
            Paragraph("Borough breakdown", styles["Heading2"]),
        ]
    )

    def breakdown_rows(frame: pd.DataFrame) -> list[list[str]]:
        rows = [["Group", "Requests / resolved / benchmark positives"]]
        for record in frame.head(12).to_dict(orient="records"):
            value = escape(str(record["group_value"]))
            rows.append(
                [
                    value,
                    (
                        f"{record['request_count']:,} / {record['resolved_count']:,} / "
                        f"{record['benchmark_breach_count']:,}"
                    ),
                ]
            )
        if len(rows) == 1:
            rows.append(["No matching records", "0 / 0 / 0"])
        return rows

    story.extend(
        [
            _pdf_table(breakdown_rows(borough_breakdown)),
            Spacer(1, 10),
            Paragraph("Complaint-type breakdown (top 12 by request count)", styles["Heading2"]),
            _pdf_table(breakdown_rows(category_breakdown)),
        ]
    )
    test_metrics = (model_metrics or {}).get("test_metrics", {})
    if test_metrics:
        story.extend(
            [
                Spacer(1, 10),
                Paragraph("Saved model evaluation (separate chronological test set)", styles["Heading2"]),
                Paragraph(
                    "These are overall held-out metrics, not metrics recalculated for the selected filters. "
                    "Scores are uncalibrated.",
                    styles["BodyText"],
                ),
                _pdf_table(
                    [
                        ["Metric", "Value"],
                        ["Accuracy", f"{test_metrics['accuracy']:.3f}"],
                        ["Precision / recall / F1", f"{test_metrics['precision']:.3f} / {test_metrics['recall']:.3f} / {test_metrics['f1']:.3f}"],
                        ["ROC AUC / average precision", f"{test_metrics['roc_auc']:.3f} / {test_metrics['average_precision']:.3f}"],
                    ]
                ),
            ]
        )
    story.extend(
        [
            Spacer(1, 10),
            Paragraph(
                "This sample is capped and non-random. Open requests have unknown eventual outcomes. "
                "Group rates are descriptive, not causal or service guarantees. Use this report for "
                "human-reviewed research only.",
                styles["BodyText"],
            ),
        ]
    )
    document.build(story)
    return buffer.getvalue()
