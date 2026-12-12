"""Reusable presentation helpers for the CivicSense Streamlit command center."""

from __future__ import annotations

from collections.abc import Iterable

import streamlit as st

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
section[data-testid="stSidebar"] [data-testid="stRadio"] label {{
  border: 1px solid transparent;
  border-radius: 10px;
  padding: .42rem .65rem;
  margin: .08rem 0;
  color: var(--cs-muted);
  transition: background 160ms ease, border-color 160ms ease, color 160ms ease;
}}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {{
  background: linear-gradient(90deg, rgba(53,213,232,.15), rgba(100,139,255,.06));
  border-color: rgba(53,213,232,.22);
  color: var(--cs-text);
}}
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
  background: rgba(255,255,255,.035);
  color: var(--cs-text);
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
  transition: all 160ms ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
  border-color: rgba(53,213,232,.48);
  background: rgba(53,213,232,.13);
  color: #FFFFFF;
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
}}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{
    scroll-behavior: auto !important;
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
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
