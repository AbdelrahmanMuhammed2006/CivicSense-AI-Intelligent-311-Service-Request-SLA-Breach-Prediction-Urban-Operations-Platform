"""CivicSense AI Streamlit application."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from civicsense.assistant import (
    answer_question,
    generate_triage_briefing,
    parse_natural_language_triage_query,
)
from civicsense.batch import MAX_BATCH_BYTES, prediction_export, validate_batch
from civicsense.config import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    FORBIDDEN_FEATURES,
    MODEL_DIR,
    NUMERIC_FEATURES,
    REPORT_DIR,
    TARGET_THRESHOLD_DAYS,
)
from civicsense.data import (
    build_training_data,
    clean_records,
    make_features,
)
from civicsense.drift import monitor_drift
from civicsense.explainability import (
    find_counterfactual_interventions,
    global_shap_importance,
    local_shap_reasons,
    shap_explanations,
)
from civicsense.predict import (
    check_input_ood_flags,
    compute_prediction_telemetry,
    load_model,
    predict_requests,
)
from civicsense.reporting import (
    aggregate_report_csv,
    generate_report_pdf,
    summarize_filtered_requests,
)
from civicsense.train import chronological_partitions
from civicsense.ui import (
    SECTION_VIEWS,
    TOP_LEVEL_SECTIONS,
    apply_plot_theme,
    build_urban_terrain,
    inject_theme,
    render_copilot_briefing_card,
    render_hero_command_banner,
    render_page_intro,
    render_reason_code_pill,
    render_team_credits,
    render_telemetry_kpi,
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
all_records, quality = clean_records(raw)
model = get_model(str(MODEL_DIR / "civicsense_pipeline.joblib")) if (
    MODEL_DIR / "civicsense_pipeline.joblib"
).exists() else None

render_hero_command_banner()
query_tabs = ("home", "queue", "simulator", "analytics", "guide")
if "primary_section" not in st.session_state:
    requested_tab = str(st.query_params.get("tab", "home")).casefold()
    initial_index = query_tabs.index(requested_tab) if requested_tab in query_tabs else 0
    st.session_state["primary_section"] = TOP_LEVEL_SECTIONS[initial_index]

with st.container(key="main_navigation"):
    section = st.radio(
        "Application sections",
        TOP_LEVEL_SECTIONS,
        key="primary_section",
        horizontal=True,
        label_visibility="collapsed",
    )

section_views = SECTION_VIEWS[section]
if len(section_views) == 1:
    page = next(iter(section_views.values()))
else:
    view_key = "section_view_" + query_tabs[TOP_LEVEL_SECTIONS.index(section)]
    with st.container(key="section_subnavigation"):
        selected_view = st.radio(
            "Section views",
            tuple(section_views),
            key=view_key,
            horizontal=True,
            label_visibility="collapsed",
        )
    page = section_views[selected_view]

st.sidebar.markdown("### Risk alert threshold")
if "decision_threshold" not in st.session_state:
    st.session_state["decision_threshold"] = 0.5
presets = st.sidebar.columns(3)
if presets[0].button("Balanced", help="Balanced review threshold 0.50"):
    st.session_state["decision_threshold"] = 0.5
if presets[1].button("Surge", help="Higher-recall review mode, raw-score threshold 0.30"):
    st.session_state["decision_threshold"] = 0.3
if presets[2].button("Strict", help="Higher-precision review mode, raw-score threshold 0.70"):
    st.session_state["decision_threshold"] = 0.7
decision_threshold = st.sidebar.slider(
    "Risk alert threshold (raw model score)",
    min_value=0.05,
    max_value=0.95,
    step=0.01,
    key="decision_threshold",
)
st.sidebar.markdown("### Borough filter")
borough_choices = [
    borough
    for borough in ("MANHATTAN", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND")
    if borough in set(all_records["borough"].dropna().astype(str))
]
borough_filter = st.sidebar.selectbox(
    "Global borough filter",
    ["All five boroughs", *borough_choices],
)
records = (
    all_records
    if borough_filter == "All five boroughs"
    else all_records.loc[all_records["borough"].astype(str) == borough_filter].copy()
)
page_decks = {
    TOP_LEVEL_SECTIONS[0]: "A plain-language view of the project, measured sample, and how an intake-time score becomes a human-review cue.",
    TOP_LEVEL_SECTIONS[1]: "Rank sampled open requests, apply practical filters, and export a review plan. Nothing is dispatched automatically.",
    TOP_LEVEL_SECTIONS[2]: "Try a ready-made intake scenario, inspect model drivers, and compare alternate input records.",
    TOP_LEVEL_SECTIONS[3]: "Explore model drivers, temporal and borough patterns, threshold trade-offs, and distribution monitoring.",
    TOP_LEVEL_SECTIONS[4]: "Find the dataset and notebook instructions, system map, data contract, and viva defense materials.",
}
render_page_intro(section, page_decks[section])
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


def _matching_option(options: list[str], *tokens: str) -> int:
    lowered = tuple(token.casefold() for token in tokens)
    return next(
        (index for index, option in enumerate(options) if all(token in option.casefold() for token in lowered)),
        0,
    )


def _holdout_scored_frame() -> pd.DataFrame:
    if model is None:
        raise RuntimeError("The saved model is required for held-out evaluation.")
    features, target, labeled, _ = build_training_data(raw)
    partitions, _ = chronological_partitions(features, target, labeled)
    x_train, _, _ = partitions["train"]
    x_validation, _, _ = partitions["validation"]
    x_test, y_test, _ = partitions["test"]
    ordered = labeled.sort_values("created_date", kind="stable").reset_index(drop=True)
    test_start = len(x_train) + len(x_validation)
    frame = ordered.iloc[test_start:].reset_index(drop=True).copy()
    frame["actual_breach"] = y_test.reset_index(drop=True).astype(int)
    frame["raw_model_score"] = model.predict_proba(x_test)[:, 1]
    return frame


def _validation_threshold() -> float:
    metadata_path = MODEL_DIR / "metadata" / "model_metadata.json"
    if metadata_path.exists():
        return float(json.loads(metadata_path.read_text(encoding="utf-8"))["decision_threshold"])
    return 0.5


def _render_drift_panel() -> None:
    reference_path = MODEL_DIR / "metadata" / "drift_reference.json"
    st.subheader("Data and prediction drift")
    if model is None or not reference_path.exists():
        st.info("The model or training-only drift reference is unavailable.")
        return
    st.caption(
        "This offline comparison uses the local open-case sample and a training-only reference; "
        "it is not live city telemetry."
    )
    candidate_records = records.loc[
        records["closed_date"].isna() & records["created_date"].notna()
    ].copy()
    if candidate_records.empty:
        st.info("No open records are available in the selected borough filter.")
        return
    incoming_features = make_features(candidate_records)
    incoming_features["raw_model_score"] = model.predict_proba(incoming_features)[:, 1]
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    drift = monitor_drift(incoming_features, reference)
    columns = st.columns(3)
    columns[0].metric("PSI severity", drift["overall_severity"])
    columns[1].metric("Training reference rows", f"{drift['reference_rows']:,}")
    columns[2].metric("Incoming rows", f"{drift['incoming_rows']:,}")
    numeric = pd.DataFrame(
        [{"feature": feature, **result} for feature, result in drift["numeric"].items()]
    )
    st.dataframe(numeric, hide_index=True, width="stretch")
    if not numeric.empty:
        st.plotly_chart(
            apply_plot_theme(
                px.bar(
                    numeric,
                    x="feature",
                    y="psi",
                    color="severity",
                    title="Numeric PSI by feature and raw model score",
                )
            ),
            width="stretch",
        )
    categorical = pd.DataFrame(
        [
            {"feature": feature, **result}
            for feature, result in drift["categorical"].items()
        ]
    )
    st.dataframe(categorical, hide_index=True, width="stretch")
    st.warning(drift["interpretation"])


def _go_to_section(section_name: str) -> None:
    st.session_state["primary_section"] = section_name


if page == "Executive dashboard":
    resolved = _outcome_rows(records)
    open_cases = records.loc[records["closed_date"].isna()]
    valid_duration = records.loc[
        records["duration_days"].notna() & (records["duration_days"] >= 0),
        "duration_days",
    ]
    kpis = st.columns(4)
    kpis[0].metric("Requests in sample", f"{len(records):,}")
    breach_rate = float(resolved["sla_breach"].mean()) if not resolved.empty else float("nan")
    kpis[1].metric(
        "Observed 30-day benchmark rate",
        f"{breach_rate:.1%}" if pd.notna(breach_rate) else "Unavailable",
    )
    if METRICS_PATH.exists():
        holdout_metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))["test_metrics"]
        tn, fp = holdout_metrics["confusion_matrix"][0]
        fn, tp = holdout_metrics["confusion_matrix"][1]
        f1_zero = 2 * tn / (2 * tn + fp + fn) if 2 * tn + fp + fn else 0
        f1_one = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0
        macro_f1 = (f1_zero + f1_one) / 2
        holdout_label = f"{macro_f1:.3f} / {holdout_metrics['average_precision']:.3f}"
    else:
        holdout_label = "Unavailable"
    kpis[2].metric("Holdout Macro F1 / PR-AUC", holdout_label)
    borough_pressure = (
        resolved.groupby("borough", dropna=False)
        .agg(resolved_cases=("sla_breach", "size"), benchmark_rate=("sla_breach", "mean"))
        .query("resolved_cases >= 100")
        .sort_values(["benchmark_rate", "resolved_cases"], ascending=False)
    )
    kpis[3].metric(
        "Highest-delay borough",
        str(borough_pressure.index[0]) if not borough_pressure.empty else "Unavailable",
        help="Descriptive 30-day research-benchmark rate among borough groups with at least 100 resolved records.",
    )
    if not borough_pressure.empty:
        kpis[3].caption(
            f"{borough_pressure.iloc[0]['benchmark_rate']:.1%} · "
            f"{int(borough_pressure.iloc[0]['resolved_cases']):,} resolved"
        )

    st.subheader("Choose your next step")
    quick_actions = st.columns(3)
    quick_cards = (
        (
            quick_actions[0],
            "Priority Triage Queue",
            "Rank open requests and prepare a human-review plan.",
            TOP_LEVEL_SECTIONS[1],
        ),
        (
            quick_actions[1],
            "Ticket Risk Simulator",
            "Try a ready-made scenario and inspect its model score.",
            TOP_LEVEL_SECTIONS[2],
        ),
        (
            quick_actions[2],
            "Visual Analytics",
            "Explore SHAP drivers, borough patterns, and trade-offs.",
            TOP_LEVEL_SECTIONS[3],
        ),
    )
    for column, title, description, destination in quick_cards:
        with column:
            st.markdown(
                f'<section class="cs-quick-card"><h3>{title}</h3><p>{description}</p></section>',
                unsafe_allow_html=True,
            )
            st.button(
                f"Open {title}",
                key=f"quick_{destination}",
                use_container_width=True,
                on_click=_go_to_section,
                args=(destination,),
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
    st.subheader("Creation-time leakage firewall and model flow")
    architecture = go.Figure(
        go.Sankey(
            arrangement="snap",
            node={
                "label": [
                    "NYC 311 intake records",
                    "Creation-time feature firewall",
                    "Post-creation/outcome fields blocked",
                    "Train-fitted ColumnTransformer",
                    "Saved classifier",
                    "SHAP reason codes + human review queue",
                ],
                "color": ["#4DA3FF", "#00F5D4", "#FF2A5F", "#A78BFA", "#FF9E00", "#00E676"],
                "pad": 18,
                "thickness": 18,
            },
            link={
                "source": [0, 1, 1, 3, 4],
                "target": [1, 3, 2, 4, 5],
                "value": [10, 8, 2, 8, 8],
                "color": [
                    "rgba(77,163,255,.35)",
                    "rgba(0,245,212,.35)",
                    "rgba(255,42,95,.35)",
                    "rgba(167,139,250,.35)",
                    "rgba(0,230,118,.35)",
                ],
            },
        )
    )
    st.plotly_chart(apply_plot_theme(architecture), width="stretch")
    st.caption(
        "Conceptual architecture: link widths are illustrative, not request counts. "
        "The training pipeline uses only creation-time fields; identifiers, coordinates, "
        "closure/status fields, and resolution text are excluded."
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

elif page == "Risk prioritization queue":
    if _require_model():
        st.info(
            "Start with a real open-request sample or a clearly labeled weekend-load simulation. "
            "Scores order cases for human review; no breach prevention or dispatch effect is inferred."
        )
        preset_buttons = st.columns(3)
        load_standard = preset_buttons[0].button(
            "📋 Load Standard NYC 311 Sample",
            type="primary",
            use_container_width=True,
        )
        simulate_surge = preset_buttons[1].button(
            "⛈️ Simulate Weekend Surge Load",
            use_container_width=True,
        )
        critical_only = preset_buttons[2].button(
            "🔥 Filter Critical Risk Only (≥75%)",
            use_container_width=True,
        )
        query = st.text_input(
            "Natural-language supervisor command",
            placeholder="Critical Bronx heating tickets after 9 PM",
            key="queue_natural_language",
        )
        parsed_query = parse_natural_language_triage_query(
            query,
            ["MANHATTAN", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND"],
            records["complaint_type"].dropna().astype(str).unique().tolist(),
        )
        if query.strip():
            st.caption(
                "Parsed filters: "
                + ", ".join(
                    f"{key}={value}"
                    for key, value in parsed_query.items()
                    if value not in (None, False, [], "filter", "uncalibrated_model_score")
                )
                + " · threshold fields refer to uncalibrated model scores."
            )
        if load_standard or critical_only or simulate_surge:
            if simulate_surge:
                source_rows = records.sample(
                    n=min(100, len(records)), random_state=42
                ).copy()
                source_dates = pd.to_datetime(source_rows["created_date"], errors="coerce")
                source_dates = source_dates.fillna(pd.Timestamp("2024-01-01"))
                days_until_saturday = (5 - source_dates.dt.dayofweek) % 7
                source_rows["created_date"] = (
                    source_dates.dt.normalize()
                    + pd.to_timedelta(days_until_saturday, unit="D")
                    + pd.Timedelta(hours=21)
                )
                if "unique_key" in source_rows:
                    source_rows["unique_key"] = [
                        f"SIM-{index + 1:03d}" for index in range(len(source_rows))
                    ]
                queue_mode = "simulated weekend surge"
            else:
                source_rows = records.loc[
                    records["closed_date"].isna() & records["created_date"].notna()
                ].copy()
                queue_mode = "critical-only sample" if critical_only else "standard open sample"
            if source_rows.empty:
                st.session_state.pop("risk_queue", None)
                st.session_state.pop("risk_queue_mode", None)
                st.info("No open requests are available in this local sample.")
            else:
                queue = predict_requests(model, source_rows)
                telemetry = [
                    compute_prediction_telemetry(
                        score, threshold=decision_threshold, calibrated=False
                    )
                    for score in queue["risk_score"]
                ]
                queue["risk_tier"] = [item["risk_tier"] for item in telemetry]
                queue["confidence_band"] = [item["confidence_band"] for item in telemetry]
                queue["review_decision"] = [item["decision_label"] for item in telemetry]
                ood_path = MODEL_DIR / "metadata" / "ood_reference_stats.json"
                if ood_path.exists():
                    ood_reference = json.loads(ood_path.read_text(encoding="utf-8"))
                    queue["ood_flags"] = [
                        "; ".join(check_input_ood_flags(row.to_dict(), ood_reference))
                        for _, row in queue.iterrows()
                    ]
                else:
                    queue["ood_flags"] = "Training support profile unavailable."
                st.session_state["risk_queue"] = queue.sort_values(
                    "risk_score", ascending=False
                )
                st.session_state["risk_queue_mode"] = queue_mode
        queue = st.session_state.get("risk_queue")
        if queue is not None:
            queue_mode = st.session_state.get("risk_queue_mode", "standard open sample")
            st.caption(
                f"Queue source: {queue_mode}. Scores are uncalibrated model rankings."
            )
            boroughs = ["All"] + sorted(queue["borough"].astype(str).unique().tolist())
            selected = st.selectbox("Filter borough", boroughs)
            visible = queue if selected == "All" else queue.loc[queue["borough"] == selected]
            if queue_mode == "critical-only sample":
                visible = visible.loc[visible["risk_score"] >= 0.75]
            if parsed_query["borough"]:
                visible = visible.loc[visible["borough"].astype(str) == parsed_query["borough"]]
            if parsed_query["complaint_type"]:
                visible = visible.loc[
                    visible["complaint_type"].astype(str).str.casefold()
                    == parsed_query["complaint_type"].casefold()
                ]
            if parsed_query["min_risk"] is not None:
                visible = visible.loc[visible["risk_score"] >= parsed_query["min_risk"]]
            if parsed_query["hour_range"]:
                hours = pd.to_datetime(visible["created_date"]).dt.hour
                matches_hour = pd.Series(False, index=visible.index)
                for start_hour, end_hour in parsed_query["hour_range"]:
                    matches_hour |= hours.between(start_hour, end_hour)
                visible = visible.loc[matches_hour]
            if parsed_query["weekend_only"]:
                weekdays = pd.to_datetime(visible["created_date"]).dt.dayofweek
                visible = visible.loc[weekdays >= 5]
            st.caption(
                f"{len(visible):,} tickets in the queue; raw model scores are uncalibrated rankings, "
                "not probabilities or confirmed breaches."
            )
            capacity = st.slider(
                "How many tickets can your team handle today?",
                min_value=0,
                max_value=max(1, len(visible)),
                value=min(20, len(visible)),
            )
            st.metric(
                "Requests within crew review capacity",
                f"{min(capacity, len(visible)):,}",
                help="This is a review-capacity scenario only. It is not a count of prevented breaches.",
            )
            selected_columns = [
                column
                for column in (
                    "unique_key",
                    "complaint_type",
                    "borough",
                    "created_date",
                    "risk_score",
                    "risk_tier",
                    "confidence_band",
                    "review_decision",
                    "ood_flags",
                )
                if column in visible
            ]
            st.dataframe(
                visible[selected_columns],
                width="stretch",
                hide_index=True,
            )
            if not visible.empty and st.button(
                "Show top 3 SHAP reason codes for the 10 highest-scored tickets"
            ):
                top_cases = visible.head(10)
                explanation = shap_explanations(
                    model,
                    top_cases,
                    _outcome_rows(records),
                    max_rows=len(top_cases),
                )
                reason_names = {
                    "created_hour": "time of day",
                    "created_weekday": "day of week",
                    "created_month": "month",
                    "created_is_weekend": "weekend intake",
                    "agency": "intake agency",
                    "complaint_type": "complaint type",
                    "borough": "borough",
                    "location_type": "location type",
                    "open_data_channel_type": "submission channel",
                }
                reason_rows = []
                for row_index, (_, ticket) in enumerate(top_cases.iterrows()):
                    reasons = local_shap_reasons(
                        explanation, row=row_index, top_n=3
                    )
                    reason_rows.append(
                        {
                            "Ticket": str(ticket.get("unique_key", row_index + 1)),
                            "Top 3 local reason codes": " · ".join(
                                f"{reason_names.get(str(reason.feature), str(reason.feature))} "
                                f"{'raises' if reason.shap_value > 0 else 'lowers'} score"
                                for reason in reasons.itertuples()
                            ),
                        }
                    )
                st.dataframe(
                    pd.DataFrame(reason_rows), hide_index=True, width="stretch"
                )
                st.caption(
                    "These are model associations for the selected input record, not causes or action effects."
                )
            if not visible.empty and "unique_key" in visible:
                selected_id = st.selectbox(
                    "Inspect a queued request",
                    visible["unique_key"].astype(str).tolist(),
                )
                inspected = visible.loc[visible["unique_key"].astype(str) == selected_id].iloc[0]
                st.write(
                    {
                        "Complaint": inspected.get("complaint_type"),
                        "Agency": inspected.get("agency"),
                        "Borough": inspected.get("borough"),
                        "Created": str(inspected.get("created_date")),
                        "Model score": float(inspected["risk_score"]),
                        "Training support flags": inspected.get("ood_flags", ""),
                    }
                )
            export_columns = [column for column in selected_columns if column != "ood_flags"]
            export_data = visible[export_columns].to_csv(index=False).encode("utf-8")
            dispatch_plan = (
                "# Human review plan\n\n"
                f"- Filtered open requests: {len(visible)}\n"
                f"- Review capacity: {min(capacity, len(visible))}\n"
                "- Order: descending uncalibrated model score.\n"
                "- Required action: supervisor verifies source details and agency-approved service targets.\n"
                "- This plan is not a dispatch instruction or a breach-prevention estimate.\n"
            ).encode()
            downloads = st.columns(2)
            downloads[0].download_button(
                "Export visible queue as CSV",
                export_data,
                file_name="civicsense_open_request_review_queue.csv",
                mime="text/csv",
            )
            downloads[1].download_button(
                "Download human-review plan",
                dispatch_plan,
                file_name="civicsense_human_review_plan.md",
                mime="text/markdown",
            )
        else:
            st.info("Choose one of the sample buttons to populate the priority queue.")
        with st.expander("Upload a custom CSV batch"):
            uploaded = st.file_uploader("Request CSV", type=["csv"], key="queue_batch_upload")
            if uploaded is not None and st.button(
                "Validate and score uploaded tickets", key="queue_batch_score"
            ):
                payload = uploaded.getvalue()
                if len(payload) > MAX_BATCH_BYTES:
                    st.error(f"CSV exceeds the {MAX_BATCH_BYTES // (1024 * 1024)} MiB upload limit.")
                else:
                    try:
                        batch = validate_batch(pd.read_csv(io.BytesIO(payload), low_memory=False))
                    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, ValueError) as exc:
                        st.error(f"Could not validate the uploaded CSV: {exc}")
                    else:
                        exported = prediction_export(predict_requests(model, batch))
                        st.dataframe(exported.head(1000), width="stretch", hide_index=True)
                        st.download_button(
                            "Download scored CSV",
                            exported.to_csv(index=False).encode("utf-8"),
                            file_name="civicsense_batch_predictions.csv",
                            mime="text/csv",
                            key="queue_batch_download",
                        )

elif page == "Case investigation":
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
            telemetry = compute_prediction_telemetry(
                score, threshold=decision_threshold, calibrated=False
            )
            render_telemetry_kpi(
                "Uncalibrated model score",
                f"{score:.3f}",
                telemetry["risk_tier"],
                telemetry["confidence_band"],
            )
            st.caption(str(prediction.iloc[0]["score_interpretation"]))
            record = case.iloc[0].to_dict()
            counterfactuals = find_counterfactual_interventions(model, record)
            st.info(counterfactuals[0]["operational_rationale"])
            if st.button("Explain this case and prepare a review brief"):
                explanation = shap_explanations(model, case, records, max_rows=1)
                reasons = local_shap_reasons(explanation, top_n=3)
                for index, reason in reasons.iterrows():
                    render_reason_code_pill(
                        f"RC-{index + 1:02d}",
                        str(reason["feature"]),
                        "raises score" if reason["shap_value"] > 0 else "lowers score",
                        f"{reason['shap_value']:+.4f}",
                    )
                briefing = generate_triage_briefing(
                    record,
                    telemetry,
                    reasons.to_dict(orient="records"),
                    counterfactuals,
                )
                render_copilot_briefing_card(briefing)
                st.caption(
                    "Positive SHAP values push the model score toward the 30-day benchmark. "
                    "Contributions describe model behavior, not causality."
                )

elif page == "Prediction studio":
    if _require_model():
        scenario_names = (
            "🔥 Bronx Late-Night Heating Crisis",
            "✅ Manhattan Midday Routine Inquiry",
            "🔊 Queens Saturday Night Noise Surge",
            "⚖️ Staten Island Borderline Infrastructure Case",
        )
        scenario_buttons = st.columns(4)
        if "studio_scenario" not in st.session_state:
            st.session_state["studio_scenario"] = scenario_names[0]
        for column, scenario_name in zip(scenario_buttons, scenario_names):
            if column.button(
                scenario_name,
                key=f"scenario_{scenario_names.index(scenario_name)}",
                use_container_width=True,
            ):
                st.session_state["studio_scenario"] = scenario_name
        scenario = st.session_state["studio_scenario"]
        st.caption(f"Selected demo: {scenario}")
        with st.form("prediction_form"):
            left, right = st.columns(2)
            category_options = sorted(records["complaint_type"].dropna().astype(str).unique().tolist())
            agency_options = sorted(records["agency"].dropna().astype(str).unique().tolist())
            borough_options = sorted(records["borough"].dropna().astype(str).unique().tolist())
            location_options = sorted(records["location_type"].dropna().astype(str).unique().tolist())
            channel_options = sorted(
                records["open_data_channel_type"].dropna().astype(str).unique().tolist()
            )
            preset = {
                scenario_names[0]: {
                    "borough": "BRONX",
                    "complaint": ("heat",),
                    "hour": 22,
                    "date": pd.Timestamp("2024-01-08").date(),
                },
                scenario_names[1]: {
                    "borough": "MANHATTAN",
                    "complaint": ("noise",),
                    "hour": 12,
                    "date": pd.Timestamp("2024-01-09").date(),
                },
                scenario_names[2]: {
                    "borough": "QUEENS",
                    "complaint": ("noise",),
                    "hour": 21,
                    "date": pd.Timestamp("2024-01-13").date(),
                },
                scenario_names[3]: {
                    "borough": "STATEN ISLAND",
                    "complaint": ("street", "light"),
                    "hour": 17,
                    "date": pd.Timestamp("2024-01-10").date(),
                },
            }[scenario]
            complaint_type = left.selectbox(
                "Problem / complaint type",
                category_options,
                index=_matching_option(category_options, *preset["complaint"]),
            )
            agency = right.selectbox("Responding agency", agency_options)
            borough = left.selectbox(
                "Borough",
                borough_options,
                index=_matching_option(borough_options, preset["borough"]),
            )
            location_type = right.selectbox("Location type", location_options)
            channel = left.selectbox("Submission channel", channel_options)
            created_day = right.date_input("Request creation date", value=preset["date"])
            created_hour = left.slider(
                "Creation hour", min_value=0, max_value=23, value=preset["hour"]
            )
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
            telemetry = compute_prediction_telemetry(
                st.session_state["studio_score"],
                threshold=decision_threshold,
                calibrated=False,
            )
            render_telemetry_kpi(
                "Uncalibrated model score",
                f"{st.session_state['studio_score']:.3f}",
                telemetry["risk_tier"],
                telemetry["confidence_band"],
            )
            st.caption(
                "This is not a calibrated probability. Actual benchmark outcomes are only known "
                "after a request closes."
            )
            gauge = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=st.session_state["studio_score"] * 100,
                    number={"suffix": " score points", "valueformat": ".1f"},
                    title={"text": "Raw model score (not a calibrated probability)"},
                    gauge={
                        "axis": {"range": [0, 100], "ticksuffix": ""},
                        "bar": {"color": "#38BDF8"},
                        "steps": [
                            {"range": [0, 25], "color": "rgba(16,185,129,.25)"},
                            {"range": [25, 50], "color": "rgba(245,158,11,.20)"},
                            {"range": [50, 75], "color": "rgba(245,158,11,.32)"},
                            {"range": [75, 100], "color": "rgba(239,68,68,.28)"},
                        ],
                        "threshold": {
                            "line": {"color": "#F8FAFC", "width": 4},
                            "thickness": 0.8,
                            "value": decision_threshold * 100,
                        },
                    },
                )
            )
            st.plotly_chart(
                apply_plot_theme(gauge),
                width="stretch",
                key="ticket_risk_gauge",
            )
            base_request = st.session_state["studio_request"]
            baseline_hour = int(pd.to_datetime(base_request.iloc[0]["created_date"]).hour)
            if st.checkbox(
                "Compare a different hypothetical intake record",
                key="studio_what_if_enabled",
            ):
                compare_columns = st.columns(2)
                alternate_hour = compare_columns[0].slider(
                    "Alternate hour",
                    min_value=0,
                    max_value=23,
                    value=(baseline_hour + 2) % 24,
                )
                borough_options = sorted(records["borough"].dropna().astype(str).unique())
                current_borough = str(base_request.iloc[0]["borough"])
                alternate_borough = compare_columns[1].selectbox(
                    "Alternate borough",
                    borough_options,
                    index=borough_options.index(current_borough)
                    if current_borough in borough_options
                    else 0,
                )
                sensitivity = base_request.copy()
                sensitivity["created_date"] = (
                    pd.to_datetime(sensitivity["created_date"]).dt.normalize()
                    + pd.to_timedelta(alternate_hour, unit="h")
                )
                sensitivity["borough"] = alternate_borough
                alternate_score = float(
                    predict_requests(model, sensitivity).iloc[0]["risk_score"]
                )
                st.metric(
                    "Alternate-record score delta",
                    f"{alternate_score - st.session_state['studio_score']:+.3f}",
                    help="This compares different intake facts; it is not an operational intervention effect.",
                )
                st.warning(
                    "This comparison changes a hypothetical intake record. It does not show that "
                    "changing an actual ticket or dispatch action would change its outcome."
                )
            counterfactuals = find_counterfactual_interventions(
                model, base_request.iloc[0].to_dict()
            )
            st.info(counterfactuals[0]["operational_rationale"])
            if st.button("Show local SHAP reasons and briefing"):
                explanation = shap_explanations(model, base_request, records, max_rows=1)
                reasons = local_shap_reasons(explanation, top_n=3)
                reason_chart = px.bar(
                    reasons.assign(
                        direction=reasons["shap_value"].map(
                            lambda value: "Raises score" if value > 0 else "Lowers score"
                        )
                    ),
                    x="shap_value",
                    y="feature",
                    color="direction",
                    orientation="h",
                    color_discrete_map={
                        "Raises score": "#EF4444",
                        "Lowers score": "#10B981",
                    },
                    title="Local SHAP drivers (model association)",
                    labels={
                        "shap_value": "Contribution to raw model score",
                        "feature": "Creation-time feature",
                    },
                )
                st.plotly_chart(
                    apply_plot_theme(reason_chart),
                    width="stretch",
                    key="ticket_shap_driver_chart",
                )
                for index, reason in reasons.iterrows():
                    render_reason_code_pill(
                        f"RC-{index + 1:02d}",
                        str(reason["feature"]),
                        "raises score" if reason["shap_value"] > 0 else "lowers score",
                        f"{reason['shap_value']:+.4f}",
                    )
                st.subheader("AI supervisor action card")
                briefing = generate_triage_briefing(
                    base_request.iloc[0].to_dict(),
                    telemetry,
                    reasons.to_dict(orient="records"),
                    counterfactuals,
                )
                render_copilot_briefing_card(briefing)

elif page == "Model evaluation":
    if not METRICS_PATH.exists():
        st.info("No measured evaluation report yet. Run `python -m civicsense.train`.")
    else:
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        st.subheader("Threshold tuner and review-cost scenario")
        holdout = _holdout_scored_frame()
        actual = holdout["actual_breach"].astype(int)
        scores = holdout["raw_model_score"]
        predicted = scores >= decision_threshold
        true_positive = int(((actual == 1) & predicted).sum())
        false_positive = int(((actual == 0) & predicted).sum())
        true_negative = int(((actual == 0) & ~predicted).sum())
        false_negative = int(((actual == 1) & ~predicted).sum())
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
        false_alarm_rate = (
            false_positive / (false_positive + true_negative)
            if false_positive + true_negative
            else 0
        )
        selected_threshold = _validation_threshold()
        st.caption(
            f"Current review threshold: {decision_threshold:.2f} raw score. "
            f"Reference F1 threshold selected on validation: {selected_threshold:.4f}. "
            "The held-out test is shown for sensitivity analysis only; do not select a threshold from it."
        )
        threshold_metrics = st.columns(4)
        threshold_metrics[0].metric("Recall at selected threshold", f"{recall:.1%}")
        threshold_metrics[1].metric("False-alarm rate", f"{false_alarm_rate:.1%}")
        threshold_metrics[2].metric("Review queue load", f"{predicted.mean():.1%}")
        threshold_metrics[3].metric("Review records", f"{int(predicted.sum()):,}")
        matrix = go.Figure(
            go.Heatmap(
                z=[[true_negative, false_positive], [false_negative, true_positive]],
                x=["Predicted standard", "Predicted review"],
                y=["Actual within benchmark", "Actual over benchmark"],
                text=[
                    [f"TN {true_negative:,}", f"FP {false_positive:,}"],
                    [f"FN {false_negative:,}", f"TP {true_positive:,}"],
                ],
                texttemplate="%{text}",
                colorscale=[[0, "#0B1324"], [1, "#00F5D4"]],
                showscale=False,
            )
        )
        st.plotly_chart(apply_plot_theme(matrix), width="stretch")
        breach_penalty = st.slider(
            "Illustrative penalty per missed research-benchmark case ($)",
            0,
            5000,
            1000,
            step=100,
        )
        review_cost = st.slider(
            "Illustrative cost per proactive review ($)",
            0,
            1000,
            50,
            step=10,
        )
        scenario_rows = []
        for cutoff_percent in range(5, 96):
            cutoff = cutoff_percent / 100
            alert = scores >= cutoff
            caught = int(((actual == 1) & alert).sum())
            estimated_cost = (
                int(alert.sum()) * review_cost
                + int(((actual == 1) & ~alert).sum()) * breach_penalty
            )
            scenario_rows.append(
                {
                    "threshold": cutoff,
                    "illustrative_net_value": -estimated_cost,
                    "review_load": float(alert.mean()),
                    "caught_cases": caught,
                }
            )
        scenario_frame = pd.DataFrame(scenario_rows)
        scenario_chart = px.line(
            scenario_frame,
            x="threshold",
            y="illustrative_net_value",
            title="Illustrative threshold-cost scenario (not measured savings)",
            hover_data=["review_load", "caught_cases"],
        )
        scenario_chart.add_vline(
            x=decision_threshold, line_dash="dash", line_color="#FF9E00"
        )
        st.plotly_chart(apply_plot_theme(scenario_chart), width="stretch")
        st.caption(
            "Scenario assumes each correctly flagged benchmark case could be avoided after human review. "
            "No intervention outcome data exists, so these values are hypothetical—not realized savings, "
            "causal impacts, or dispatch recommendations."
        )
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
        _render_drift_panel()

elif page == "Equity audit":
    if model is not None:
        st.subheader("Held-out borough and agency slice audit")
        st.caption(
            "All group metrics use the unchanged chronological test partition and active raw-score "
            "threshold. Small-support slices are shown with their counts and must not be over-interpreted."
        )
        holdout = _holdout_scored_frame()

        def _slice_metrics(frame: pd.DataFrame, column: str) -> pd.DataFrame:
            rows = []
            for group_name, group in frame.groupby(column, dropna=False):
                actual_group = group["actual_breach"].astype(int)
                predicted_group = group["raw_model_score"] >= decision_threshold
                tp = int(((actual_group == 1) & predicted_group).sum())
                fp = int(((actual_group == 0) & predicted_group).sum())
                tn = int(((actual_group == 0) & ~predicted_group).sum())
                fn = int(((actual_group == 1) & ~predicted_group).sum())
                recall_group = tp / (tp + fn) if tp + fn else None
                precision_group = tp / (tp + fp) if tp + fp else None
                recall_zero = tn / (tn + fp) if tn + fp else 0
                precision_zero = tn / (tn + fn) if tn + fn else 0
                f1_zero = (
                    2 * precision_zero * recall_zero / (precision_zero + recall_zero)
                    if precision_zero + recall_zero
                    else 0
                )
                f1_one = (
                    2 * precision_group * recall_group / (precision_group + recall_group)
                    if precision_group is not None
                    and recall_group is not None
                    and precision_group + recall_group
                    else 0
                )
                rows.append(
                    {
                        column: str(group_name),
                        "support": len(group),
                        "actual_breach_rate": float(actual_group.mean()),
                        "predicted_review_rate": float(predicted_group.mean()),
                        "recall": recall_group,
                        "precision": precision_group,
                        "macro_f1": (f1_zero + f1_one) / 2,
                        "false_alarm_rate": fp / (fp + tn) if fp + tn else None,
                    }
                )
            return pd.DataFrame(rows).sort_values("support", ascending=False)

        borough_metrics = _slice_metrics(holdout, "borough")
        st.dataframe(
            borough_metrics.sort_values("borough"),
            hide_index=True,
            width="stretch",
        )
        supported_boroughs = borough_metrics.loc[borough_metrics["support"] >= 50].copy()
        if supported_boroughs["recall"].notna().sum() >= 2:
            recall_gap = (
                supported_boroughs["recall"].max()
                - supported_boroughs["recall"].min()
            )
            st.metric(
                "Observed borough recall range",
                f"{recall_gap:.1%}",
                help="Descriptive difference on this sample; not a legal or causal fairness determination.",
            )
        if not supported_boroughs.empty:
            metric_chart = px.bar(
                supported_boroughs,
                x="borough",
                y=["recall", "precision", "macro_f1", "false_alarm_rate"],
                barmode="group",
                title="Borough performance at the active review threshold",
            )
            st.plotly_chart(apply_plot_theme(metric_chart), width="stretch")
            rate_chart = px.bar(
                supported_boroughs,
                x="borough",
                y=["actual_breach_rate", "predicted_review_rate"],
                barmode="group",
                title="Observed benchmark rate vs. predicted review rate",
            )
            st.plotly_chart(apply_plot_theme(rate_chart), width="stretch")
        st.subheader("Agency slices with largest held-out support")
        agency_metrics = _slice_metrics(holdout, "agency").head(10)
        st.dataframe(agency_metrics, hide_index=True, width="stretch")
        st.warning(
            "These descriptive slices do not establish equal treatment, disparate impact, "
            "causal differences, or operational readiness. Review support, local policy, and "
            "human outcomes before considering any workflow change."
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

elif page == "Complete Guide":
    st.subheader("Project files and reproducible workflow")
    st.write(
        "Everything below refers to the project root. The bundled CSV is a bounded sample from "
        "the official NYC Open Data source; it is not a complete citywide extract."
    )
    guide_tabs = st.tabs(["Dataset & Notebook", "Screen-to-Code Map", "Team Master Guide"])
    with guide_tabs[0]:
        left, right = st.columns(2)
        left.markdown("**Dataset**")
        left.code("data/raw/nyc_311_sample.csv", language="text")
        left.markdown("**Notebook**")
        left.code("notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb", language="text")
        right.markdown("**Run locally (Windows PowerShell)**")
        right.code(
            "python -m pip install -r requirements.txt\n"
            "python -m civicsense.train\n"
            "streamlit run app.py",
            language="powershell",
        )
        right.markdown("**Run locally (macOS/Linux)**")
        right.code(
            "python -m pip install -r requirements.txt\n"
            "python -m civicsense.train\n"
            "streamlit run app.py",
            language="bash",
        )
        st.caption(
            "The original saved model is included. Training is only required if that artifact "
            "is missing or you intentionally run a separate experiment."
        )
    with guide_tabs[1]:
        screen_map = pd.DataFrame(
            [
                ("Home & Project Overview", "app.py; civicsense.data; civicsense.ui"),
                ("Priority Triage Queue", "app.py; civicsense.batch; civicsense.predict; civicsense.assistant"),
                ("Ticket Risk Simulator", "app.py; civicsense.predict; civicsense.explainability; civicsense.assistant"),
                ("Visual Analytics", "app.py; civicsense.explainability; civicsense.drift; civicsense.train"),
                ("Complete Guide", "app.py; docs/Team_Complete_Master_Guide.md; notebooks/"),
                ("Risk alert threshold", "app.py; models/metadata/model_metadata.json"),
                ("Borough filter", "app.py; civicsense.data"),
                ("Queue export", "app.py; civicsense.batch.prediction_export"),
            ],
            columns=["Screen or control", "Python backend / source"],
        )
        st.dataframe(screen_map, hide_index=True, width="stretch")
        st.caption(
            "The repository's two master reports contain the full architectural code map and "
            "screen-by-screen operating manual."
        )
    with guide_tabs[2]:
        master_path = Path(__file__).resolve().parent / "docs" / "Team_Complete_Master_Guide.md"
        if master_path.exists():
            master_text = master_path.read_text(encoding="utf-8")
            st.markdown(master_text)
            st.download_button(
                "Download Team Complete Master Guide",
                master_text.encode("utf-8"),
                file_name="Team_Complete_Master_Guide.md",
                mime="text/markdown",
            )
        else:
            st.error("The Team Complete Master Guide is missing from docs/.")

elif page == "Data dictionary":
    st.subheader("Creation-time feature contract")
    feature_descriptions = {
        "created_hour": "Local hour derived from created_date (0–23).",
        "created_weekday": "Day of week derived from created_date (Monday=0).",
        "created_month": "Calendar month derived from created_date (1–12).",
        "created_is_weekend": "Binary weekend indicator derived from created_date.",
        "agency": "Agency recorded at request intake.",
        "complaint_type": "Complaint category recorded at request intake.",
        "borough": "Borough recorded at request intake.",
        "location_type": "Coarse location type recorded at intake.",
        "open_data_channel_type": "Submission channel recorded at intake.",
    }
    dictionary = pd.DataFrame(
        [
            {
                "field": feature,
                "type": "numeric" if feature in NUMERIC_FEATURES else "categorical",
                "availability": "creation time",
                "definition": feature_descriptions[feature],
            }
            for feature in FEATURE_COLUMNS
        ]
    )
    st.dataframe(dictionary, hide_index=True, width="stretch")
    if model is not None:
        with st.expander("Fitted categorical levels from the saved model"):
            encoder = model.named_steps["preprocessor"].named_transformers_["categorical"]
            for feature, levels in zip(CATEGORICAL_FEATURES, encoder.categories_):
                st.markdown(f"**{feature}** · {len(levels)} fitted levels")
                st.code(", ".join(map(str, levels)), language=None)
    st.caption(
        "Numeric domain ranges: created_hour 0–23; created_weekday 0–6; "
        "created_month 1–12; created_is_weekend 0/1. Categorical encoders group "
        "infrequent fitted values according to the saved pipeline."
    )
    st.subheader("Leakage firewall")
    leakage_rows = [
        {
            "field": feature,
            "handling": "Excluded from model features",
            "reason": (
                "Outcome, closure, or post-creation information is unavailable at the prediction moment."
                if feature in {
                    "closed_date",
                    "due_date",
                    "status",
                    "resolution_description",
                    "resolution_action_updated_date",
                    "duration_days",
                    "sla_breach",
                }
                else "Identifier, precise location, or post-intake descriptive field is not a permitted predictor."
            ),
        }
        for feature in sorted(FORBIDDEN_FEATURES)
    ]
    leakage = pd.DataFrame(leakage_rows)
    st.dataframe(leakage, hide_index=True, width="stretch")
    st.info(
        "Target: a valid resolved request closed strictly more than 30 calendar days after creation. "
        "Open requests are right-censored and excluded from supervised labels. This research target "
        "is not an official city resolution SLA."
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
        _, _, labeled, _ = build_training_data(raw)
        sample = labeled.sample(n=min(100, len(labeled)), random_state=42)
        if st.button("Compute real global SHAP values"):
            explanation = shap_explanations(model, sample, labeled, max_rows=100)
            st.session_state["global_shap_importance"] = global_shap_importance(explanation)
            st.session_state["global_shap_values"] = pd.DataFrame(
                explanation.values, columns=FEATURE_COLUMNS
            )
            st.session_state["global_shap_features"] = make_features(sample).reset_index(
                drop=True
            )
        if "global_shap_importance" in st.session_state:
            importance = st.session_state["global_shap_importance"]
            shap_values = st.session_state["global_shap_values"]
            feature_values = st.session_state["global_shap_features"]
            top_k = st.slider("Global importance top K", 5, len(FEATURE_COLUMNS), 9)
            shap_chart = px.bar(
                importance.head(top_k).sort_values("mean_absolute_shap"),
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
            st.subheader("Local SHAP value-impact strip")
            shap_long = shap_values.melt(
                var_name="feature", value_name="shap_value"
            )
            shap_long["direction"] = shap_long["shap_value"].map(
                lambda value: (
                    "Increases score"
                    if value > 0
                    else "Reduces score"
                    if value < 0
                    else "No change"
                )
            )
            st.plotly_chart(
                apply_plot_theme(
                    px.strip(
                        shap_long,
                        x="shap_value",
                        y="feature",
                        color="direction",
                        color_discrete_map={
                            "Increases score": "#EF4444",
                            "Reduces score": "#10B981",
                            "No change": "#94A3B8",
                        },
                        labels={
                            "shap_value": "Contribution to uncalibrated model score",
                            "direction": "Model direction",
                        },
                        title="Permutation-SHAP impact across sampled requests",
                    )
                ),
                width="stretch",
            )
            st.subheader("Two-feature dependence explorer")
            dependent_feature = st.selectbox("Primary feature", FEATURE_COLUMNS)
            interaction_options = [
                feature for feature in FEATURE_COLUMNS if feature != dependent_feature
            ]
            interaction_feature = st.selectbox(
                "Color by interaction feature", interaction_options
            )
            dependence = pd.DataFrame(
                {
                    "feature_value": feature_values[dependent_feature],
                    "shap_value": shap_values[dependent_feature],
                    "interaction_value": feature_values[interaction_feature].astype(str),
                }
            )
            dependence_chart = px.scatter(
                dependence,
                x="feature_value",
                y="shap_value",
                color="interaction_value",
                hover_data=["interaction_value"],
                title=f"{dependent_feature} value vs. local SHAP contribution",
                labels={
                    "feature_value": dependent_feature,
                    "shap_value": "Contribution to uncalibrated score",
                    "interaction_value": interaction_feature,
                },
            )
            st.plotly_chart(apply_plot_theme(dependence_chart), width="stretch")
            st.caption(
                f"Computed on {len(shap_values):,} sampled, resolved records. "
                "Values describe this fitted model; they are not causal effects."
            )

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
    st.subheader("Weekly and hourly resolution-benchmark pressure")
    resolved_for_time = _outcome_rows(records).dropna(subset=["created_date"]).copy()
    if not resolved_for_time.empty:
        resolved_for_time["weekday"] = pd.to_datetime(
            resolved_for_time["created_date"]
        ).dt.dayofweek
        resolved_for_time["hour"] = pd.to_datetime(
            resolved_for_time["created_date"]
        ).dt.hour
        time_grid = (
            resolved_for_time.groupby(["weekday", "hour"])["sla_breach"]
            .mean()
            .unstack("hour")
            .reindex(index=range(7), columns=range(24))
        )
        heatmap = go.Figure(
            go.Heatmap(
                z=time_grid.values,
                x=list(range(24)),
                y=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
                colorbar={"title": "30-day<br>rate"},
                hovertemplate="Day=%{y}<br>Hour=%{x}<br>Research-benchmark rate=%{z:.1%}<extra></extra>",
                colorscale="Viridis",
            )
        )
        st.plotly_chart(apply_plot_theme(heatmap), width="stretch")
        st.caption(
            "Descriptive resolved-sample rates; cells with sparse support may be unstable. "
            "No operational cause is inferred from creation time."
        )
    category_pressure = (
        resolved_for_time.groupby("complaint_type", dropna=False)
        .agg(
            request_count=("sla_breach", "size"),
            benchmark_rate=("sla_breach", "mean"),
        )
        .query("request_count >= 100")
        .reset_index()
    )
    if not category_pressure.empty:
        quadrant = px.scatter(
            category_pressure,
            x="request_count",
            y="benchmark_rate",
            size="request_count",
            color="benchmark_rate",
            hover_name="complaint_type",
            title="Complaint benchmark rate vs. resolved volume (support ≥ 100)",
            labels={
                "request_count": "Resolved sampled requests",
                "benchmark_rate": "Over-30-day research benchmark rate",
            },
        )
        st.plotly_chart(apply_plot_theme(quadrant), width="stretch")
    else:
        st.info("No complaint group has at least 100 resolved records in the filtered sample.")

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

elif page == "Viva defense":
    master_path = (
        Path(__file__).resolve().parent / "docs" / "Team_Complete_Master_Guide.md"
    )
    master_text = master_path.read_text(encoding="utf-8") if master_path.exists() else ""
    viva_tab, demo_tab, rubric_tab = st.tabs(
        ["40-Question Viva Search", "5-Minute Demo", "6-Point Defense Rubric"]
    )
    with viva_tab:
        question_matches = list(
            re.finditer(
                r"(?m)^### Q(\d{2})\s*[—-]\s*(.+)$",
                master_text,
            )
        )
        questions = []
        for match in question_matches:
            next_question = re.search(
                r"(?m)^### Q\d{2}\s*[—-]",
                master_text[match.end():],
            )
            next_section = re.search(r"(?m)^##\s+", master_text[match.end():])
            offsets = [
                candidate.start()
                for candidate in (next_question, next_section)
                if candidate is not None
            ]
            end = match.end() + min(offsets) if offsets else len(master_text)
            questions.append(
                {
                    "number": match.group(1),
                    "question": match.group(2).strip(),
                    "answer": master_text[match.end():end].strip(),
                }
            )
        search = st.text_input("Search questions and answers", key="viva_search")
        filtered_questions = [
            item
            for item in questions
            if not search.strip()
            or search.casefold() in f"{item['question']} {item['answer']}".casefold()
        ]
        st.caption(f"{len(filtered_questions)} of {len(questions)} questions")
        for item in filtered_questions:
            with st.expander(f"Q{item['number']} · {item['question']}"):
                st.markdown(item["answer"])
        if not questions:
            st.info("The 40 viva questions are included in the Team Complete Master Guide.")
    with demo_tab:
        demo_start = master_text.find("## 5-Minute Live Demo")
        if demo_start >= 0:
            demo_end = master_text.find("\n## ", demo_start + 4)
            st.markdown(
                master_text[demo_start:demo_end if demo_end >= 0 else None]
            )
        else:
            st.info("The timed demo script is included in the Team Complete Master Guide.")
    with rubric_tab:
        rubric = [
            ("What", "State the artifact, finding, or model output being discussed."),
            ("Why", "Explain the operational or academic reason for the design."),
            ("Output", "Name the measured result or concrete system behavior."),
            ("Interpretation", "Explain what the evidence supports—and what it does not."),
            ("Benefit", "Describe the bounded value for a human reviewer."),
            ("Limitations", "State sampling, calibration, censoring, causality, and deployment limits."),
        ]
        for name, description in rubric:
            st.markdown(f"**{name}** — {description}")

st.divider()
st.caption(
    "CivicSense AI is a research prototype for human review, not a city agency system. "
    "Predictions and explanations are associational and must not be used as automatic service decisions."
)
render_team_credits()
