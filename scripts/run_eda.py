"""Generate measured EDA findings and interactive figures from the acquired real-data sample."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px

from civicsense.data import build_training_data, data_quality_summary

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "raw" / "nyc_311_sample.csv"
REPORT_DIR = ROOT / "reports" / "generated"
FIGURE_DIR = ROOT / "reports" / "figures"
MIN_GROUP_SIZE = 100


def _rate_summary(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    summary = (
        frame.groupby(column, dropna=False)["sla_breach"]
        .agg(["count", "mean"])
        .rename(columns={"count": "resolved_requests", "mean": "over_30_day_rate"})
        .reset_index()
    )
    return summary.loc[summary["resolved_requests"] >= MIN_GROUP_SIZE].sort_values(
        "over_30_day_rate", ascending=False
    )


def generate_eda(raw: pd.DataFrame) -> dict:
    x, y, labeled, _ = build_training_data(raw)
    sample_quality = data_quality_summary(raw)
    overall_rate = float(y.mean())
    labeled = labeled.copy()
    labeled["created_weekday_name"] = labeled["created_date"].dt.day_name()
    labeled["created_weekpart"] = labeled["created_date"].dt.dayofweek.map(
        lambda value: "Weekend" if value >= 5 else "Weekday"
    )

    category_stats = _rate_summary(labeled, "complaint_type")
    borough_stats = _rate_summary(labeled, "borough")
    weekpart_stats = _rate_summary(labeled, "created_weekpart")
    if category_stats.empty or borough_stats.empty or weekpart_stats.empty:
        raise ValueError(
            "The sample does not contain enough resolved examples per category, borough, "
            "or weekpart to support the required findings."
        )

    highest_category = category_stats.iloc[0]
    lowest_category = category_stats.iloc[-1]
    highest_borough = borough_stats.iloc[0]
    lowest_borough = borough_stats.iloc[-1]
    weekparts = weekpart_stats.set_index("created_weekpart")
    weekday_rate = float(weekparts.loc["Weekday", "over_30_day_rate"])
    weekend_rate = float(weekparts.loc["Weekend", "over_30_day_rate"])

    findings = [
        {
            "finding": "Resolution outcomes differ substantially by complaint type.",
            "evidence": (
                f"Among categories with at least {MIN_GROUP_SIZE} valid resolved cases, "
                f"{highest_category['complaint_type']} had an observed over-30-day rate of "
                f"{highest_category['over_30_day_rate']:.1%} "
                f"(n={int(highest_category['resolved_requests']):,}); "
                f"{lowest_category['complaint_type']} had "
                f"{lowest_category['over_30_day_rate']:.1%} "
                f"(n={int(lowest_category['resolved_requests']):,})."
            ),
            "interpretation": (
                "Complaint type is a candidate intake-time predictor; the contrast is "
                "descriptive and may reflect different case mixes or operating practices."
            ),
            "operational_relevance": (
                "A queue should retain the complaint category as context and should not "
                "treat historical rates as agency service guarantees."
            ),
        },
        {
            "finding": "Observed benchmark rates vary across boroughs in this sample.",
            "evidence": (
                f"{highest_borough['borough']} had "
                f"{highest_borough['over_30_day_rate']:.1%} "
                f"(n={int(highest_borough['resolved_requests']):,}) versus "
                f"{lowest_borough['borough']} at "
                f"{lowest_borough['over_30_day_rate']:.1%} "
                f"(n={int(lowest_borough['resolved_requests']):,}); only groups with at "
                f"least {MIN_GROUP_SIZE} cases are included."
            ),
            "interpretation": (
                "Location may add predictive signal, but this comparison is not causal and "
                "must be checked for sample-selection and subgroup-performance effects."
            ),
            "operational_relevance": (
                "Borough can provide queue context; report subgroup errors before using "
                "location-based prioritization."
            ),
        },
        {
            "finding": "Creation weekday/weekend groups show different sample rates.",
            "evidence": (
                f"Weekday requests: {weekday_rate:.1%} over the benchmark "
                f"(n={int(weekparts.loc['Weekday', 'resolved_requests']):,}); "
                f"weekend requests: {weekend_rate:.1%} "
                f"(n={int(weekparts.loc['Weekend', 'resolved_requests']):,})."
            ),
            "interpretation": (
                "Creation-time calendar features may capture demand and service scheduling "
                "patterns, but the difference may be confounded by complaint mix."
            ),
            "operational_relevance": (
                "Weekday, hour, and month features are included as creation-time candidates; "
                "the temporal holdout is needed to assess stability."
            ),
        },
    ]

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    histogram = px.histogram(
        labeled.loc[labeled["duration_days"] >= 0],
        x="duration_days",
        nbins=60,
        title="Resolution duration among valid resolved requests",
        labels={"duration_days": "Elapsed calendar days"},
    )
    histogram.write_html(FIGURE_DIR / "resolution_duration.html", include_plotlyjs="cdn")
    category_chart = px.bar(
        category_stats.head(15).sort_values("over_30_day_rate"),
        x="over_30_day_rate",
        y="complaint_type",
        orientation="h",
        title=f"Complaint types with highest benchmark rates (n ≥ {MIN_GROUP_SIZE})",
        labels={"over_30_day_rate": "Over-30-day rate", "complaint_type": "Problem"},
    )
    category_chart.write_html(FIGURE_DIR / "benchmark_rate_by_problem.html", include_plotlyjs="cdn")
    borough_chart = px.bar(
        borough_stats.sort_values("over_30_day_rate"),
        x="borough",
        y="over_30_day_rate",
        title="Observed benchmark rates by borough",
        labels={"borough": "Borough", "over_30_day_rate": "Over-30-day rate"},
    )
    borough_chart.write_html(FIGURE_DIR / "benchmark_rate_by_borough.html", include_plotlyjs="cdn")

    report_lines = [
        "# Exploratory Data Analysis Findings",
        "",
        (
            "Generated from the locally acquired official NYC 311 sample. Rates describe this "
            "capped sample and the 30-calendar-day research benchmark; they are not official "
            "SLA breach rates or causal estimates."
        ),
        "",
        f"- Raw rows: {sample_quality['rows_received']:,}",
        f"- Valid resolved outcomes: {len(labeled):,}",
        f"- Benchmark prevalence: {overall_rate:.1%}",
        (
            f"- Right-censored open rows excluded from training: "
            f"{sample_quality['missing_closed_date_right_censored']:,}"
        ),
        (
            f"- Duplicate request IDs removed during cleaning: "
            f"{sample_quality['duplicate_request_ids_removed']:,}"
        ),
        "",
        "## Evidence-based findings",
        "",
    ]
    for index, finding in enumerate(findings, start=1):
        report_lines.extend(
            [
                f"### Finding {index}: {finding['finding']}",
                "",
                f"- **Observed:** {finding['evidence']}",
                f"- **Interpretation:** {finding['interpretation']}",
                f"- **Operational relevance:** {finding['operational_relevance']}",
                "",
            ]
        )
    report_lines.extend(
        [
            "## Figures",
            "",
            "- `../figures/resolution_duration.html` — resolution-time histogram and outlier context.",
            "- `../figures/benchmark_rate_by_problem.html` — category-level target comparison.",
            "- `../figures/benchmark_rate_by_borough.html` — borough comparison.",
            "",
            (
                "Group comparisons use a minimum of 100 resolved examples and are descriptive. "
                "The capped sample is not random; findings require caution and temporal test results."
            ),
        ]
    )
    multivariate = (
        labeled.groupby(["complaint_type", "borough"], dropna=False)["sla_breach"]
        .agg(resolved_requests="size", over_30_day_rate="mean")
        .reset_index()
    )
    multivariate = multivariate.loc[
        multivariate["resolved_requests"] >= MIN_GROUP_SIZE
    ].sort_values(
        ["over_30_day_rate", "resolved_requests"], ascending=[False, False]
    ).head(25)
    report_lines.extend(
        [
            "## Univariate, bivariate, and multivariate summary",
            "",
            "- Univariate: resolution duration, request volume, category/borough counts, and missingness are summarized above.",
            "- Bivariate: category and borough target rates, plus weekday/weekend comparisons, are measured with support thresholds.",
            "- Multivariate: complaint-type and borough combinations are listed below; rates remain sample associations and require subgroup caution.",
            "",
        ]
    )
    for _, row in multivariate.head(10).iterrows():
        report_lines.append(
            f"- {row['complaint_type']} in {row['borough']}: "
            f"{row['over_30_day_rate']:.1%} (n={int(row['resolved_requests']):,})"
        )
    (REPORT_DIR / "EDA_FINDINGS.md").write_text("\n".join(report_lines), encoding="utf-8")
    (REPORT_DIR / "eda_summary.json").write_text(
        json.dumps(
            {
                "rows": sample_quality["rows_received"],
                "resolved_rows": len(labeled),
                "target_prevalence": overall_rate,
                "quality": sample_quality,
                "findings": findings,
                "complaint_type_rates": category_stats.to_dict(orient="records"),
                "borough_rates": borough_stats.to_dict(orient="records"),
                "weekpart_rates": weekpart_stats.to_dict(orient="records"),
                "multivariate_combinations": multivariate.to_dict(orient="records"),
                "engineered_features": list(x.columns),
            },
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    return {"quality": sample_quality, "findings": findings}


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Data not found at {DATA_PATH}; run `python -m civicsense.ingest`.")
    source = pd.read_csv(DATA_PATH, dtype={"unique_key": "string"}, low_memory=False)
    result = generate_eda(source)
    for index, finding in enumerate(result["findings"], start=1):
        print(f"{index}. {finding['finding']} {finding['evidence']}")


if __name__ == "__main__":
    main()
