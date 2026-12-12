"""Reusable presentation helpers for the CivicSense Streamlit command center."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd
import streamlit as st

NAVIGATION_GROUPS = (
    (
        "COMMAND",
        ("Executive dashboard", "Complaint explorer", "Risk prioritization queue", "Case investigation"),
    ),
    (
        "PREDICT & EVALUATE",
        ("Prediction studio", "Batch prediction center", "Model evaluation", "Explainability lab"),
    ),
    (
        "EXPLORE & REPORT",
        ("Reports center", "Urban intelligence map", "Data quality", "Grounded analytics assistant"),
    ),
)

COLORS = {
    "background": "#080D18",
    "elevated": "#0D1525",
    "surface": "#121D30",
    "surface_strong": "#17243A",
    "cyan": "#35D5E8",
    "blue": "#648BFF",
    "teal": "#31C7A5",
    "violet": "#A78BFA",
    "amber": "#F4B860",
    "coral": "#F16F7D",
    "text": "#F3F7FC",
    "muted": "#9EADC2",
    "border": "rgba(160,185,220,0.13)",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@500&display=swap');
:root {{
  --cs-bg: {COLORS["background"]};
  --cs-elevated: {COLORS["elevated"]};
  --cs-surface: {COLORS["surface"]};
  --cs-surface-strong: {COLORS["surface_strong"]};
  --cs-cyan: {COLORS["cyan"]};
  --cs-blue: {COLORS["blue"]};
  --cs-teal: {COLORS["teal"]};
  --cs-violet: {COLORS["violet"]};
  --cs-amber: {COLORS["amber"]};
  --cs-coral: {COLORS["coral"]};
  --cs-text: {COLORS["text"]};
  --cs-muted: {COLORS["muted"]};
  --cs-border: {COLORS["border"]};
}}
html, body, [class*="css"] {{
  font-family: Inter, "Segoe UI", sans-serif;
}}
.stApp {{
  background:
    radial-gradient(circle at 82% -10%, rgba(53,213,232,.10), transparent 28rem),
    radial-gradient(circle at 10% 105%, rgba(100,139,255,.07), transparent 34rem),
    var(--cs-bg);
}}
.block-container {{
  max-width: 1520px;
  padding-top: 1.25rem;
  padding-bottom: 3rem;
}}
section[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, #0B1322 0%, #101A2C 100%);
  border-right: 1px solid var(--cs-border);
}}
section[data-testid="stSidebar"] > div {{
  padding-top: 1.25rem;
}}
section[data-testid="stSidebar"] [data-testid="stButton"] > button {{
  justify-content: flex-start;
  text-align: left;
  border: 1px solid transparent;
  border-radius: 10px;
  padding: .38rem .62rem;
  margin: .08rem 0;
  color: var(--cs-muted);
  background: transparent;
  transition: transform 160ms ease, background 160ms ease, border-color 160ms ease, color 160ms ease;
}}
section[data-testid="stSidebar"] [data-testid="stButton"] > button > div,
section[data-testid="stSidebar"] [data-testid="stButton"] [data-testid="stMarkdownContainer"] {{
  width: 100%;
  justify-content: flex-start;
  text-align: left;
}}
section[data-testid="stSidebar"] [data-testid="stButton"] > button:hover {{
  transform: translateX(2px);
  background: rgba(255,255,255,.045);
  border-color: var(--cs-border);
  color: var(--cs-text);
}}
section[data-testid="stSidebar"] [data-testid="stButton"] > button[kind="primary"],
section[data-testid="stSidebar"] [data-testid="stButton"] > button[data-testid="stBaseButton-primary"] {{
  background: linear-gradient(100deg, rgba(53,213,232,.19), rgba(100,139,255,.12));
  border-color: rgba(53,213,232,.30);
  color: var(--cs-text);
  box-shadow: inset 2px 0 0 var(--cs-cyan), 0 8px 22px rgba(4,12,25,.16);
}}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
  padding: .2rem .15rem 0;
  color: var(--cs-cyan);
  font-size: .66rem;
  font-weight: 700;
  letter-spacing: .12em;
}}
h1, h2, h3 {{
  color: var(--cs-text) !important;
  letter-spacing: -.035em;
}}
h1 {{ font-size: clamp(2rem, 3vw, 3.1rem); font-weight: 800; }}
h2 {{ font-size: 1.18rem; font-weight: 700; }}
h3 {{ font-size: 1rem; font-weight: 700; }}
p, label, small, [data-testid="stCaptionContainer"] {{
  color: var(--cs-muted);
}}
div[data-testid="stMetric"] {{
  background: linear-gradient(145deg, rgba(18,29,48,.96), rgba(13,21,37,.96));
  border: 1px solid var(--cs-border);
  border-radius: 14px;
  min-height: 112px;
  padding: 1rem 1.05rem;
  box-shadow: 0 14px 34px rgba(2,8,16,.12);
}}
div[data-testid="stMetricLabel"] {{
  color: var(--cs-muted);
  font-size: .78rem;
  text-transform: uppercase;
  letter-spacing: .06em;
}}
div[data-testid="stMetricValue"] {{
  color: var(--cs-text);
  font-family: "IBM Plex Mono", monospace;
  font-weight: 600;
}}
.cs-brand {{
  display: flex;
  align-items: center;
  gap: .8rem;
  margin-bottom: 1.15rem;
  min-height: 60px;
}}
.cs-brand-mark {{
  width: 42px;
  height: 42px;
  display: grid;
  place-items: center;
  border: 1px solid rgba(53,213,232,.32);
  border-radius: 12px;
  background:
    linear-gradient(145deg, rgba(53,213,232,.16), rgba(100,139,255,.08)),
    #101A2C;
  color: var(--cs-cyan);
  font-family: "IBM Plex Mono", monospace;
  font-size: .78rem;
  box-shadow: 0 8px 22px rgba(53,213,232,.06);
}}
.cs-brand-name {{ color: var(--cs-text); font-weight: 800; letter-spacing: -.02em; }}
.cs-brand-sub {{ color: var(--cs-muted); font-size: .72rem; margin-top: .16rem; }}
.cs-page-intro {{
  position: relative;
  overflow: hidden;
  padding: 1.2rem 1.25rem 1.05rem;
  margin: 0 0 1rem;
  border: 1px solid var(--cs-border);
  border-radius: 16px;
  background:
    linear-gradient(105deg, rgba(53,213,232,.075), rgba(167,139,250,.035) 56%, transparent),
    var(--cs-elevated);
  animation: cs-enter 300ms cubic-bezier(.2,.8,.2,1) both;
}}
.cs-page-intro::after {{
  content: "";
  position: absolute;
  right: -70px;
  top: -90px;
  width: 200px;
  height: 200px;
  border: 1px solid rgba(53,213,232,.11);
  border-radius: 50%;
  box-shadow: 0 0 60px rgba(53,213,232,.035) inset;
}}
.cs-eyebrow {{
  color: var(--cs-cyan);
  font-family: "IBM Plex Mono", monospace;
  font-size: .68rem;
  letter-spacing: .12em;
  text-transform: uppercase;
  margin-bottom: .35rem;
}}
.cs-page-title {{ color: var(--cs-text); font-size: 1.55rem; font-weight: 800; letter-spacing: -.035em; }}
.cs-page-deck {{ color: var(--cs-muted); max-width: 760px; margin-top: .32rem; font-size: .9rem; }}
.cs-status-strip {{
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: .55rem;
  margin: .35rem 0 1rem;
}}
.cs-status-item {{
  min-height: 54px;
  border: 1px solid var(--cs-border);
  border-radius: 11px;
  background: rgba(18,29,48,.72);
  padding: .68rem .78rem;
}}
.cs-status-label {{ color: var(--cs-muted); font-size: .68rem; text-transform: uppercase; letter-spacing: .06em; }}
.cs-status-value {{ color: var(--cs-text); font-size: .86rem; margin-top: .25rem; font-weight: 700; }}
.cs-panel {{
  background: rgba(18,29,48,.78);
  border: 1px solid var(--cs-border);
  border-radius: 14px;
  padding: 1rem;
}}
.cs-risk {{
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  padding: .28rem .58rem;
  font-size: .72rem;
  font-weight: 800;
  letter-spacing: .04em;
  text-transform: uppercase;
}}
.cs-risk-low {{ background: rgba(49,199,165,.12); color: var(--cs-teal); border: 1px solid rgba(49,199,165,.22); }}
.cs-risk-elevated {{ background: rgba(244,184,96,.12); color: var(--cs-amber); border: 1px solid rgba(244,184,96,.22); }}
.cs-risk-higher {{ background: rgba(241,111,125,.12); color: var(--cs-coral); border: 1px solid rgba(241,111,125,.22); }}
.cs-risk-critical {{ background: rgba(241,111,125,.18); color: #FFC2C9; border: 1px solid rgba(241,111,125,.30); }}
div[data-testid="stForm"] {{
  background: rgba(18,29,48,.72);
  border: 1px solid var(--cs-border);
  border-radius: 14px;
  padding: 1rem;
}}
.stButton > button, .stDownloadButton > button {{
  border-radius: 9px;
  border: 1px solid rgba(53,213,232,.24);
  background: rgba(53,213,232,.08);
  color: var(--cs-text);
  min-height: 42px;
  font-weight: 700;
  transition: transform 160ms ease, box-shadow 160ms ease, background 160ms ease, border-color 160ms ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
  border-color: rgba(53,213,232,.48);
  background: rgba(53,213,232,.13);
  color: #FFFFFF;
  box-shadow: 0 8px 24px rgba(53,213,232,.10);
  transform: translateY(-1px);
}}
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"],
.stDownloadButton > button[kind="primary"],
.stDownloadButton > button[data-testid="stBaseButton-primary"] {{
  border-color: rgba(53,213,232,.52);
  background: linear-gradient(110deg, #17899A, #426DD1 76%, #6258BA);
  color: #FFFFFF;
  box-shadow: 0 8px 24px rgba(53,213,232,.12);
}}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {{
  outline: 3px solid rgba(53,213,232,.72);
  outline-offset: 3px;
}}
@keyframes cs-enter {{
  from {{ opacity: 0; transform: translateY(7px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}
.stDataFrame {{
  border: 1px solid var(--cs-border);
  border-radius: 12px;
  overflow: hidden;
}}
[data-testid="stChatMessage"] {{
  background: rgba(18,29,48,.68);
  border: 1px solid var(--cs-border);
  border-radius: 14px;
}}
@media (max-width: 900px) {{
  .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
  .cs-status-strip {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
  div[data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; }}
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
    flex: 1 1 calc(50% - .5rem) !important;
    min-width: min(100%, 210px) !important;
  }}
}}
@media (max-width: 600px) {{
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
    flex: 1 1 100% !important;
    min-width: 100% !important;
  }}
}}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{
    scroll-behavior: auto !important;
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }}
}}
</style>
"""


def inject_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def render_brand() -> None:
    st.markdown(
        """
        <div class="cs-brand">
          <div class="cs-brand-mark">CS</div>
          <div>
            <div class="cs-brand-name">CivicSense AI</div>
            <div class="cs-brand-sub">Urban Intelligence Command</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_intro(page: str, deck: str, eyebrow: str = "Civic intelligence workspace") -> None:
    st.markdown(
        f"""
        <div class="cs-page-intro">
          <div class="cs-eyebrow">{eyebrow}</div>
          <div class="cs-page-title">{page}</div>
          <div class="cs-page-deck">{deck}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_strip(items: Iterable[tuple[str, str]]) -> None:
    cells = "".join(
        f'<div class="cs-status-item"><div class="cs-status-label">{label}</div>'
        f'<div class="cs-status-value">{value}</div></div>'
        for label, value in items
    )
    st.markdown(f'<div class="cs-status-strip">{cells}</div>', unsafe_allow_html=True)


def build_urban_terrain(
    records: pd.DataFrame,
    min_cell_records: int = 8,
) -> pd.DataFrame:
    """Aggregate resolved records into coarse NYC area/year cells for a 3D view."""
    required = {
        "latitude",
        "longitude",
        "created_date",
        "duration_days",
        "sla_breach",
        "borough",
    }
    missing = required.difference(records.columns)
    if missing:
        raise ValueError(f"Urban terrain is missing required fields: {', '.join(sorted(missing))}")
    if min_cell_records < 1:
        raise ValueError("min_cell_records must be positive.")

    frame = records.copy()
    for column in ("latitude", "longitude", "duration_days", "sla_breach"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["created_date"] = pd.to_datetime(frame["created_date"], errors="coerce")
    frame = frame.dropna(
        subset=[
            "latitude",
            "longitude",
            "created_date",
            "duration_days",
            "sla_breach",
            "borough",
        ]
    )
    frame = frame.loc[
        frame["latitude"].between(40.4, 41.0)
        & frame["longitude"].between(-74.3, -73.6)
        & (frame["duration_days"] >= 0)
    ].copy()
    if frame.empty:
        return pd.DataFrame(
            columns=[
                "borough",
                "creation_year",
                "latitude_cell",
                "longitude_cell",
                "request_count",
                "benchmark_rate",
                "median_resolution_days",
            ]
        )

    frame["creation_year"] = frame["created_date"].dt.year
    frame["latitude_cell"] = frame["latitude"].round(2)
    frame["longitude_cell"] = frame["longitude"].round(2)
    terrain = (
        frame.groupby(
            ["borough", "creation_year", "latitude_cell", "longitude_cell"],
            observed=True,
            dropna=False,
        )
        .agg(
            request_count=("sla_breach", "size"),
            benchmark_rate=("sla_breach", "mean"),
            median_resolution_days=("duration_days", "median"),
        )
        .reset_index()
    )
    terrain = terrain.loc[terrain["request_count"] >= min_cell_records].reset_index(drop=True)
    terrain["cell_id"] = (
        terrain["borough"].astype(str)
        + ":"
        + terrain["latitude_cell"].astype(str)
        + ":"
        + terrain["longitude_cell"].astype(str)
    )
    return terrain


def risk_badge(category: str) -> str:
    normalized = str(category).strip().casefold()
    level = "critical" if normalized in {"critical", "high", "higher"} else (
        "elevated" if normalized in {"elevated", "medium"} else "low"
    )
    return f'<span class="cs-risk cs-risk-{level}">{category}</span>'


def apply_plot_theme(fig):
    """Apply the CivicSense dark chart theme to a Plotly figure."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(18,29,48,0.35)",
        font={"family": "Inter, Segoe UI, sans-serif", "color": COLORS["muted"]},
        title_font={"family": "Inter, Segoe UI, sans-serif", "size": 18, "color": COLORS["text"]},
        margin={"l": 24, "r": 24, "t": 68, "b": 36},
        legend={"font": {"color": COLORS["muted"]}},
        hoverlabel={
            "bgcolor": COLORS["surface_strong"],
            "bordercolor": COLORS["border"],
            "font": {"color": COLORS["text"]},
        },
    )
    fig.update_xaxes(
        gridcolor="rgba(160,185,220,0.09)",
        linecolor="rgba(160,185,220,0.16)",
        zeroline=False,
    )
    fig.update_yaxes(
        gridcolor="rgba(160,185,220,0.09)",
        linecolor="rgba(160,185,220,0.16)",
        zeroline=False,
    )
    return fig
