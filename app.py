"""CivicSense AI Streamlit application."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import pydeck as pdk
import streamlit as st

from civicsense.assistant import answer_question
from civicsense.batch import MAX_BATCH_BYTES, prediction_export, validate_batch
from civicsense.config import MODEL_DIR, REPORT_DIR, TARGET_THRESHOLD_DAYS
from civicsense.data import build_training_data, clean_records, data_quality_summary
from civicsense.explainability import global_shap_importance, local_shap_reasons, shap_explanations
from civicsense.predict import load_model, predict_requests
from civicsense.reporting import (
    aggregate_report_csv,
    generate_report_pdf,
    summarize_filtered_requests,
)
from civicsense.ui import (
    NAVIGATION_GROUPS,
    apply_plot_theme,
    build_urban_terrain,
    inject_theme,
    render_brand,
    render_page_intro,
    render_status_strip,
)

DATA_PATH = Path(__file__).resolve().parent / "data" / "raw" / "nyc_311_sample.csv"
METRICS_PATH = REPORT_DIR / "model_metrics.json"

st.set_page_config(
    page_title="CivicSense AI | NYC 311 Operations",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="auto",
)

inject_theme()


@st.cache_data(show_spinner="Loading the local NYC 311 sample...")
def load_records(path: str) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"unique_key": "string"}, low_memory=False)


@st.cache_resource(show_spinner=False)
def get_model(path: str):
    return load_model(Path(path))


def _show_setup_state() -> None:
    st.title("CivicSense AI")
    st.subheader("311 Service Request Resolution-Risk Decision Support")
    st.info(
        "The local dataset has not been acquired yet. From the project root, run "
        "`python -m civicsense.ingest`, then `python -m civicsense.train`."
    )
    st.caption(
        "The NYC Open Data sample is bounded and locally stored. Open requests have "
        "unknown outcomes; the 30-day target is a research benchmark, not an official SLA."
    )


if not DATA_PATH.exists():
    _show_setup_state()
    st.stop()

raw = load_records(str(DATA_PATH))
records, quality = clean_records(raw)
model = get_model(str(MODEL_DIR / "civicsense_pipeline.joblib")) if (
    MODEL_DIR / "civicsense_pipeline.joblib"
).exists() else None

render_brand()
st.sidebar.caption("NYC 311 · Human-reviewed operations support")
st.sidebar.markdown("### CivicSense AI")
if "current_page" not in st.session_state:
    st.session_state["current_page"] = "Executive dashboard"


def _navigate_to(page_name: str) -> None:
    st.session_state["current_page"] = page_name


page_index = 0
for group_name, group_pages in NAVIGATION_GROUPS:
    st.sidebar.caption(group_name)
    for page_name in group_pages:
        page_index += 1
        page_key = "nav_" + "_".join(page_name.casefold().split())
        st.sidebar.button(
            f"{page_index:02d}   {page_name}",
            key=page_key,
            type="primary" if st.session_state["current_page"] == page_name else "secondary",
            use_container_width=True,
            on_click=_navigate_to,
            args=(page_name,),
        )
page = st.session_state["current_page"]
st.sidebar.divider()
st.sidebar.caption(f"Local sample: {len(records):,} source records")
if model is None:
    st.sidebar.warning("No trained model loaded")
else:
    st.sidebar.success("Saved model loaded")

page_decks = {
    "Executive dashboard": "Command view of the capped 311 sample, historical outcomes, portfolio signals, and model status.",
    "Complaint explorer": "Search and filter sampled 311 records while precise addresses and coordinates remain withheld.",
    "Risk prioritization queue": "Rank currently open sampled requests using the saved uncalibrated model score for human investigation.",
    "Case investigation": "Inspect a request's context, outcome state, prediction, and local model attribution.",
    "Prediction studio": "Submit intake-time attributes and produce a transparent uncalibrated research-benchmark ranking.",
    "Batch prediction center": "Validate and score a bounded CSV without using post-intake or outcome fields.",
    "Model evaluation": "Inspect real chronological validation, held-out test, threshold, and error evidence.",
    "Reports center": "Filter aggregate sample evidence and export privacy-limited PDF or CSV reports.",
    "Explainability lab": "Inspect global permutation-SHAP attribution from real resolved sample records.",
    "Urban intelligence map": "Explore rounded NYC coordinates and borough-level sample coverage.",
    "Data quality": "Audit source completeness, validity, censoring, outliers, and schema.",
    "Grounded analytics assistant": "Ask supported local questions and receive data-frame calculations with visible evidence.",
}
render_page_intro(page, page_decks[page])
open_count = int(records["closed_date"].isna().sum()) if "closed_date" in records else 0
resolved_count = int(records["sla_breach"].notna().sum()) if "sla_breach" in records else 0
render_status_strip([
    ("Dataset", f"{len(records):,} local rows"),
    ("Outcome coverage", f"{resolved_count:,} resolved"),
    ("Open/unknown", f"{open_count:,} cases"),
    ("Model", "Loaded" if model is not None else "Untrained"),
])
st.caption(
    f"Research benchmark: closure after more than {TARGET_THRESHOLD_DAYS} calendar days. "
    "All scores are uncalibrated model rankings, not official SLA determinations or calibrated probabilities."
)


def _outcome_rows(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.loc[frame["sla_breach"].notna()].copy()


def _require_model() -> bool:
    if model is None:
        st.info("Train the real-data pipeline first: `python -m civicsense.train`.")
        return False
    return True


def _empty_map_message() -> bool:
    for column in ("latitude", "longitude"):
        if column not in records.columns:
            st.info("No coordinates were included in this acquisition.")
            return True
    if records[["latitude", "longitude"]].dropna().empty:
        st.info("No valid coordinates are available in the local sample.")
        return True
    return False


if page == "Executive dashboard":
    resolved = _outcome_rows(records)
    open_cases = records.loc[records["closed_date"].isna()]
    valid_duration = records.loc[
        records["duration_days"].notna() & (records["duration_days"] >= 0),
        "duration_days",
    ]
    kpis = st.columns(4)
    kpis[0].metric("Requests in sample", f"{len(records):,}")
    kpis[1].metric("Resolved outcomes", f"{len(resolved):,}")
    kpis[2].metric("Open / unknown outcome", f"{len(open_cases):,}")
    breach_rate = float(resolved["sla_breach"].mean()) if not resolved.empty else float("nan")
    kpis[3].metric(
        "Over 30-day benchmark",
        f"{breach_rate:.1%}" if pd.notna(breach_rate) else "Unavailable",
    )

    st.subheader("Portfolio signals")
    signal_columns = st.columns(3)
    label_coverage = len(resolved) / len(records) if len(records) else 0
    signal_columns[0].metric("Resolved-label coverage", f"{label_coverage:.1%}")
    signal_columns[1].metric(
        "Open outcomes to monitor",
        f"{len(open_cases):,}",
        help="These requests are right-censored and are not labeled as successful or failed.",
    )
    supported_types = (
        resolved.groupby("complaint_type", dropna=False)
        .agg(
            resolved_cases=("sla_breach", "size"),
            benchmark_rate=("sla_breach", "mean"),
        )
        .query("resolved_cases >= 100")
        .sort_values(["benchmark_rate", "resolved_cases"], ascending=False)
    )
    if supported_types.empty:
        signal_columns[2].metric("Highest supported category rate", "Not available")
        st.caption("Category comparison requires at least 100 resolved sample cases per category.")
    else:
        leading_type = supported_types.iloc[0]
        signal_columns[2].metric(
            "Highest supported category rate",
            f"{leading_type['benchmark_rate']:.1%}",
            help="Descriptive sample association; not a causal finding or official SLA.",
        )
        signal_columns[2].caption(
            f"{supported_types.index[0]} · {int(leading_type['resolved_cases']):,} resolved cases"
        )
    st.caption(
        "Signals summarize this capped sample. Use them to guide human review, not to automate "
        "case outcomes or infer causes."
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Request volume over time")
        monthly = records.dropna(subset=["created_date"]).copy()
        monthly["created_month"] = monthly["created_date"].dt.to_period("M").astype(str)
        volume = monthly.groupby("created_month", as_index=False).size()
        volume_chart = px.area(
            volume,
            x="created_month",
            y="size",
            markers=True,
            labels={"created_month": "Creation month", "size": "Requests"},
        )
        volume_chart.update_traces(
            line={"color": "#35D5E8", "width": 3},
            marker={"size": 6, "color": "#35D5E8"},
            fillcolor="rgba(53,213,232,.10)",
        )
        st.plotly_chart(
            apply_plot_theme(volume_chart),
            width="stretch",
        )
    with right:
        st.subheader("Resolution time distribution")
        if valid_duration.empty:
            st.info("No valid resolved records in the sample.")
        else:
            duration_chart = px.histogram(
                resolved.loc[resolved["duration_days"] >= 0],
                x="duration_days",
                nbins=40,
                labels={"duration_days": "Elapsed calendar days"},
                title="Closed requests only",
            )
            duration_chart.update_traces(
                marker={"color": "#648BFF", "line": {"color": "#35D5E8", "width": 0.5}},
                opacity=0.88,
            )
            st.plotly_chart(
                apply_plot_theme(duration_chart),
                width="stretch",
            )
    st.subheader("Requests by borough")
    borough_counts = records["borough"].value_counts().rename_axis("borough").reset_index(name="requests")
    borough_chart = px.bar(
        borough_counts,
        x="borough",
        y="requests",
        color="requests",
        color_continuous_scale=["#17243A", "#648BFF", "#35D5E8"],
    )
    borough_chart.update_traces(marker={"line": {"width": 0}})
    st.plotly_chart(
        apply_plot_theme(borough_chart),
        width="stretch",
    )
    if model is not None and not open_cases.empty:
        queue = predict_requests(model, open_cases)
        st.subheader("Highest-scored recent open requests")
        st.dataframe(
            queue.sort_values("risk_score", ascending=False)
            .head(10)[["unique_key", "complaint_type", "borough", "created_date", "risk_score", "risk_category"]],
            width="stretch",
            hide_index=True,
        )
    st.caption(
        f"Median valid resolution time in this sample: "
        f"{valid_duration.median():.2f} calendar days."
        if not valid_duration.empty
        else "Median resolution time unavailable."
    )

elif page == "Complaint explorer":
    left, middle, right = st.columns(3)
    boroughs = ["All"] + sorted(records["borough"].dropna().astype(str).unique().tolist())
    categories = ["All"] + sorted(records["complaint_type"].dropna().astype(str).unique().tolist())
    selected_borough = left.selectbox("Borough", boroughs)
    selected_category = middle.selectbox("Problem / complaint type", categories)
    query = right.text_input("Search request ID")
    filtered = records.copy()
    if selected_borough != "All":
        filtered = filtered.loc[filtered["borough"] == selected_borough]
    if selected_category != "All":
        filtered = filtered.loc[filtered["complaint_type"] == selected_category]
    if query.strip() and "unique_key" in filtered:
        filtered = filtered.loc[filtered["unique_key"].astype(str).str.contains(query.strip(), regex=False)]
    st.caption(f"{len(filtered):,} matching sampled records")
    columns = [
        name for name in (
            "unique_key", "created_date", "closed_date", "agency",
            "complaint_type", "borough", "status", "duration_days", "sla_breach",
        ) if name in filtered.columns
    ]
    st.dataframe(filtered[columns].head(1000), width="stretch", hide_index=True)
    st.caption("At most 1,000 matching rows are displayed. Addresses and precise coordinates are withheld.")

elif page == "Risk prioritization queue":
    if _require_model():
        if st.button("Score currently open sampled requests", type="primary"):
            open_cases = records.loc[
                records["closed_date"].isna() & records["created_date"].notna()
            ].copy()
            if open_cases.empty:
                st.info("There are no currently open requests in this local sample.")
            else:
                queue = predict_requests(model, open_cases)
                st.session_state["risk_queue"] = queue.sort_values(
                    "risk_score", ascending=False
                )
        queue = st.session_state.get("risk_queue")
        if queue is not None:
            boroughs = ["All"] + sorted(queue["borough"].astype(str).unique().tolist())
            selected = st.selectbox("Filter borough", boroughs)
            visible = queue if selected == "All" else queue.loc[queue["borough"] == selected]
            st.caption(
                f"{len(visible):,} open requests; sort order is an uncalibrated score, "
                "not a probability or confirmed breach."
            )
            st.dataframe(
                visible[
                    ["unique_key", "complaint_type", "borough", "created_date", "risk_score", "risk_category"]
                ],
                width="stretch",
                hide_index=True,
            )
            export_columns = [
                "unique_key",
                "complaint_type",
                "borough",
                "created_date",
                "risk_score",
                "risk_category",
            ]
            csv = visible[export_columns].to_csv(index=False).encode("utf-8")
            st.download_button(
                "Export visible queue as CSV",
                csv,
                file_name="civicsense_open_request_risk_queue.csv",
                mime="text/csv",
            )
        else:
            st.info("Run the scoring action to populate the queue from actual open source records.")

elif page == "Case investigation":
    identifiers = records["unique_key"].dropna().astype(str)
    case_id = st.text_input("NYC 311 request ID", value="")
    if st.button("Investigate request", type="primary"):
        matches = records.loc[records["unique_key"].astype(str) == case_id.strip()]
        if matches.empty:
            st.error("That request ID is not in the locally acquired sample.")
        else:
            case = matches.iloc[[0]].copy()
            st.session_state["investigation_case"] = case
    case = st.session_state.get("investigation_case")
    if case is not None:
        details = case.iloc[0]
        st.write(
            {
                "Request ID": str(details.get("unique_key", "")),
                "Problem": details.get("complaint_type", "Unknown"),
                "Agency": details.get("agency", "Unknown"),
                "Borough": details.get("borough", "Unknown"),
                "Created": str(details.get("created_date", "")),
                "Outcome": (
                    "Open; final outcome unknown"
                    if pd.isna(details.get("closed_date"))
                    else (
                        f"Closed after {details.get('duration_days'):.2f} calendar days"
                        if pd.notna(details.get("duration_days"))
                        and details.get("duration_days") >= 0
                        else "Closure date precedes creation date; outcome excluded as invalid"
                    )
                ),
            }
        )
        if _require_model():
            prediction = predict_requests(model, case)
            score = float(prediction.iloc[0]["risk_score"])
            st.metric("Uncalibrated risk ranking score", f"{score:.3f}")
            st.caption(str(prediction.iloc[0]["score_interpretation"]))
            if st.button("Explain this case with SHAP"):
                explanation = shap_explanations(model, case, records, max_rows=1)
                st.dataframe(local_shap_reasons(explanation), hide_index=True, width="stretch")
                st.caption(
                    "Positive SHAP values push the model score toward the 30-day benchmark. "
                    "Contributions describe model behavior, not causality."
                )

elif page == "Prediction studio":
    if _require_model():
        with st.form("prediction_form"):
            left, right = st.columns(2)
            category_options = sorted(records["complaint_type"].dropna().astype(str).unique().tolist())
            agency_options = sorted(records["agency"].dropna().astype(str).unique().tolist())
            borough_options = sorted(records["borough"].dropna().astype(str).unique().tolist())
            location_options = sorted(records["location_type"].dropna().astype(str).unique().tolist())
            channel_options = sorted(
                records["open_data_channel_type"].dropna().astype(str).unique().tolist()
            )
            complaint_type = left.selectbox("Problem / complaint type", category_options)
            agency = right.selectbox("Responding agency", agency_options)
            borough = left.selectbox("Borough", borough_options)
            location_type = right.selectbox("Location type", location_options)
            channel = left.selectbox("Submission channel", channel_options)
            created_day = right.date_input("Request creation date")
            created_hour = left.slider("Creation hour", min_value=0, max_value=23, value=12)
            submitted = st.form_submit_button(
                "Estimate research-benchmark risk",
                type="primary",
            )
        if submitted:
            request = pd.DataFrame(
                [{
                    "created_date": pd.Timestamp(created_day) + pd.Timedelta(hours=created_hour),
                    "complaint_type": complaint_type,
                    "agency": agency,
                    "borough": borough,
                    "location_type": location_type,
                    "open_data_channel_type": channel,
                }]
            )
            score = float(predict_requests(model, request).iloc[0]["risk_score"])
            st.session_state["studio_request"] = request
            st.session_state["studio_score"] = score
        if "studio_score" in st.session_state:
            st.metric("Uncalibrated ranking score", f"{st.session_state['studio_score']:.3f}")
            st.caption(
                "This is not a calibrated probability. Actual benchmark outcomes are only known "
                "after a request closes."
            )
            if st.button("Show local SHAP reason codes"):
                explanation = shap_explanations(
                    model, st.session_state["studio_request"], records, max_rows=1
                )
                st.dataframe(local_shap_reasons(explanation), hide_index=True, width="stretch")

elif page == "Batch prediction center":
    if _require_model():
        uploaded = st.file_uploader("Upload request CSV", type=["csv"])
        st.caption(
            "Required: created_date. Categorical inputs may be supplied as agency, complaint_type, "
            "borough, location_type, and open_data_channel_type; omitted values are treated as Unknown. "
            "Unknown categories are handled by the fitted pipeline."
        )
        if uploaded is not None and st.button("Validate and score batch", type="primary"):
            payload = uploaded.getvalue()
            if len(payload) > MAX_BATCH_BYTES:
                st.error(f"CSV exceeds the {MAX_BATCH_BYTES // (1024 * 1024)} MiB upload limit.")
            else:
                try:
                    batch = pd.read_csv(io.BytesIO(payload), low_memory=False)
                except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
                    st.error(f"Could not read the uploaded CSV: {exc}")
                else:
                    try:
                        validated = validate_batch(batch)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        predictions = predict_requests(model, validated)
                        export = prediction_export(predictions)
                        st.success(f"Scored {len(export):,} uploaded records in memory.")
                        st.dataframe(export.head(1000), width="stretch", hide_index=True)
                        st.download_button(
                            "Download scored CSV",
                            export.to_csv(index=False).encode("utf-8"),
                            file_name="civicsense_batch_predictions.csv",
                            mime="text/csv",
                        )

elif page == "Model evaluation":
    if not METRICS_PATH.exists():
        st.info("No measured evaluation report yet. Run `python -m civicsense.train`.")
    else:
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        st.subheader("Chronological validation comparison")
        comparison = pd.DataFrame(metrics["comparison"])
        visible_metrics = [
            "model", "tuned", "accuracy", "precision", "recall", "f1",
            "roc_auc", "average_precision", "fit_seconds",
        ]
        st.dataframe(comparison[visible_metrics], width="stretch", hide_index=True)
        st.subheader("Untouched chronological test period")
        test = metrics["test_metrics"]
        metrics_cols = st.columns(6)
        for column, metric in zip(
            metrics_cols,
            ("accuracy", "precision", "recall", "f1", "roc_auc", "average_precision"),
        ):
            column.metric(metric.replace("_", " ").title(), f"{test[metric]:.3f}")
        calibration_cols = st.columns(3)
        if "brier_score" in test:
            calibration_cols[0].metric("Brier score", f"{test['brier_score']:.4f}")
        if "expected_calibration_error" in test:
            calibration_cols[1].metric(
                "Expected calibration error",
                f"{test['expected_calibration_error']:.4f}",
            )
        calibration_cols[2].metric(
            "Calibration status",
            "Not calibrated",
            help="Raw predict_proba scores remain uncalibrated.",
        )
        if test.get("calibration_bins"):
            calibration_frame = pd.DataFrame(test["calibration_bins"])
            calibration_chart = px.scatter(
                calibration_frame,
                x="mean_score",
                y="observed_positive_rate",
                size="count",
                hover_data=["lower", "upper", "count"],
                title="Reliability by score bin",
                labels={
                    "mean_score": "Mean model score",
                    "observed_positive_rate": "Observed positive rate",
                },
            )
            calibration_chart.add_shape(
                type="line",
                x0=0,
                y0=0,
                x1=1,
                y1=1,
                line={"color": "#9EADC2", "width": 1, "dash": "dot"},
            )
            st.plotly_chart(apply_plot_theme(calibration_chart), width="stretch")
        st.write("Confusion matrix (rows: actual 0/1; columns: predicted 0/1)")
        st.dataframe(
            pd.DataFrame(
                test["confusion_matrix"],
                index=["Actual 0", "Actual 1"],
                columns=["Predicted 0", "Predicted 1"],
            )
        )
        error_cols = st.columns(2)
        error_cols[0].metric("False positives", f"{test['false_positive_count']:,}")
        error_cols[1].metric("False negatives", f"{test['false_negative_count']:,}")
        roc = test["curves"]["roc"]
        roc_frame = pd.DataFrame(
            {
                "False positive rate": roc["false_positive_rate"],
                "True positive rate": roc["true_positive_rate"],
            }
        )
        pr = test["curves"]["precision_recall"]
        pr_frame = pd.DataFrame({"Recall": pr["recall"], "Precision": pr["precision"]})
        curve_left, curve_right = st.columns(2)
        with curve_left:
            st.plotly_chart(
                apply_plot_theme(px.line(
                    roc_frame,
                    x="False positive rate",
                    y="True positive rate",
                    title="Held-out test ROC curve",
                )),
                width="stretch",
            )
        with curve_right:
            st.plotly_chart(
                apply_plot_theme(px.line(
                    pr_frame,
                    x="Recall",
                    y="Precision",
                    title="Held-out test precision-recall curve",
                )),
                width="stretch",
            )
        st.caption(
            "Scores are uncalibrated. The final test partition was held out from candidate selection; "
            "review false negatives and false positives before operational interpretation."
        )

elif page == "Reports center":
    st.write(
        "Generate an on-demand summary from the loaded sample. Filters affect the aggregate "
        "counts and rates; exports do not contain request IDs, addresses, or coordinates."
    )
    created_dates = records["created_date"].dropna()
    if created_dates.empty:
        st.info("No valid creation dates are available for a filtered report.")
    else:
        minimum_date = created_dates.min().date()
        maximum_date = created_dates.max().date()
        filter_columns = st.columns(3)
        date_range = filter_columns[0].date_input(
            "Creation date range",
            value=(minimum_date, maximum_date),
            min_value=minimum_date,
            max_value=maximum_date,
            key="report_date_range",
        )
        borough_options = ["All"] + sorted(
            records["borough"].dropna().astype(str).unique().tolist()
        )
        category_options = ["All"] + sorted(
            records["complaint_type"].dropna().astype(str).unique().tolist()
        )
        selected_borough = filter_columns[1].selectbox(
            "Borough", borough_options, key="report_borough"
        )
        selected_category = filter_columns[2].selectbox(
            "Complaint type", category_options, key="report_complaint_type"
        )
        if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
            st.info("Select both a start and end date to generate the report.")
        else:
            report, borough_breakdown, category_breakdown = summarize_filtered_requests(
                records,
                start_date=date_range[0],
                end_date=date_range[1],
                borough=selected_borough,
                complaint_type=selected_category,
            )
            metrics_columns = st.columns(5)
            metrics_columns[0].metric("Matching requests", f"{report['request_count']:,}")
            metrics_columns[1].metric("Resolved outcomes", f"{report['resolved_count']:,}")
            metrics_columns[2].metric(
                "Outcome unknown", f"{report['outcome_unknown_count']:,}"
            )
            metrics_columns[3].metric(
                "Invalid outcomes excluded", f"{report['invalid_outcome_count']:,}"
            )
            rate_label = (
                f"{report['benchmark_rate']:.1%}"
                if report["benchmark_rate"] is not None
                else "N/A"
            )
            metrics_columns[4].metric("Research benchmark rate", rate_label)
            st.subheader("Borough aggregates")
            st.dataframe(borough_breakdown, hide_index=True, width="stretch")
            st.subheader("Complaint-type aggregates")
            st.dataframe(category_breakdown.head(25), hide_index=True, width="stretch")

            model_metrics = (
                json.loads(METRICS_PATH.read_text(encoding="utf-8"))
                if METRICS_PATH.exists()
                else None
            )
            pdf_report = generate_report_pdf(
                report, borough_breakdown, category_breakdown, model_metrics
            )
            csv_report = aggregate_report_csv(
                report, borough_breakdown, category_breakdown
            )
            download_columns = st.columns(2)
            download_columns[0].download_button(
                "Download filtered PDF report",
                data=pdf_report,
                file_name="civicsense_filtered_portfolio_report.pdf",
                mime="application/pdf",
                key="download_filtered_report_pdf",
            )
            download_columns[1].download_button(
                "Download aggregate CSV",
                data=csv_report,
                file_name="civicsense_filtered_aggregates.csv",
                mime="text/csv",
                key="download_filtered_report_csv",
            )
            st.caption(
                "Rates describe this capped sample and the 30-calendar-day research benchmark. "
                "The saved model metrics in the PDF are overall held-out results, not filtered metrics."
            )

elif page == "Explainability lab":
    st.write(
        "Global and local SHAP attributions use the saved pipeline, actual sampled requests, "
        "and the original intake-time feature names."
    )
    st.caption(
        "SHAP describes how features contribute to this fitted model's score relative to a "
        "background sample; it does not prove causation or policy relevance."
    )
    if _require_model():
        labeled_features, _, labeled, _ = build_training_data(raw)
        sample = labeled.sample(n=min(100, len(labeled)), random_state=42)
        if st.button("Compute real global SHAP values"):
            explanation = shap_explanations(model, sample, labeled, max_rows=100)
            importance = global_shap_importance(explanation)
            shap_chart = px.bar(
                importance.head(15).sort_values("mean_absolute_shap"),
                x="mean_absolute_shap",
                y="feature",
                orientation="h",
                labels={"mean_absolute_shap": "Mean absolute SHAP value", "feature": "Intake-time feature"},
                title="Global model attribution (sampled resolved cases)",
            )
            shap_chart.update_traces(
                marker={"color": "#A78BFA", "line": {"width": 0}}
            )
            st.plotly_chart(
                apply_plot_theme(shap_chart),
                width="stretch",
            )
            st.dataframe(importance, hide_index=True, width="stretch")
            st.caption(f"Computed on {len(sample):,} sampled, resolved records.")

elif page == "Urban intelligence map":
    if not _empty_map_message():
        coordinates = records.dropna(subset=["latitude", "longitude"]).copy()
        coordinates["latitude"] = pd.to_numeric(coordinates["latitude"], errors="coerce")
        coordinates["longitude"] = pd.to_numeric(coordinates["longitude"], errors="coerce")
        coordinates = coordinates.dropna(subset=["latitude", "longitude"])
        coordinates = coordinates.loc[
            coordinates["latitude"].between(40.4, 41.0)
            & coordinates["longitude"].between(-74.3, -73.6)
        ]
        if coordinates.empty:
            st.info("No valid NYC coordinates remain after range checks.")
        else:
            boroughs = ["All"] + sorted(coordinates["borough"].astype(str).unique().tolist())
            selected = st.selectbox("Borough filter", boroughs)
            if selected != "All":
                coordinates = coordinates.loc[coordinates["borough"] == selected]
            visualization = st.selectbox(
                "Visualization",
                ["3D closure-time terrain", "Interactive point map"],
                help="The 3D view aggregates resolved records into rounded spatial cells and can animate by creation year.",
            )
            if visualization == "3D closure-time terrain":
                terrain = build_urban_terrain(coordinates)
                if terrain.empty:
                    st.info(
                        "There are not enough resolved records in the selected area to show "
                        "the minimum-support 3D view."
                    )
                else:
                    animation = (
                        {"animation_frame": "creation_year"}
                        if terrain["creation_year"].nunique() > 1
                        else {}
                    )
                    animation_group = (
                        {"animation_group": "cell_id"}
                        if terrain["creation_year"].nunique() > 1
                        else {}
                    )
                    terrain_chart = px.scatter_3d(
                        terrain,
                        x="longitude_cell",
                        y="latitude_cell",
                        z="median_resolution_days",
                        color="benchmark_rate",
                        size="request_count",
                        hover_name="borough",
                        hover_data={
                            "creation_year": True,
                            "request_count": True,
                            "median_resolution_days": ":.1f",
                            "benchmark_rate": ":.1%",
                            "longitude_cell": False,
                            "latitude_cell": False,
                        },
                        color_continuous_scale=[
                            "#31C7A5",
                            "#35D5E8",
                            "#648BFF",
                            "#F16F7D",
                        ],
                        range_color=[0, 1],
                        labels={
                            "longitude_cell": "Longitude (rounded cell)",
                            "latitude_cell": "Latitude (rounded cell)",
                            "median_resolution_days": "Median resolution days",
                            "benchmark_rate": "Over-30-day benchmark rate",
                            "request_count": "Resolved requests",
                            "creation_year": "Created year",
                        },
                        title="Resolution-time terrain · actual resolved sample",
                        **animation,
                        **animation_group,
                    )
                    terrain_chart.update_layout(
                        scene={
                            "xaxis_title": "Longitude · rounded",
                            "yaxis_title": "Latitude · rounded",
                            "zaxis_title": "Median days to closure",
                            "aspectmode": "manual",
                            "aspectratio": {"x": 1, "y": 1, "z": 0.55},
                            "bgcolor": "rgba(0,0,0,0)",
                            "xaxis": {"gridcolor": "rgba(160,185,220,0.12)"},
                            "yaxis": {"gridcolor": "rgba(160,185,220,0.12)"},
                            "zaxis": {"gridcolor": "rgba(160,185,220,0.12)"},
                        },
                        height=620,
                        margin={"l": 8, "r": 8, "t": 58, "b": 8},
                        transition={"duration": 450},
                    )
                    terrain_chart.update_traces(marker={"opacity": 0.88})
                    st.plotly_chart(
                        apply_plot_theme(terrain_chart),
                        width="stretch",
                        key="urban_terrain_3d",
                    )
                    st.caption(
                        f"{len(terrain):,} rounded area/year cells from "
                        f"{int(terrain['request_count'].sum()):,} resolved requests. "
                        "Height is median closure time; color is the descriptive benchmark rate. "
                        "Cells below the minimum support are omitted."
                    )
            else:
                coordinates["lat"] = coordinates["latitude"].round(3)
                coordinates["lon"] = coordinates["longitude"].round(3)
                map_frame = coordinates[["lat", "lon"]].rename(
                    columns={"lat": "latitude", "lon": "longitude"}
                )
                scatter_layer = pdk.Layer(
                    "ScatterplotLayer",
                    data=map_frame,
                    get_position="[longitude, latitude]",
                    get_radius=90,
                    get_fill_color=[53, 213, 232, 150],
                    get_line_color=[100, 139, 255, 180],
                    line_width_min_pixels=1,
                    pickable=True,
                )
                st.pydeck_chart(
                    pdk.Deck(
                        map_style=None,
                        initial_view_state=pdk.ViewState(
                            latitude=40.7128,
                            longitude=-74.0060,
                            zoom=9.1,
                            pitch=35,
                            bearing=-8,
                        ),
                        layers=[scatter_layer],
                        tooltip={"text": "Rounded sample point"},
                    ),
                    width="stretch",
                )
                st.caption(
                    f"{len(coordinates):,} valid mapped source records; coordinates are rounded "
                    "to roughly 100-metre precision for display. Only NYC records are represented."
                )

elif page == "Data quality":
    st.subheader("Measured local-sample quality")
    st.json(data_quality_summary(raw))
    st.subheader("Source fields and inferred loaded types")
    schema = pd.DataFrame(
        {"field": records.columns.astype(str), "dtype": records.dtypes.astype(str).values}
    )
    st.dataframe(schema, hide_index=True, width="stretch")
    st.subheader("Resolution-time outlier check")
    durations = records.loc[records["duration_days"].notna() & (records["duration_days"] >= 0), "duration_days"]
    if durations.empty:
        st.info("No valid resolution durations to inspect.")
    else:
        q1, q3 = durations.quantile([0.25, 0.75])
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        st.write(
            {
                "Q1 days": float(q1),
                "Q3 days": float(q3),
                "IQR upper fence days": float(upper),
                "Above upper fence": int((durations > upper).sum()),
                "Outlier treatment": "Retained and reported; no evidence-based cap applied.",
            }
        )

elif page == "Grounded analytics assistant":
    st.write(
        "Ask questions in plain language. CivicSense interprets a bounded set of analytics "
        "intents and calculates each answer directly from the loaded NYC 311 sample."
    )
    st.caption(
        "Private/local by design: no prompt is sent to a hosted LLM. Answers show aggregate "
        "evidence where available; predictions are uncalibrated and all outcomes require human review."
    )
    starters = [
        "Which borough has the highest 30-day benchmark rate?",
        "What is the median resolution time?",
        "Which complaint category has the most requests?",
        "How many requests are still open?",
        "Show the highest-risk open requests",
    ]
    with st.form("assistant_question_form"):
        starter = st.selectbox("Try a question", starters)
        question = st.text_input(
            "Ask CivicSense",
            placeholder="Ask about resolution time, a borough, complaint volume, or open-case risk",
        )
        submitted = st.form_submit_button("Analyze local sample", type="primary")
    if "assistant_history" not in st.session_state:
        st.session_state["assistant_history"] = []
    if submitted:
        prompt = question.strip() or starter
        reply = answer_question(prompt, records, model=model)
        st.session_state["assistant_history"].append(
            {
                "question": prompt,
                "answer": reply.text,
                "evidence": reply.evidence,
                "evidence_label": reply.evidence_label,
            }
        )
        st.session_state["assistant_history"] = st.session_state["assistant_history"][-8:]
    for turn in reversed(st.session_state["assistant_history"]):
        with st.chat_message("user"):
            st.markdown(turn["question"])
        with st.chat_message("assistant"):
            st.markdown(turn["answer"])
            if turn["evidence"] is not None:
                st.caption(turn["evidence_label"])
                st.dataframe(turn["evidence"], hide_index=True, width="stretch")
    if st.session_state["assistant_history"] and st.button("Clear conversation"):
        st.session_state["assistant_history"] = []
        st.rerun()

st.divider()
st.caption(
    "CivicSense AI is a research prototype for human review, not a city agency system. "
    "Predictions and explanations are associational and must not be used as automatic service decisions."
)
