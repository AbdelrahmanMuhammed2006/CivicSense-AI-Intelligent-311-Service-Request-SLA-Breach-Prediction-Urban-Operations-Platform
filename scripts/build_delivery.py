"""Verify the project and create its public PDFs and private delivery archive."""

from __future__ import annotations

import base64
import binascii
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from datetime import date
from html import escape as html_escape
from importlib import metadata
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from civicsense.data import build_training_data
from civicsense.ui import WORKSPACE_ROUTES

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "generated"
FIGURES = REPORTS / "pdf_figures"
SUBMISSION = ROOT / "docs"
GUIDE_MARKDOWN = SUBMISSION / "CivicSense_AI_Complete_Guide.md"
GUIDE_PDF = SUBMISSION / "CivicSense_AI_Complete_Guide.pdf"
UNIVERSITY_REPORT_MARKDOWN = SUBMISSION / "UNIVERSITY_PROJECT_FINAL_REPORT.md"
UNIVERSITY_REPORT_HTML = ROOT / "reports" / "CivicSense_AI_University_Project_Report.html"
UNIVERSITY_REPORT_PDF = ROOT / "reports" / "CivicSense_AI_University_Project_Report.pdf"
PRIVATE = ROOT / "private_submission"
RAW_PATH = ROOT / "data" / "raw" / "nyc_311_sample.csv"
METADATA_PATH = ROOT / "data" / "raw" / "nyc_311_sample.metadata.json"
QUALITY_PATH = REPORTS / "data_quality.json"
EDA_PATH = REPORTS / "eda_summary.json"
MODEL_PATH = REPORTS / "model_metrics.json"
MODEL_METADATA_PATH = ROOT / "models" / "metadata" / "model_metadata.json"
SHAP_PATH = REPORTS / "shap_summary.json"
TEST_XML = REPORTS / "pytest_results.xml"
QUALITY_REPORT = REPORTS / "delivery_checks.json"
ZIP_PATH = ROOT / "CivicSense_AI_Final_Delivery.zip"
TEAM_INFO_PATH = PRIVATE / "team_information.md"

STYLE = getSampleStyleSheet()
STYLE.add(
    ParagraphStyle(
        name="CoverTitle",
        parent=STYLE["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=30,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#15324B"),
        spaceAfter=12,
    )
)
STYLE.add(
    ParagraphStyle(
        name="CoverSubtitle",
        parent=STYLE["Normal"],
        fontName="Helvetica",
        fontSize=12,
        leading=18,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#496276"),
        spaceAfter=10,
    )
)
STYLE.add(
    ParagraphStyle(
        name="SectionHeading",
        parent=STYLE["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#15324B"),
        spaceBefore=12,
        spaceAfter=8,
        keepWithNext=True,
    )
)
STYLE.add(
    ParagraphStyle(
        name="SubHeading",
        parent=STYLE["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#087E8B"),
        spaceBefore=7,
        spaceAfter=4,
        keepWithNext=True,
    )
)
STYLE.add(
    ParagraphStyle(
        name="BodyCompact",
        parent=STYLE["BodyText"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        spaceAfter=5,
    )
)
STYLE.add(
    ParagraphStyle(
        name="TableCell",
        parent=STYLE["BodyText"],
        fontName="Helvetica",
        fontSize=7.3,
        leading=9.2,
    )
)
STYLE.add(
    ParagraphStyle(
        name="TableHeader",
        parent=STYLE["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=7.3,
        leading=9.2,
        textColor=colors.white,
    )
)


def load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Required report input is missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def safe_paragraph(value: object, style: str = "BodyCompact") -> Paragraph:
    return Paragraph(escape(str(value)), STYLE[style])


def make_table(
    rows: list[list[object]], widths: list[float], repeat_rows: int = 1
) -> Table:
    cells = []
    for row_index, row in enumerate(rows):
        cell_style = "TableHeader" if row_index < repeat_rows else "TableCell"
        cells.append([safe_paragraph(item, cell_style) for item in row])
    table = Table(cells, colWidths=widths, repeatRows=repeat_rows, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15324B")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCD7E0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F8")]),
            ]
        )
    )
    return table


def add_footer(canvas, document) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D7E1E8"))
    canvas.setLineWidth(0.5)
    canvas.line(0.65 * inch, 0.58 * inch, 7.85 * inch, 0.58 * inch)
    canvas.setFillColor(colors.HexColor("#60758A"))
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(0.67 * inch, 0.4 * inch, "CivicSense AI | Research decision-support prototype")
    canvas.drawRightString(7.83 * inch, 0.4 * inch, f"Page {document.page}")
    canvas.restoreState()


def build_pdf(path: Path, story: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.8 * inch,
        title=path.stem.replace("_", " "),
        author="CivicSense AI Project",
    )
    document.build(story, onFirstPage=add_footer, onLaterPages=add_footer)


def _guide_inline(text: str) -> str:
    value = escape(text)
    value = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<link href="\2" color="#0C6070">\1</link>',
        value,
    )
    value = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", value)
    value = re.sub(r"`([^`]+)`", r'<font name="Courier" size="8">\1</font>', value)
    return value


def _guide_table(lines: list[str]) -> Table:
    rows = []
    header_style = ParagraphStyle(
        "GuideTableHeader",
        parent=STYLE["BodyCompact"],
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )
    for row_index, line in enumerate(lines):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        style = header_style if row_index == 0 else STYLE["BodyCompact"]
        rows.append([Paragraph(_guide_inline(cell), style) for cell in cells])
    columns = max(len(row) for row in rows)
    widths = [6.9 * inch / columns] * columns
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15324B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7E1E9")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F8")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def build_complete_guide_pdf(markdown_path: Path, pdf_path: Path) -> None:
    if not markdown_path.exists():
        raise FileNotFoundError(f"Complete project guide is missing: {markdown_path}")
    lines = markdown_path.read_text(encoding="utf-8").splitlines()
    required_sections = (
        "What this project does",
        "Application tour",
        "Short demonstration runbook",
        "AI and machine-learning components",
        "Local analytics assistant",
        "Academic requirement coverage",
        "Data source, acquisition, and downloaded resources",
        "Programs, libraries, and platforms",
        "Installation and first run (Windows PowerShell)",
        "macOS and Linux first run",
        "Common workflows",
        "Project structure",
        "Model methodology and interpretation",
        "Privacy, security, and responsible use",
        "Verification and release contents",
        "Troubleshooting",
        "Reference links",
    )
    guide_source = "\n".join(lines)
    missing_sections = [
        heading for heading in required_sections if heading not in guide_source
    ]
    if missing_sections:
        raise ValueError(f"Complete project guide is missing sections: {missing_sections}")
    story = [
        Spacer(1, 1.0 * inch),
        Paragraph("CivicSense AI", STYLE["CoverTitle"]),
        Paragraph(
            "Complete Project, Setup, Operations, and Technical Guide",
            STYLE["CoverSubtitle"],
        ),
        Paragraph(
            "Idea 03 | NYC 311 service-request resolution-risk research prototype",
            STYLE["BodyCompact"],
        ),
        Spacer(1, 0.35 * inch),
        Paragraph(
            "A single consolidated guide to the project, data, AI, application, "
            "installation, operation, sources, verification, and responsible use.",
            STYLE["BodyText"],
        ),
        PageBreak(),
    ]
    index = 0
    in_code = False
    code_lines: list[str] = []
    paragraph_lines: list[str] = []

    def flush_paragraph() -> None:
        if paragraph_lines:
            story.append(
                Paragraph(
                    _guide_inline(" ".join(paragraph_lines)),
                    STYLE["BodyText"],
                )
            )
            paragraph_lines.clear()

    while index < len(lines):
        current = lines[index].rstrip()
        index += 1
        if current.startswith("```"):
            flush_paragraph()
            if in_code:
                story.append(
                    Preformatted(
                        "\n".join(code_lines),
                        ParagraphStyle(
                            "GuideCode",
                            parent=STYLE["Code"],
                            fontSize=7.5,
                            leading=10,
                            backColor=colors.HexColor("#F1F5F8"),
                            borderColor=colors.HexColor("#D7E1E9"),
                            borderWidth=0.4,
                            borderPadding=7,
                            spaceBefore=4,
                            spaceAfter=8,
                        ),
                    )
                )
                code_lines.clear()
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(current)
            continue
        if current.startswith("|"):
            flush_paragraph()
            table_lines = [current]
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].rstrip())
                index += 1
            story.append(_guide_table(table_lines))
            story.append(Spacer(1, 7))
            continue
        if not current.strip() or current.strip() == "---":
            flush_paragraph()
            continue
        if current.startswith("# "):
            flush_paragraph()
            continue
        if current.startswith("## "):
            flush_paragraph()
            story.append(Paragraph(_guide_inline(current[3:]), STYLE["SectionHeading"]))
            continue
        if current.startswith("### "):
            flush_paragraph()
            story.append(Paragraph(_guide_inline(current[4:]), STYLE["SubHeading"]))
            continue
        if current.startswith("> "):
            flush_paragraph()
            story.append(
                Paragraph(
                    _guide_inline(current[2:]),
                    STYLE["BodyCompact"],
                )
            )
            continue
        if re.match(r"^\d+\.\s", current):
            flush_paragraph()
            story.append(
                Paragraph(
                    _guide_inline(current),
                    STYLE["BodyText"],
                )
            )
            continue
        if current.startswith("- "):
            flush_paragraph()
            story.append(
                Paragraph(
                    "- " + _guide_inline(current[2:]),
                    STYLE["BodyText"],
                )
            )
            continue
        paragraph_lines.append(current.strip())
    flush_paragraph()
    if in_code:
        raise ValueError(f"Unclosed fenced code block in {markdown_path}.")
    build_pdf(pdf_path, story)


def build_university_report(markdown_path: Path) -> None:
    if not markdown_path.exists():
        raise FileNotFoundError(f"University project report is missing: {markdown_path}")
    lines = markdown_path.read_text(encoding="utf-8").splitlines()
    html_parts = [
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">",
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
        "<title>CivicSense AI — University Project Report</title>",
        (
            "<style>body{max-width:980px;margin:2rem auto;padding:0 1.2rem;font:16px/1.65 system-ui,sans-serif;color:#142536}"
            "h1,h2,h3{line-height:1.2;color:#123b4d}h1{font-size:2.4rem}h2{margin-top:2rem;border-bottom:1px solid #d5e0e8;padding-bottom:.35rem}"
            "li{margin:.35rem 0}code{background:#edf3f7;padding:.1rem .25rem;border-radius:4px}"
            "a{color:#0c6070}table{width:100%;border-collapse:collapse;margin:1rem 0;font-size:.9rem}"
            "th,td{border:1px solid #d5e0e8;padding:.5rem;text-align:left;vertical-align:top}"
            "th{background:#15324b;color:#fff}tr:nth-child(even){background:#f2f6f8}"
            "blockquote{margin:1rem 0;padding:.8rem 1rem;background:#edf8f7;border-left:4px solid #087e8b}"
            "</style></head><body>"
        ),
    ]
    story: list = [
        Paragraph("CivicSense AI", STYLE["CoverTitle"]),
        Paragraph("University Academic Project Report", STYLE["CoverSubtitle"]),
        Paragraph(
            "Intelligent 311 Service Request SLA-Breach Prediction and Urban Operations Platform",
            STYLE["CoverSubtitle"],
        ),
        Spacer(1, 0.25 * inch),
    ]
    in_list = False

    def inline_html(value: str) -> str:
        result = html_escape(value)
        result = re.sub(
            r"\[([^\]]+)\]\((https?://[^)]+)\)",
            r'<a href="\2" rel="noopener noreferrer">\1</a>',
            result,
        )
        result = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", result)
        result = re.sub(r"`([^`]+)`", r"<code>\1</code>", result)
        return result

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            html_parts.append("</ul>")
            in_list = False

    line_index = 0
    while line_index < len(lines):
        current = lines[line_index].strip()
        if current.startswith("|"):
            close_list()
            table_lines = []
            while line_index < len(lines) and lines[line_index].strip().startswith("|"):
                table_lines.append(lines[line_index])
                line_index += 1
            table_rows = []
            for table_line in table_lines:
                cells = [cell.strip() for cell in table_line.strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    table_rows.append(cells)
            if table_rows:
                html_parts.append("<table><thead><tr>")
                html_parts.extend(f"<th>{inline_html(cell)}</th>" for cell in table_rows[0])
                html_parts.append("</tr></thead><tbody>")
                for row in table_rows[1:]:
                    html_parts.append("<tr>")
                    html_parts.extend(f"<td>{inline_html(cell)}</td>" for cell in row)
                    html_parts.append("</tr>")
                html_parts.append("</tbody></table>")
                story.append(_guide_table(table_lines))
            continue
        line_index += 1
        if not current:
            close_list()
            continue
        if current.startswith("# "):
            close_list()
            heading = current[2:]
            html_parts.append(f"<h1>{inline_html(heading)}</h1>")
            continue
        if current.startswith("## "):
            close_list()
            heading = current[3:]
            html_parts.append(f"<h2>{inline_html(heading)}</h2>")
            story.append(Paragraph(_guide_inline(heading), STYLE["SectionHeading"]))
            continue
        if current.startswith("### "):
            close_list()
            heading = current[4:]
            html_parts.append(f"<h3>{inline_html(heading)}</h3>")
            story.append(Paragraph(_guide_inline(heading), STYLE["SubHeading"]))
            continue
        if current.startswith("- "):
            if not in_list:
                html_parts.append("<ul>")
                in_list = True
            item = current[2:]
            html_parts.append(f"<li>{inline_html(item)}</li>")
            story.append(
                Paragraph("- " + _guide_inline(item), STYLE["BodyCompact"])
            )
            continue
        close_list()
        if current.startswith("> "):
            quote = current[2:]
            html_parts.append(f"<blockquote>{inline_html(quote)}</blockquote>")
            story.append(Paragraph(_guide_inline(quote), STYLE["BodyCompact"]))
            continue
        html_parts.append(f"<p>{inline_html(current)}</p>")
        story.append(Paragraph(_guide_inline(current), STYLE["BodyCompact"]))

    close_list()
    html_parts.append("</body></html>")
    UNIVERSITY_REPORT_HTML.parent.mkdir(parents=True, exist_ok=True)
    UNIVERSITY_REPORT_HTML.write_text("\n".join(html_parts), encoding="utf-8")
    build_pdf(UNIVERSITY_REPORT_PDF, story)


def add_cover(story: list, title: str, subtitle: str, private_copy: bool = False) -> None:
    story.extend(
        [
            Spacer(1, 1.15 * inch),
            Paragraph("CivicSense AI", STYLE["CoverTitle"]),
            Paragraph(escape(title), STYLE["CoverSubtitle"]),
            Spacer(1, 0.25 * inch),
            Paragraph(escape(subtitle), STYLE["CoverSubtitle"]),
            Spacer(1, 0.3 * inch),
            safe_paragraph(
                "Idea 03 | 311 Service Request SLA-Breach Risk | Advanced supervised classification",
                "BodyCompact",
            ),
            Spacer(1, 0.25 * inch),
        ]
    )
    if private_copy:
        team_lines = [
            line.strip()
            for line in TEAM_INFO_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip().startswith(tuple(f"{number}." for number in range(1, 10)))
        ]
        if not team_lines:
            raise ValueError(f"No team entries found in {TEAM_INFO_PATH}.")
        story.append(Paragraph("Private academic submission copy", STYLE["SubHeading"]))
        for line in team_lines:
            normalized = line.split(".", 1)[1].strip()
            story.append(safe_paragraph(normalized))
    story.extend([Spacer(1, 0.4 * inch), PageBreak()])


def create_figures(labeled: pd.DataFrame, metrics: dict, shap: dict) -> dict[str, Path]:
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titleweight": "bold",
            "axes.edgecolor": "#CCD7E0",
            "axes.labelcolor": "#344B5E",
            "text.color": "#15324B",
            "xtick.color": "#526779",
            "ytick.color": "#526779",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )
    output: dict[str, Path] = {}

    durations = labeled["duration_days"].dropna().clip(lower=0)
    display_limit = float(durations.quantile(0.99))
    fig, axis = plt.subplots(figsize=(7.1, 3.2))
    axis.hist(durations.clip(upper=display_limit), bins=45, color="#087E8B", edgecolor="white")
    axis.axvline(30, color="#C2413B", linestyle="--", linewidth=1.8, label="30-day research benchmark")
    axis.set(title="Resolution duration among resolved sampled requests", xlabel="Calendar days (values above 99th percentile clipped)", ylabel="Requests")
    axis.legend(frameon=False)
    fig.tight_layout()
    output["duration"] = FIGURES / "resolution_duration.png"
    fig.savefig(output["duration"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    category_rates = (
        labeled.groupby("complaint_type")["sla_breach"]
        .agg(["count", "mean"])
        .query("count >= 100")
        .sort_values("mean")
        .tail(10)
    )
    fig, axis = plt.subplots(figsize=(7.1, 3.5))
    axis.barh(category_rates.index.astype(str), category_rates["mean"] * 100, color="#087E8B")
    axis.set(title="Observed benchmark rates by complaint type (n >= 100)", xlabel="Over-30-day share (%)", ylabel="")
    fig.tight_layout()
    output["complaint"] = FIGURES / "benchmark_rate_by_complaint.png"
    fig.savefig(output["complaint"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    borough_rates = (
        labeled.groupby("borough")["sla_breach"]
        .agg(["count", "mean"])
        .query("count >= 100")
        .sort_values("mean")
    )
    fig, axis = plt.subplots(figsize=(7.1, 3.2))
    axis.bar(borough_rates.index.astype(str), borough_rates["mean"] * 100, color="#1D4ED8")
    axis.set(title="Observed benchmark rates by borough", ylabel="Over-30-day share (%)", xlabel="")
    axis.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    output["borough"] = FIGURES / "benchmark_rate_by_borough.png"
    fig.savefig(output["borough"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    comparison = metrics["comparison"]
    model_names = [entry["model"].replace("_", " ").title() for entry in comparison]
    ap_values = [entry["average_precision"] for entry in comparison]
    fig, axis = plt.subplots(figsize=(7.1, 3.3))
    axis.barh(model_names, ap_values, color=["#8797A5" if name == "Majority Baseline" else "#087E8B" for name in model_names])
    axis.set(title="Validation average precision by model", xlabel="Average precision (higher is better)", ylabel="")
    fig.tight_layout()
    output["comparison"] = FIGURES / "validation_model_comparison.png"
    fig.savefig(output["comparison"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    curves = metrics["test_metrics"]["curves"]
    fig, axis = plt.subplots(figsize=(7.1, 3.3))
    axis.plot(
        curves["roc"]["false_positive_rate"],
        curves["roc"]["true_positive_rate"],
        color="#087E8B",
        linewidth=2,
        label=f"ROC AUC = {metrics['test_metrics']['roc_auc']:.3f}",
    )
    axis.plot([0, 1], [0, 1], color="#8797A5", linestyle="--", linewidth=1)
    axis.set(title="ROC curve on chronological held-out test period", xlabel="False positive rate", ylabel="True positive rate")
    axis.legend(frameon=False)
    fig.tight_layout()
    output["roc"] = FIGURES / "test_roc_curve.png"
    fig.savefig(output["roc"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    importance = shap["global_importance"][:9]
    importance.reverse()
    fig, axis = plt.subplots(figsize=(7.1, 3.4))
    axis.barh(
        [item["feature"] for item in importance],
        [item["mean_absolute_shap"] for item in importance],
        color="#1D4ED8",
    )
    axis.set(title="Global permutation-SHAP importance", xlabel="Mean absolute SHAP value", ylabel="")
    fig.tight_layout()
    output["shap"] = FIGURES / "shap_global_importance.png"
    fig.savefig(output["shap"], dpi=160, bbox_inches="tight")
    plt.close(fig)
    return output


def run_quality_checks() -> dict:
    REPORTS.mkdir(parents=True, exist_ok=True)
    test_command = [
        sys.executable,
        "-m",
        "pytest",
        "tests",
        "-q",
        f"--junitxml={TEST_XML}",
    ]
    test_result = subprocess.run(
        test_command, check=False, cwd=ROOT, capture_output=True, text=True
    )
    print(test_result.stdout)
    if test_result.stderr:
        print(test_result.stderr, file=sys.stderr)
    if test_result.returncode:
        raise RuntimeError(f"Pytest failed with exit code {test_result.returncode}.")

    lint_command = [sys.executable, "-m", "ruff", "check", "."]
    lint_result = subprocess.run(
        lint_command, check=False, cwd=ROOT, capture_output=True, text=True
    )
    print(lint_result.stdout)
    if lint_result.stderr:
        print(lint_result.stderr, file=sys.stderr)
    if lint_result.returncode:
        raise RuntimeError(f"Ruff failed with exit code {lint_result.returncode}.")

    from streamlit.testing.v1 import AppTest

    app_test = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    if app_test.exception:
        raise RuntimeError(f"Streamlit startup failed: {app_test.exception[0].message}")
    workspace_names = list(WORKSPACE_ROUTES)
    content_routes = [
        (workspace, route)
        for workspace, routes in WORKSPACE_ROUTES.items()
        for route in routes
    ]

    def route_state_key(workspace: str) -> str:
        return "workspace_route_" + "_".join(
            workspace.casefold().replace("&", " ").split()
        )

    navigation_button = next(
        (
            button
            for button in app_test.get("button")
            if button.key == "nav_geo_temporal_intelligence"
        ),
        None,
    )
    if navigation_button is None:
        raise RuntimeError("The Geo & Temporal Intelligence navigation button is missing.")
    navigation_button.click()
    app_test.run()
    if app_test.session_state["current_page"] != "Geo & Temporal Intelligence":
        raise RuntimeError("Navigation button did not open Geo & Temporal Intelligence.")

    for workspace, route in content_routes:
        app_test.session_state["current_page"] = workspace
        app_test.session_state[route_state_key(workspace)] = route
        app_test.run()
        if app_test.exception:
            raise RuntimeError(
                f"Streamlit route {route!r} in {workspace!r} failed: "
                f"{app_test.exception[0].message}"
            )

    app_test.session_state["current_page"] = "Geo & Temporal Intelligence"
    app_test.run()
    visualization_selector = next(
        (widget for widget in app_test.selectbox if widget.label == "Visualization"),
        None,
    )
    if visualization_selector is None:
        raise RuntimeError("The Urban Intelligence Map visualization selector is missing.")
    visualization_selector.set_value("Interactive point map")
    app_test.run()
    if app_test.exception:
        raise RuntimeError(
            f"Urban point-map interaction failed: {app_test.exception[0].message}"
        )

    if "Reports center" not in WORKSPACE_ROUTES["Reports & Data Dictionary"]:
        raise RuntimeError("The Reports Center page is missing from Streamlit navigation.")
    report_workspace = "Reports & Data Dictionary"
    app_test.session_state["current_page"] = report_workspace
    app_test.session_state[route_state_key(report_workspace)] = "Reports center"
    app_test.run()
    if app_test.exception:
        raise RuntimeError(
            f"Reports Center startup failed: {app_test.exception[0].message}"
        )
    initial_range = next(
        widget.value for widget in app_test.date_input if widget.label == "Creation date range"
    )
    initial_count = next(
        widget.value for widget in app_test.metric if widget.label == "Matching requests"
    )
    report_start = max(initial_range[0], date(2024, 1, 1))
    report_end = min(initial_range[1], date(2024, 12, 31))
    if report_start > report_end:
        raise RuntimeError("The real sample has no available dates for the report filter smoke test.")
    next(
        widget for widget in app_test.date_input if widget.label == "Creation date range"
    ).set_value((report_start, report_end))
    app_test.run()
    if app_test.exception:
        raise RuntimeError(
            f"Reports Center filter interaction failed: {app_test.exception[0].message}"
        )
    report_count = next(
        widget.value for widget in app_test.metric if widget.label == "Matching requests"
    )
    if report_count == initial_count:
        raise RuntimeError("Reports Center date filtering did not change the matching request count.")
    if len(app_test.get("download_button")) != 2:
        raise RuntimeError("Reports Center must expose both PDF and aggregate CSV downloads.")

    if "Grounded analytics assistant" not in WORKSPACE_ROUTES["Supervisor Copilot & Viva"]:
        raise RuntimeError("The grounded analytics assistant page is missing.")
    assistant_workspace = "Supervisor Copilot & Viva"
    app_test.session_state["current_page"] = assistant_workspace
    app_test.session_state[route_state_key(assistant_workspace)] = "Grounded analytics assistant"
    app_test.run()
    next(
        widget for widget in app_test.text_input if widget.label == "Ask CivicSense"
    ).set_value("Which borough has the highest 30-day benchmark rate?")
    next(
        widget for widget in app_test.form_submit_button
        if widget.label == "Analyze local sample"
    ).click()
    app_test.run()
    if app_test.exception:
        raise RuntimeError(
            f"Grounded analytics assistant interaction failed: {app_test.exception[0].message}"
        )
    assistant_history = app_test.session_state.get("assistant_history", [])
    if not assistant_history or "not an official NYC SLA rate" not in assistant_history[-1]["answer"]:
        raise RuntimeError("Grounded analytics assistant did not return the expected data-grounded answer.")

    suites = ET.parse(TEST_XML).getroot().findall(".//testsuite")
    counts = {
        name: sum(int(suite.attrib.get(name, "0")) for suite in suites)
        for name in ("tests", "failures", "errors", "skipped")
    }
    counts["passed"] = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
    quality = {
        "pytest": counts,
        "ruff": "passed",
        "streamlit_workspaces": {
            "count": len(workspace_names),
            "names": workspace_names,
            "content_routes": len(content_routes),
            "status": "passed",
        },
        "reports_center_interaction": {
            "date_filter": "passed",
            "download_controls": "PDF and aggregate CSV available",
        },
        "navigation_interaction": "grouped sidebar button opened the Urban Intelligence Map",
        "urban_map_interaction": {
            "3d_terrain": "route rendered from the real sample",
            "point_map": "visualization selector interaction passed",
        },
        "assistant_interaction": "grounded benchmark comparison passed",
    }
    QUALITY_REPORT.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    return quality


def add_public_report(
    story: list,
    metadata: dict,
    model_metadata: dict,
    quality: dict,
    eda: dict,
    metrics: dict,
    shap: dict,
    figures: dict[str, Path],
    include_cover: bool = True,
) -> None:
    if include_cover:
        add_cover(
            story,
            "Project Report",
            "Intelligent 311 Service Request SLA-Breach Prediction and Urban Operations Platform",
        )
    test = metrics["test_metrics"]
    sample_quality = quality["sample_quality"]
    supervised_quality = quality["supervised_training_quality"]
    story.append(Paragraph("Executive summary", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            f"CivicSense AI is a local research and decision-support prototype for NYC 311. "
            f"It scores requests using creation-time information to rank likely outcomes beyond "
            f"a 30-calendar-day research benchmark. The acquired sample contains {sample_quality['rows_received']:,} "
            f"rows; {supervised_quality['eligible_resolved_records']:,} resolved records had valid outcomes, "
            f"while {supervised_quality['excluded_from_supervised_outcome']:,} unresolved requests were "
            f"kept outcome-unknown. On the untouched chronological test period the selected "
            f"{model_metadata['selected_model'].replace('_', ' ')} achieved average precision "
            f"{test['average_precision']:.3f}, recall {test['recall']:.3f}, precision {test['precision']:.3f}, "
            f"and F1 {test['f1']:.3f}. Scores are uncalibrated ranking values, not verified breach "
            f"probabilities. The 30-day target is a project research convention, not an official NYC SLA."
        )
    )
    story.append(Paragraph("Problem and intended use", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "Idea 03 addresses the operational question of which new 311 requests may need earlier "
            "human review because historical resolved requests with similar intake-time context "
            "were more likely to remain open beyond the research benchmark. The intended users are "
            "operations analysts and academic reviewers. The application is decision support only; "
            "it does not change case handling, determine entitlement, or establish agency performance."
        )
    )

    story.append(Paragraph("Data source and quality", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            f"Source: {metadata['publisher']} dataset {metadata['dataset_id']}, retrieved "
            f"{metadata['retrieved_at'][:10]} through selected-column, quarter-bounded Socrata API "
            f"queries. The sample is deterministic and capped, selecting recent creation timestamps "
            f"within each quarter from 2020 through 2024, plus a separate trailing-30-day slice of "
            f"currently open requests. It is not random and is not citywide-representative."
        )
    )
    rows = [
        ["Measured item", "Observed value"],
        ["Raw rows / distinct request IDs", f"{sample_quality['rows_received']:,} / {sample_quality['rows_after_duplicate_removal']:,}"],
        ["Duplicate IDs removed", f"{sample_quality['duplicate_request_ids_removed']:,}"],
        ["Valid resolved / right-censored open", f"{supervised_quality['eligible_resolved_records']:,} / {supervised_quality['missing_closed_date_right_censored']:,} ({sample_quality['right_censored_pct']:.2%} open)"],
        ["Invalid creation/closure relationships", f"{supervised_quality['closed_before_created_invalid']:,}"],
        ["Missing due_date", f"{sample_quality['missing_values_before_cleaning']['due_date']:,}"],
        ["Distinct complaint types / agencies", f"{sample_quality['complaint_type_distinct']} / {sample_quality['agency_distinct']}"],
        ["Resolved target prevalence", f"{supervised_quality['target_prevalence']:.2%}"],
    ]
    story.append(make_table(rows, [2.4 * inch, 4.65 * inch]))
    story.append(Spacer(1, 7))
    story.append(
        safe_paragraph(
            "The source metadata describes due_date as an expected agency update date, not a "
            "resolution deadline; it is excluded from labels and features. No license ID was "
            "returned by metadata, so terms should be reviewed before redistribution. The project "
            "does not include the full raw source data in its public repository or delivery archive."
        )
    )

    story.append(Paragraph("Target, censoring, and leakage controls", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "The positive label is a resolved request closed strictly more than 30 elapsed calendar "
            "days after creation; 30 days or less is negative. Business-day calendars are not used. "
            "Unresolved requests have unknown eventual outcomes and are excluded from supervised "
            "labels, rather than marked as negatives. At prediction time, candidate inputs are "
            "creation hour, weekday, month, weekend flag, agency, complaint type, borough, location "
            "type, and intake channel. IDs, address, coordinates, due date, closure date, status, "
            "resolution text, update fields, and outcome-derived values are excluded."
        )
    )
    story.append(
        safe_paragraph(
            "The split is chronological and keeps identical creation timestamps within one partition. "
            "Timestamp-aware TimeSeriesSplit folds are used for tuning on the training period. Model "
            "selection and the F1 threshold use validation data only; the selected preprocessing/model "
            "pipeline is refit on train plus validation, then evaluated on the untouched latest period."
        )
    )

    story.append(Paragraph("Exploratory analysis", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "Findings below are descriptive of this sample, use at least 100 resolved examples per "
            "group where specified, and do not establish causal effects or service guarantees."
        )
    )
    for index, finding in enumerate(eda["findings"], start=1):
        story.append(Paragraph(f"Finding {index}: {escape(finding['finding'])}", STYLE["SubHeading"]))
        story.append(safe_paragraph(f"Observed: {finding['evidence']}"))
        story.append(safe_paragraph(f"Interpretation: {finding['interpretation']}"))
        story.append(safe_paragraph(f"Operational relevance: {finding['operational_relevance']}"))
    story.append(Image(str(figures["duration"]), width=6.9 * inch, height=3.12 * inch))
    story.append(Image(str(figures["complaint"]), width=6.9 * inch, height=3.4 * inch))
    story.append(Image(str(figures["borough"]), width=6.9 * inch, height=3.12 * inch))

    story.append(Paragraph("Model development and validation", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "A majority-class baseline was compared with Logistic Regression, Extra Trees, "
            "HistGradientBoosting, and a tuned Logistic Regression. The preprocessing pipeline "
            "uses training-fitted scaling and one-hot encoding with safe unknown-category handling. "
            "Model choice uses validation average precision due to the imbalanced target."
        )
    )
    comparison_rows = [["Validation model", "F1", "Recall", "ROC AUC", "Avg precision"]]
    for entry in metrics["comparison"]:
        comparison_rows.append(
            [
                entry["model"].replace("_", " ").title(),
                f"{entry['f1']:.3f}",
                f"{entry['recall']:.3f}",
                f"{entry['roc_auc']:.3f}",
                f"{entry['average_precision']:.3f}",
            ]
        )
    story.append(make_table(comparison_rows, [2.05 * inch, 0.85 * inch, 0.85 * inch, 1.0 * inch, 1.25 * inch]))
    story.append(Spacer(1, 7))
    story.append(Image(str(figures["comparison"]), width=6.9 * inch, height=3.25 * inch))
    story.append(Paragraph("Held-out chronological test", STYLE["SubHeading"]))
    test_rows = [
        ["Metric", "Value", "Metric", "Value"],
        ["Rows", f"{test['test_rows']:,}", "Threshold", f"{test['decision_threshold']:.3f}"],
        ["Accuracy", f"{test['accuracy']:.3f}", "Precision", f"{test['precision']:.3f}"],
        ["Recall", f"{test['recall']:.3f}", "F1", f"{test['f1']:.3f}"],
        ["ROC AUC", f"{test['roc_auc']:.3f}", "Average precision", f"{test['average_precision']:.3f}"],
        ["False positives", str(test["false_positive_count"]), "False negatives", str(test["false_negative_count"])],
        ["True negatives", str(test["confusion_matrix"][0][0]), "True positives", str(test["confusion_matrix"][1][1])],
    ]
    story.append(make_table(test_rows, [1.6 * inch, 1.2 * inch, 1.6 * inch, 1.6 * inch]))
    story.append(Spacer(1, 7))
    story.append(Image(str(figures["roc"]), width=6.9 * inch, height=3.25 * inch))
    story.append(
        safe_paragraph(
            f"The threshold {test['decision_threshold']:.3f} was selected on validation scores by "
            f"maximizing F1. The test period contains {test['positive_count']:,} positives and "
            f"{test['negative_count']:,} negatives. The majority baseline has higher raw accuracy "
            "because of class imbalance but identifies no positive cases at its default decision. "
            "The displayed model scores are explicitly uncalibrated; thresholded decisions are not "
            "automated actions."
        )
    )

    story.append(Paragraph("Explainability", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            f"Permutation SHAP was calculated for {shap['explained_rows']} actual resolved sample "
            f"records against a {shap['background_rows']}-row background using the fitted pipeline. "
            "Categorical values were mapped through the fitted encoder vocabulary, and attributions "
            "were aggregated to original feature names."
        )
    )
    shap_rows = [["Feature", "Mean absolute SHAP"]]
    for item in shap["global_importance"]:
        shap_rows.append([item["feature"], f"{item['mean_absolute_shap']:.6f}"])
    story.append(make_table(shap_rows, [3.1 * inch, 2.2 * inch]))
    story.append(Image(str(figures["shap"]), width=6.9 * inch, height=3.25 * inch))
    story.append(
        safe_paragraph(
            "SHAP describes how fitted-model inputs move an output relative to the background; it "
            "does not prove causation or that changing a feature would change a real case outcome. "
            "Local explanations are intended as review aids and do not justify adverse action."
        )
    )

    story.append(Paragraph("Application and reproducibility", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "The Streamlit app has 12 data/model-backed pages: Executive dashboard, Complaint "
            "explorer, Risk prioritization queue, Case investigation, Prediction studio, Batch "
            "prediction center, Model evaluation, Reports center, Explainability lab, Urban "
            "intelligence map, Data quality, and Grounded analytics assistant. The assistant uses explicit local "
            "calculations only; no hosted LLM or paid API is configured. The app is designed for "
            "local execution, and no hosted deployment is claimed."
        )
    )
    story.append(
        safe_paragraph(
            "From Python 3.11 or 3.12, install requirements, install the package in editable mode, "
            "run `python -m civicsense.ingest`, `python -m civicsense.train`, then "
            "`streamlit run app.py`. Run `python scripts/build_delivery.py` for automated tests, "
            "lint, route smoke checks, PDFs, and the local delivery archive."
        )
    )
    story.append(Paragraph("Limitations and responsible use", STYLE["SectionHeading"]))
    for limitation in [
        "The capped end-of-quarter sample and recent-open slice are deterministic and non-random; results may not generalize to all NYC 311 requests.",
        "The 30-calendar-day threshold is a research benchmark, not an official NYC resolution SLA; the source due_date is not interpreted as a resolution deadline.",
        "Open requests are right-censored and their eventual outcomes remain unknown.",
        "Model scores are uncalibrated, and recall/precision tradeoffs can create missed cases and unnecessary review work.",
        "Historical associations can reflect category mix, policy, geography, or operational changes; explanations are not causal evidence.",
        "The source metadata does not expose a license ID; review NYC Open Data terms before redistribution.",
        "The prototype does not implement a hosted LLM, autonomous agents, authentication, database persistence, or online deployment.",
    ]:
        story.append(safe_paragraph(f"- {limitation}"))
    story.append(Paragraph("Sources", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "NYC Open Data, 311 Service Requests from 2020 to Present, dataset erm2-nwe9: "
            "https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9"
        )
    )
    story.append(
        safe_paragraph(
            "NYC Open Data dataset metadata: https://data.cityofnewyork.us/api/views/erm2-nwe9.json. "
            "Academic requirements and the Idea 03 source were supplied as local course documents."
        )
    )


def add_code_explanation(story: list, quality: dict) -> None:
    add_cover(story, "Code Explanation", "Repository map, component responsibilities, and data flow")
    story.append(Paragraph("Project structure", STYLE["SectionHeading"]))
    modules = [
        ["File or directory", "Responsibility"],
        ["app.py", "12-page Streamlit interface; connects real sample data, saved predictions, explanations, export, and local analytics."],
        ["src/civicsense/config.py", "Shared paths, feature schema, source columns, and explicit forbidden-feature contract."],
        ["src/civicsense/ingest.py", "Bounded official Socrata queries, selected fields, local raw CSV, and retrieval manifest."],
        ["src/civicsense/data.py", "Date parsing, duplicate and quality checks, right-censoring, 30-day labels, safe intake-time features."],
        ["src/civicsense/train.py", "Chronological timestamp-grouped partitions, baseline/classifier comparison, time-series CV tuning, validation threshold, test metrics, serialization."],
        ["src/civicsense/predict.py", "Loads the fitted pipeline and returns scores, risk categories, and limitations."],
        ["src/civicsense/explainability.py", "Model-aligned permutation SHAP, category encoding adapter, global importance, and local reason codes."],
        ["src/civicsense/batch.py", "CSV schema validation, bounded in-memory scoring, and privacy-limited export."],
        ["src/civicsense/reporting.py", "Inclusive date and category filters, aggregate-only CSV serialization, and in-memory PDF reports."],
        ["scripts/run_eda.py", "Recomputes measured sample quality, findings, and interactive EDA figures."],
        ["scripts/run_shap_report.py", "Loads the saved model and generates global/local SHAP evidence from real sample rows."],
        ["scripts/build_delivery.py", "Runs tests, Ruff, and Streamlit route smoke checks; generates PDFs and validates a local ZIP."],
        ["tests/", "Focused regression checks for data contract, right-censoring, target leakage, timestamp splitting, model behavior, reload, batch, and XAI."],
        ["docs/ and project controls", "Methodology, architecture, provenance, setup, compliance, task tracking, decisions, risks, status, and handoff."],
    ]
    story.append(make_table(modules, [2.05 * inch, 4.95 * inch]))
    story.append(Paragraph("End-to-end data and model flow", STYLE["SectionHeading"]))
    for item in [
        "1. Ingestion requests bounded windows from the official NYC API and stores the original sample plus a manifest locally.",
        "2. Cleaning validates fields and date relationships. Unresolved cases remain outcome-unknown; only valid resolved cases receive the research target.",
        "3. Feature construction keeps only values available at intake. Preprocessing is inside the fitted scikit-learn Pipeline.",
        "4. Training uses timestamp-preserving chronological train, validation, and test partitions. Candidate selection and threshold tuning do not use the test period.",
        "5. The final pipeline is serialized; Streamlit loads it for forms, open-case ranking, and batch scoring.",
        "6. SHAP reads the fitted pipeline and original sample features. Local reasons are linked to the model output, not causal explanations.",
    ]:
        story.append(safe_paragraph(item))
    story.append(Paragraph("Verification evidence", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            f"The current delivery generator recorded {quality['pytest']['passed']} passing tests, "
            f"{quality['pytest']['failures']} failures, {quality['pytest']['skipped']} skipped, "
            f"a passing Ruff run, and successful startup/navigation of all "
            f"{quality['streamlit_workspaces']['count']} Streamlit workspaces."
        )
    )
    story.append(
        safe_paragraph(
            "For the unified project, method, data dictionary, source, architecture, and "
            "responsible-use guide, see docs/CivicSense_AI_Complete_Guide.md."
        )
    )


def add_setup_guide(story: list, page_names: list[str]) -> None:
    add_cover(story, "Setup and User Guide", "Local installation, reproducible model training, and application walkthrough")
    story.append(Paragraph("Requirements", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "Use Python 3.11 or 3.12 and Windows PowerShell, with internet access for the first "
            "download from NYC Open Data. No paid API key is required. Install project dependencies "
            "from requirements.txt and use a project-local virtual environment."
        )
    )
    for command in [
        "py -3.12 -m venv .venv",
        r".\.venv\Scripts\Activate.ps1",
        "python -m pip install --upgrade pip",
        "pip install -r requirements.txt",
        "pip install -e .",
        "python -m civicsense.ingest",
        "python -m civicsense.train",
        "streamlit run app.py",
    ]:
        story.append(safe_paragraph(f"`{command}`"))
    story.append(Paragraph("Application pages", STYLE["SectionHeading"]))
    for page_name in page_names:
        story.append(safe_paragraph(f"- {page_name}"))
    story.append(Paragraph("Batch prediction", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "CSV input should provide a creation timestamp and may provide agency, complaint_type, "
            "borough, location_type, and open_data_channel_type. Omitted categorical values are "
            "handled as Unknown. The interface applies file/row limits and exports scores without "
            "raw coordinates or resolution fields. Scores are uncalibrated."
        )
    )
    story.append(Paragraph("Reproducibility and interpretation", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            "The ingestion sample and manifest remain under ignored data/raw/. Retraining is "
            "reproducible with the current source sample via `python -m civicsense.train`. Re-run "
            "EDA and explanations with `python scripts/run_eda.py` and "
            "`python scripts/run_shap_report.py`. Open cases remain outcome-unknown. The target is "
            "more than 30 calendar days to closure, not an official NYC service deadline."
        )
    )
    story.append(Paragraph("Troubleshooting", STYLE["SectionHeading"]))
    for item in [
        "If raw data is missing, run the bounded ingestion command and verify internet access.",
        "If the model artifact is missing, run the training command after successful acquisition.",
        "If Streamlit reports a missing package, reactivate the project virtual environment and reinstall requirements.",
        "Do not commit data/raw/, .env files, private submission information, or the .venv directory.",
    ]:
        story.append(safe_paragraph(f"- {item}"))


def add_testing_report(story: list, quality: dict, metrics: dict) -> None:
    add_cover(story, "Testing and Quality Report", "Evidence from automated tests, lint, and application route checks")
    test = quality["pytest"]
    story.append(Paragraph("Quality gate results", STYLE["SectionHeading"]))
    rows = [
        ["Check", "Result", "Evidence"],
        ["Pytest", f"{test['passed']} passed; {test['failures']} failed; {test['skipped']} skipped", "JUnit XML generated by this build"],
        ["Ruff", quality["ruff"], "Full project check"],
        ["Streamlit workspaces", f"{quality['streamlit_workspaces']['count']} passed", "All workspace content routes start in AppTest"],
        ["Reports Center", "Date filter and exports available", "AppTest confirms the filtered matching count changes and both download controls render"],
        ["Model artifact", "Reloadable pipeline", "Unit test checks identical scores after serialization and reload"],
        ["SHAP", "Executed on real sample", "Finite aligned attributions and current summary artifact"],
    ]
    story.append(make_table(rows, [1.25 * inch, 1.65 * inch, 4.1 * inch]))
    story.append(Paragraph("Test coverage", STYLE["SectionHeading"]))
    for item in [
        "Data tests cover required fields, date parsing, duplicate handling, unresolved/right-censored outcomes, target construction, and leakage-safe features.",
        "Temporal tests cover chronological boundaries and ensure identical creation timestamps cannot cross outer partitions or CV folds.",
        "Model tests cover preprocessing, unseen categories, valid bounded scores, serialization/reload consistency, and prediction output.",
        "Batch tests cover required columns, invalid rows, size limits, and privacy-limited output.",
        "Reporting tests cover inclusive date filters, right-censored outcomes, aggregate-only CSV fields, and generated PDF integrity.",
        "Explainability tests cover supported global/local SHAP output, finite values, and feature alignment.",
    ]:
        story.append(safe_paragraph(f"- {item}"))
    test_metrics = metrics["test_metrics"]
    story.append(Paragraph("Held-out error analysis", STYLE["SectionHeading"]))
    story.append(
        safe_paragraph(
            f"On {test_metrics['test_rows']:,} chronologically held-out records, threshold "
            f"{test_metrics['decision_threshold']:.3f} yielded {test_metrics['false_positive_count']} "
            f"false positives and {test_metrics['false_negative_count']} false negatives. These "
            "errors show the operational tradeoff: false positives add unnecessary review, while "
            "false negatives leave a benchmark-positive case unflagged. The test score is not calibrated."
        )
    )
    story.append(
        safe_paragraph(
            "The automated route smoke test checks app startup and each page using Streamlit AppTest. "
            "The Reports Center date filter changed the matched request count and exposed both "
            "downloads. This is not a full browser, accessibility, load, or security assessment. "
            "No production deployment has been performed."
        )
    )


def add_compliance_report(story: list, metadata: dict, quality: dict, eda: dict, metrics: dict, shap: dict) -> None:
    add_cover(story, "Academic Compliance Matrix", "Evidence mapping for the supplied ML requirements and Idea 03")
    rows = [
        ["Requirement", "Status and evidence", "Remaining limitation"],
        ["Problem, user, objective, and Idea 03", "Implemented: project scope, target, intended users, and non-decision-support limitation documented.", "Prototype is not an operational city deployment."],
        ["Official real-data source and provenance", "Verified: NYC Open Data Socrata API; retrieval manifest records fields, windows, and count.", "Metadata did not expose a license ID; review terms before redistribution."],
        ["Data quality and cleaning", f"Verified: full 53,000-row sample quality report; {quality['pytest']['passed']} tests.", "Sample is deterministic and not representative."],
        ["Target, right-censoring, and leakage", "Implemented: >30 calendar-day research threshold; unresolved outcomes excluded; intake-only features.", "Threshold is not an official NYC resolution SLA."],
        ["EDA and evidence-based findings", f"Verified: {len(eda['findings'])} measured findings plus figures for resolution, category, and borough.", "Associations are descriptive and sample-dependent."],
        ["Chronological evaluation and classifiers", f"Verified: baseline plus {len(metrics['comparison']) - 1} classifiers; timestamp-grouped splits and training-only temporal CV.", f"Held-out AP {metrics['test_metrics']['average_precision']:.3f}; no external replication."],
        ["Metrics, error analysis, calibration", "Verified: accuracy, precision, recall, F1, ROC AUC, AP, confusion matrix, FP/FN; scores labeled uncalibrated.", "No probability calibration deployed."],
        ["Global/local explainability", f"Verified: real permutation SHAP on {shap['explained_rows']} sample rows with local reasons.", "SHAP is not causal and subgroup bias remains a concern."],
        ["Working Streamlit application", f"Verified: {quality['streamlit_workspaces']['count']} workspaces and all content routes start in AppTest.", "Local-only; no authentication, hosting, or browser-level audit."],
        ["Filtered aggregate reporting", "Verified: report tests and AppTest date-filter interaction; aggregate PDF/CSV controls render.", "No real-browser download/accessibility test."],
        ["Testing and documentation", "Verified: pytest, Ruff, setup, user, architecture, methodology, data dictionary, references, and handoff.", "No separate SRS or additional rubric was supplied."],
        ["Agentic AI / RAG / hosted LLM", "Not implemented: assistant is deterministic and grounded in local calculations.", "No model provider, paid API, retrieval index, or multi-agent orchestration."],
        ["Deployment and monitoring", "Not implemented: documented as out of scope for this local deliverable.", "No hosted URL, database, authentication, or scheduled drift monitoring."],
    ]
    story.append(make_table(rows, [1.6 * inch, 2.95 * inch, 2.45 * inch]))
    story.append(Spacer(1, 8))
    story.append(
        safe_paragraph(
            "Statuses distinguish implemented and verified functionality from deferred product "
            "capabilities. Evidence is derived from the current sample, model metadata, test run, "
            "and application smoke check; no unmeasured citywide claims are made."
        )
    )


def add_technology_report(story: list) -> None:
    add_cover(story, "Technology and Methods", "Selected stack, responsibilities, and implementation evidence")
    packages = [
        ("Python", None, "Runtime for ingestion, analysis, model pipeline, app, tests, and reports."),
        ("pandas", "pandas", "Selected-column data processing, cleaning, target and features."),
        ("NumPy", "numpy", "Array handling and numerical support."),
        ("scikit-learn", "scikit-learn", "Preprocessing pipelines, classifiers, temporal CV, metrics, and serialization-compatible pipeline."),
        ("SHAP", "shap", "Permutation SHAP for global and local feature attribution."),
        ("Streamlit", "streamlit", "Interactive local dashboard and operational workflows."),
        ("Plotly", "plotly", "Interactive charts in the application and EDA workflow."),
        ("Matplotlib", "matplotlib", "Static figures embedded in academic PDFs."),
        ("ReportLab", "reportlab", "Programmatic PDF document generation."),
        ("pytest", "pytest", "Automated data, model, batch, and explainability tests."),
        ("Ruff", "ruff", "Python lint and style checks."),
        ("Requests", "requests", "Official NYC Socrata API retrieval."),
        ("joblib", "joblib", "Saved complete preprocessing and classifier pipeline."),
    ]
    rows = [["Technology", "Version", "Purpose"]]
    for label, distribution, purpose in packages:
        version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}" if distribution is None else metadata.version(distribution)
        rows.append([label, version, purpose])
    story.append(make_table(rows, [1.2 * inch, 0.8 * inch, 5.0 * inch]))
    story.append(Paragraph("Modeling choices", STYLE["SectionHeading"]))
    for item in [
        "Target: resolved more than 30 elapsed calendar days after creation; open cases are outcome-unknown.",
        "Features: four creation-time calendar fields and five intake-time categories.",
        "Preprocessing: training-fitted numeric scaling and one-hot encoding with unknown-category handling.",
        "Candidates: majority baseline, Logistic Regression, Extra Trees, HistGradientBoosting, and tuned Logistic Regression.",
        "Selection: validation average precision; threshold selected on validation for F1; chronological test used once after selection.",
        "Interpretability: permutation SHAP with encoded category values mapped through the fitted preprocessing vocabulary.",
    ]:
        story.append(safe_paragraph(f"- {item}"))
    story.append(
        safe_paragraph(
            "XGBoost, LangGraph, vector databases, hosted language models, and geocoding are not "
            "required for the working local prototype and are not installed as application dependencies."
        )
    )


def add_demo_guide(story: list, metrics: dict) -> None:
    add_cover(story, "Live Demo Guide", "A short, reproducible walkthrough of the real-data application")
    story.append(Paragraph("Before presenting", STYLE["SectionHeading"]))
    for item in [
        "Activate the project virtual environment and start Streamlit with `streamlit run app.py`.",
        "Confirm the local raw sample and saved pipeline are present; do not download data during a live presentation.",
        "Use the included model metadata and generated findings rather than making citywide or official-SLA claims.",
    ]:
        story.append(safe_paragraph(f"- {item}"))
    story.append(Paragraph("Suggested 7-minute walkthrough", STYLE["SectionHeading"]))
    steps = [
        ("1 minute - Executive dashboard", "Show observed sample volume, outcome status, temporal patterns, and the sample-coverage caveat."),
        ("1 minute - Risk prioritization queue", "Filter current open sample records, sort by uncalibrated risk ranking, and explain that outcomes remain unknown."),
        ("1 minute - Case investigation", "Open a sampled case and show its intake-time fields, model score, and local SHAP reasons without sharing precise address data."),
        ("1 minute - Prediction studio", "Enter only creation-time information and demonstrate unseen-category-safe inference."),
        ("1 minute - Explainability and evaluation", f"Show the top SHAP features and test AP {metrics['test_metrics']['average_precision']:.3f}, recall {metrics['test_metrics']['recall']:.3f}, and confusion matrix."),
        ("1 minute - Data quality and methodology", "Explain the 53,000-row capped sample, 3,377 right-censored open requests, 30-day research target, and chronological split."),
        ("1 minute - Grounded analytics assistant", "Try its supported 30-day benchmark share, median resolution time, borough/request volume, open-request, or open-case risk-ranking queries."),
    ]
    for title, description in steps:
        story.append(Paragraph(escape(title), STYLE["SubHeading"]))
        story.append(safe_paragraph(description))
    story.append(Paragraph("Suggested answers to likely questions", STYLE["SectionHeading"]))
    qa = [
        ["Question", "Evidence-based answer"],
        ["Is 30 days an official NYC SLA?", "No. It is a transparent research benchmark; due_date is an expected update date."],
        ["Are open requests labeled as successes?", "No. Their resolution outcomes are right-censored and unknown, so they are excluded from supervised target labels."],
        ["Are displayed scores probabilities?", "No. They are uncalibrated model scores used for ranking and thresholded research evaluation."],
        ["Does the model represent all NYC requests?", "Not established. The sample uses capped latest-timestamp windows and is not random or citywide-representative."],
        ["Does SHAP show what causes delays?", "No. SHAP describes model attribution, not causation or a guaranteed effect of changing a feature."],
        ["Is the assistant a hosted generative agent?", "No. It is deterministic local analytics and does not call an LLM or paid API."],
    ]
    story.append(make_table(qa, [2.05 * inch, 4.95 * inch]))


def collect_delivery_files() -> list[Path]:
    excluded_dirs = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
    allowed_extensions = {
        ".py",
        ".md",
        ".toml",
        ".txt",
        ".yml",
        ".yaml",
        ".json",
        ".png",
        ".pdf",
        ".html",
        ".css",
        ".js",
        ".ipynb",
        ".sh",
        ".bat",
        ".joblib",
    }
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        relative_text = relative.as_posix()
        if any(
            part in excluded_dirs or part.endswith(".egg-info")
            for part in relative.parts
        ):
            continue
        if relative_text.startswith(("data/raw/", "data/interim/", "data/processed/")):
            continue
        if relative_text.startswith("reports/figures/"):
            continue
        if relative_text == "reports/generated/delivery_checks.json":
            continue
        if relative_text.startswith("reports/generated/"):
            if path.suffix.lower() not in {".json", ".md", ".png"}:
                continue
        elif path.suffix.lower() not in allowed_extensions and relative_text not in {
            ".gitattributes",
            ".gitignore",
            ".env.example",
        }:
            continue
        if path.name in {".env", "CivicSense_AI_Final_Delivery.zip"}:
            continue
        if relative_text.startswith("private_submission/"):
            continue
        if path.name == "Makefile":
            files.append(path)
            continue
        files.append(path)
    return sorted(files)


def create_delivery_zip() -> dict:
    if not TEAM_INFO_PATH.exists():
        raise FileNotFoundError(f"Required private academic information is missing: {TEAM_INFO_PATH}")
    files = collect_delivery_files()
    if not files:
        raise RuntimeError("No project files were selected for the delivery archive.")
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    if ZIP_PATH.exists():
        if not ZIP_PATH.is_file():
            raise RuntimeError(f"Resolved delivery archive path is not a file: {ZIP_PATH}")
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(ZIP_PATH, "r") as archive:
        corrupt_member = archive.testzip()
        names = archive.namelist()
        if corrupt_member:
            raise RuntimeError(f"ZIP integrity check failed for {corrupt_member}.")
        if any(name.startswith(("data/raw/", "data/interim/", "data/processed/", ".venv/")) for name in names):
            raise RuntimeError("Delivery archive unexpectedly contains raw data or the virtual environment.")
        if any(name.startswith("private_submission/") for name in names):
            raise RuntimeError("Private submission files must not be included in the public delivery archive.")
        if not any(
            name.endswith("docs/CivicSense_AI_Complete_Guide.md") for name in names
        ) or not any(name.endswith("docs/CivicSense_AI_Complete_Guide.pdf") for name in names):
            raise RuntimeError("The unified project guide is missing from the delivery archive.")
        docs_entries = {name for name in names if name.startswith("docs/")}
        required_docs = {
            "docs/CivicSense_AI_Complete_Guide.md",
            "docs/CivicSense_AI_Complete_Guide.pdf",
            "docs/PROJECT_OVERVIEW_TECH_STACK_AND_SOURCES.md",
            "docs/UNIVERSITY_PROJECT_FINAL_REPORT.md",
            "docs/FILE_BY_FILE_CODEBASE_ENCYCLOPEDIA.md",
            "docs/VIVA_DEFENSE_MASTER_GUIDE.md",
            "docs/VIVA_LIVE_DEMO_SCRIPT.md",
            "docs/DATA_DICTIONARY.md",
            "docs/MODEL_CARD.md",
            "docs/CLEANUP_AND_AUDIT_LOG.md",
        }
        if not required_docs.issubset(docs_entries):
            raise RuntimeError(
                f"The delivery archive is missing requested public documentation: "
                f"{sorted(required_docs.difference(docs_entries))}"
            )
        required_reports = {
            "reports/CivicSense_AI_University_Project_Report.html",
            "reports/CivicSense_AI_University_Project_Report.pdf",
        }
        if not required_reports.issubset(names):
            raise RuntimeError("Public university report HTML/PDF is missing from the delivery archive.")
        private_lines = [
            line.strip()
            for line in TEAM_INFO_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip().startswith(tuple(f"{number}." for number in range(1, 10)))
        ]
        private_ids = []
        private_names = []
        for line in private_lines:
            identity = re.search(r"\b\d{9}\b", line)
            if identity is None:
                raise ValueError(f"Team entry is missing its student ID: {line}")
            private_ids.append(identity.group(0))
            private_names.append(
                re.sub(r"\s*[—-]\s*\d{9}\s*$", "", line.split(".", 1)[1].strip())
            )
        for name in names:
            if name.lower().endswith((".pdf", ".html", ".md", ".json", ".ipynb", ".txt")):
                body = archive.read(name)
                if any(identifier.encode("ascii") in body for identifier in private_ids):
                    raise RuntimeError(f"Private student ID leaked into public archive member {name}.")
                if any(
                    private_name.encode("utf-8").lower() in body.lower()
                    for private_name in private_names
                ):
                    raise RuntimeError(f"Private student name leaked into public archive member {name}.")
    return {
        "path": str(ZIP_PATH),
        "size_bytes": ZIP_PATH.stat().st_size,
        "file_count": len(files),
        "integrity": "passed",
        "excluded": ["raw/interim/processed data", ".venv", ".git", ".env", "Python caches"],
    }


def verify_pdf_outputs() -> dict[str, int]:
    private_lines = [
        line.strip()
        for line in TEAM_INFO_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip().startswith(tuple(f"{number}." for number in range(1, 10)))
    ]
    private_ids = []
    private_names = []
    for line in private_lines:
        identity = re.search(r"\b\d{9}\b", line)
        if identity is None:
            raise ValueError(f"Team entry is missing its student ID: {line}")
        private_ids.append(identity.group(0))
        private_names.append(
            re.sub(r"\s*[—-]\s*\d{9}\s*$", "", line.split(".", 1)[1].strip())
        )
    public_paths = [GUIDE_PDF, UNIVERSITY_REPORT_PDF]
    private_path = PRIVATE / "CivicSense_AI_Private_Project_Report.pdf"
    if sorted(path.name for path in SUBMISSION.glob("*.pdf")) != [GUIDE_PDF.name]:
        raise RuntimeError("The documentation directory must contain only the unified public guide PDF.")
    if not GUIDE_MARKDOWN.exists() or not UNIVERSITY_REPORT_MARKDOWN.exists():
        raise FileNotFoundError("The complete guide or public university report source is missing.")
    if not UNIVERSITY_REPORT_HTML.exists() or not private_path.exists():
        raise FileNotFoundError("Expected public PDFs and the private report before validation.")
    for path in (UNIVERSITY_REPORT_MARKDOWN, UNIVERSITY_REPORT_HTML):
        searchable_text = path.read_text(encoding="utf-8").casefold()
        if any(identifier.casefold() in searchable_text for identifier in private_ids):
            raise RuntimeError(f"Private student ID leaked into {path.name}.")
        if any(name.casefold() in searchable_text for name in private_names):
            raise RuntimeError(f"Private student name leaked into {path.name}.")
    page_counts: dict[str, int] = {}
    for path in public_paths + [private_path]:
        contents = path.read_bytes()
        if not contents.startswith(b"%PDF-") or b"%%EOF" not in contents[-2048:]:
            raise RuntimeError(f"PDF header or end marker is invalid: {path.name}")
        pages = len(re.findall(rb"/Type\s*/Page\b", contents))
        if pages < 1:
            raise RuntimeError(f"PDF contains no page objects: {path.name}")
        decoded_streams = []
        for match in re.finditer(rb"stream\r?\n(.*?)endstream", contents, re.DOTALL):
            stream_data = match.group(1).rstrip(b"\r\n")
            try:
                decoded_streams.append(zlib.decompress(stream_data))
            except zlib.error:
                try:
                    ascii85_data = base64.a85decode(stream_data, adobe=True)
                    decoded_streams.append(zlib.decompress(ascii85_data))
                except (binascii.Error, ValueError, zlib.error):
                    continue
        searchable = contents + b"\n" + b"\n".join(decoded_streams)
        if path in public_paths:
            for identifier, name in zip(private_ids, private_names):
                if (
                    identifier.encode("ascii") in searchable
                    or name.encode("utf-8").lower() in searchable.lower()
                ):
                    raise RuntimeError(f"Private student information leaked into {path.name}.")
        else:
            for identifier in private_ids:
                if identifier.encode("ascii") not in searchable:
                    raise RuntimeError(f"Private report is missing a team ID in {path.name}.")
        page_counts[path.name] = pages
    return page_counts


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Raw sample not found at {RAW_PATH}; run ingestion first.")
    if not TEAM_INFO_PATH.exists():
        raise FileNotFoundError(f"Private team information not found at {TEAM_INFO_PATH}.")
    for path in (METADATA_PATH, QUALITY_PATH, EDA_PATH, MODEL_PATH, MODEL_METADATA_PATH, SHAP_PATH):
        if not path.exists():
            raise FileNotFoundError(f"Required evidence is missing: {path}")

    quality_checks = run_quality_checks()
    metadata = load_json(METADATA_PATH)
    quality = load_json(QUALITY_PATH)
    eda = load_json(EDA_PATH)
    metrics = load_json(MODEL_PATH)
    model_metadata = load_json(MODEL_METADATA_PATH)
    shap = load_json(SHAP_PATH)
    raw = pd.read_csv(RAW_PATH, dtype={"unique_key": "string"}, low_memory=False)
    _, _, labeled, _ = build_training_data(raw)
    figures = create_figures(labeled, metrics, shap)

    SUBMISSION.mkdir(parents=True, exist_ok=True)
    build_complete_guide_pdf(GUIDE_MARKDOWN, GUIDE_PDF)
    build_university_report(UNIVERSITY_REPORT_MARKDOWN)

    private_story: list = []
    add_cover(
        private_story,
        "Private Academic Project Report",
        "Private copy containing student team information; do not publish",
        private_copy=True,
    )
    add_public_report(
        private_story,
        metadata,
        model_metadata,
        quality,
        eda,
        metrics,
        shap,
        figures,
        include_cover=False,
    )
    private_path = PRIVATE / "CivicSense_AI_Private_Project_Report.pdf"
    build_pdf(private_path, private_story)

    page_counts = verify_pdf_outputs()
    archive_report = create_delivery_zip()
    delivery = {
        "quality_checks": quality_checks,
        "public_pdfs": [GUIDE_PDF.name],
        "complete_guide_markdown": str(GUIDE_MARKDOWN.relative_to(ROOT)),
        "pdf_page_counts": page_counts,
        "private_report": str(private_path.relative_to(ROOT)),
        "zip": archive_report,
        "figures": len(figures),
    }
    QUALITY_REPORT.write_text(json.dumps(delivery, indent=2), encoding="utf-8")
    print(json.dumps(delivery, indent=2))


if __name__ == "__main__":
    main()
