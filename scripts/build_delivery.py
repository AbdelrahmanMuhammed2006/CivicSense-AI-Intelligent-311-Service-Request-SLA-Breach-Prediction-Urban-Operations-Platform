"""Render the two master reports and build the reproducible project archive."""

from __future__ import annotations

import html
import os
import re
import zipfile
from pathlib import Path

import mistune
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    ListFlowable,
    ListItem,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "reports"
SCREENSHOTS = REPORTS / "ui_screenshots"
ZIP_PATH = ROOT / "CivicSense_AI_Final_Delivery.zip"
REPORT_NAMES = (
    "University_Project_Report",
    "Team_Complete_Master_Guide",
)
SCREENSHOT_NAMES = (
    "01_home_overview.png",
    "02_triage_queue.png",
    "03_ticket_simulator.png",
    "04_analytics_shap.png",
    "05_guide_viva.png",
)
FIGURE_NAMES = (
    "shap_global_importance.png",
    "validation_model_comparison.png",
    "benchmark_rate_by_borough.png",
    "benchmark_rate_by_complaint.png",
)
EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ipynb_checkpoints",
    ".ruff_cache",
    "private_submission",
}


def _inline(nodes: list[dict]) -> str:
    parts: list[str] = []
    for node in nodes:
        kind = node["type"]
        raw = html.escape(node.get("raw", ""))
        children = _inline(node.get("children", []))
        if kind in {"text", "inline_text"}:
            parts.append(raw)
        elif kind == "codespan":
            parts.append(f'<font name="Courier">{raw}</font>')
        elif kind == "strong":
            parts.append(f"<b>{children}</b>")
        elif kind == "emphasis":
            parts.append(f"<i>{children}</i>")
        elif kind == "strikethrough":
            parts.append(f"<strike>{children}</strike>")
        elif kind == "link":
            url = html.escape(node.get("attrs", {}).get("url", ""), quote=True)
            parts.append(f'<link href="{url}" color="#0369a1">{children}</link>')
        elif kind == "image":
            parts.append(children or raw)
        elif kind in {"softbreak", "linebreak"}:
            parts.append("<br/>")
        elif kind == "inline_html":
            parts.append(raw)
        else:
            parts.append(children or raw)
    return "".join(parts)


def _register_fonts() -> dict[str, str]:
    if "CivicSans" in pdfmetrics.getRegisteredFontNames():
        return {
            "regular": "CivicSans",
            "bold": "CivicSans-Bold",
            "italic": "CivicSans-Italic",
            "mono": "CivicMono",
        }
    windows_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    candidates = (
        (
            windows_fonts / "arial.ttf",
            windows_fonts / "arialbd.ttf",
            windows_fonts / "ariali.ttf",
            windows_fonts / "arialbi.ttf",
            windows_fonts / "consola.ttf",
        ),
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
        ),
    )
    for regular, bold, italic, bold_italic, mono in candidates:
        if all(path.is_file() for path in (regular, bold, italic, bold_italic, mono)):
            pdfmetrics.registerFont(TTFont("CivicSans", str(regular)))
            pdfmetrics.registerFont(TTFont("CivicSans-Bold", str(bold)))
            pdfmetrics.registerFont(TTFont("CivicSans-Italic", str(italic)))
            pdfmetrics.registerFont(TTFont("CivicSans-BoldItalic", str(bold_italic)))
            pdfmetrics.registerFont(TTFont("CivicMono", str(mono)))
            pdfmetrics.registerFontFamily(
                "CivicSans",
                normal="CivicSans",
                bold="CivicSans-Bold",
                italic="CivicSans-Italic",
                boldItalic="CivicSans-BoldItalic",
            )
            return {
                "regular": "CivicSans",
                "bold": "CivicSans-Bold",
                "italic": "CivicSans-Italic",
                "mono": "CivicMono",
            }
    return {
        "regular": "Helvetica",
        "bold": "Helvetica-Bold",
        "italic": "Helvetica-Oblique",
        "mono": "Courier",
    }


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    fonts = _register_fonts()
    return {
        "title": ParagraphStyle(
            "CivicTitle",
            parent=base["Title"],
            fontName=fonts["bold"],
            fontSize=23,
            leading=28,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#0b2942"),
            spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "CivicH1",
            parent=base["Heading1"],
            fontName=fonts["bold"],
            fontSize=17,
            leading=21,
            textColor=colors.HexColor("#0b2942"),
            spaceBefore=14,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "CivicH2",
            parent=base["Heading2"],
            fontName=fonts["bold"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#075985"),
            spaceBefore=10,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "CivicH3",
            parent=base["Heading3"],
            fontName=fonts["bold"],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#0f766e"),
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "CivicBody",
            parent=base["BodyText"],
            fontName=fonts["regular"],
            fontSize=9.2,
            leading=13,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "CivicSmall",
            parent=base["BodyText"],
            fontName=fonts["regular"],
            fontSize=7.6,
            leading=10,
        ),
        "code": ParagraphStyle(
            "CivicCode",
            parent=base["Code"],
            fontName=fonts["mono"],
            fontSize=7.2,
            leading=9,
            backColor=colors.HexColor("#f1f5f9"),
            borderPadding=6,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "quote": ParagraphStyle(
            "CivicQuote",
            parent=base["BodyText"],
            fontName=fonts["italic"],
            fontSize=9,
            leading=13,
            leftIndent=12,
            textColor=colors.HexColor("#475569"),
            spaceAfter=7,
        ),
    }


def _resolve_asset(markdown_path: Path, url: str) -> Path:
    local_url = url.split("#", 1)[0].split("?", 1)[0]
    return (markdown_path.parent / local_url).resolve()


def _pdf_blocks(
    blocks: list[dict], markdown_path: Path, styles: dict[str, ParagraphStyle]
) -> list:
    output: list = []
    for block in blocks:
        kind = block["type"]
        children = block.get("children", [])
        if kind == "heading":
            level = block.get("attrs", {}).get("level", 2)
            style = styles["title"] if level == 1 else styles["h2" if level == 2 else "h3"]
            output.append(Paragraph(_inline(children), style))
        elif kind in {"paragraph", "block_text"}:
            if len(children) == 1 and children[0]["type"] == "image":
                image_node = children[0]
                url = image_node.get("attrs", {}).get("url", "")
                image_path = _resolve_asset(markdown_path, url)
                if image_path.is_file():
                    picture = Image(str(image_path))
                    picture._restrictSize(6.7 * inch, 4.7 * inch)
                    picture.hAlign = "CENTER"
                    output.extend([picture, Spacer(1, 7)])
                else:
                    output.append(
                        Paragraph(
                            f"[Image unavailable: {html.escape(url)}]",
                            styles["small"],
                        )
                    )
            else:
                output.append(Paragraph(_inline(children), styles["body"]))
        elif kind == "list":
            items = []
            for item in children:
                item_content = []
                for child in item.get("children", []):
                    if child["type"] in {"paragraph", "block_text"}:
                        item_content.append(Paragraph(_inline(child.get("children", [])), styles["body"]))
                    elif child["type"] == "list":
                        item_content.extend(_pdf_blocks([child], markdown_path, styles))
                items.append(ListItem(item_content or [Paragraph("", styles["body"])]))
            output.append(
                ListFlowable(
                    items,
                    bulletType="1" if block.get("attrs", {}).get("ordered") else "bullet",
                    leftIndent=16,
                    bulletFontName="Helvetica",
                    bulletFontSize=8,
                )
            )
            output.append(Spacer(1, 4))
        elif kind == "block_code":
            output.append(Preformatted(block.get("raw", "").rstrip(), styles["code"]))
        elif kind == "block_quote":
            for item in _pdf_blocks(children, markdown_path, styles):
                if isinstance(item, Paragraph):
                    item.style = styles["quote"]
                output.append(item)
        elif kind == "table":
            rows = []
            for section in children:
                row_nodes = (
                    [section]
                    if section["type"] == "table_head"
                    else section.get("children", [])
                )
                for row in row_nodes:
                    rows.append(
                        [
                            Paragraph(_inline(cell.get("children", [])), styles["small"])
                            for cell in row.get("children", [])
                        ]
                    )
            if rows:
                table = Table(
                    rows,
                    colWidths=[7.2 * inch / len(rows[0])] * len(rows[0]),
                    repeatRows=1,
                    hAlign="LEFT",
                )
                table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0b2942")),
                            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 5),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                output.extend([table, Spacer(1, 8)])
        elif kind == "thematic_break":
            output.append(Spacer(1, 8))
    return output


def _render_pdf(markdown_path: Path, destination: Path) -> None:
    parser = mistune.create_markdown(renderer="ast", plugins=["table"])
    blocks = parser(markdown_path.read_text(encoding="utf-8"))
    document = SimpleDocTemplate(
        str(destination),
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.62 * inch,
        bottomMargin=0.62 * inch,
        title=markdown_path.stem.replace("_", " "),
        author="CivicSense AI project team",
    )
    document.build(
        _pdf_blocks(blocks, markdown_path, _styles()),
        onFirstPage=_page_number,
        onLaterPages=_page_number,
    )


def _page_number(canvas, document) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#cbd5e1"))
    canvas.line(0.65 * inch, 0.48 * inch, 7.85 * inch, 0.48 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(0.65 * inch, 0.31 * inch, "CivicSense AI · Research prototype")
    canvas.drawRightString(7.85 * inch, 0.31 * inch, f"Page {document.page}")
    canvas.restoreState()


def _render_html(markdown_path: Path, destination: Path) -> None:
    renderer = mistune.create_markdown(plugins=["table", "task_lists"])
    body = renderer(markdown_path.read_text(encoding="utf-8"))
    body = re.sub(
        r'src="\.\./reports/',
        'src="',
        body,
    )
    body = re.sub(r'href="\.\./reports/', 'href="', body)
    title = html.escape(markdown_path.stem.replace("_", " "))
    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
@page {{ size: letter; margin: 0.65in; }}
:root {{ color-scheme: light; font-family: Inter, "Segoe UI", Arial, sans-serif; color: #172033; background: #f8fafc; }}
body {{ max-width: 1050px; margin: 2rem auto; padding: 2.5rem; background: white; border: 1px solid #dbe5ef; border-radius: 14px; line-height: 1.65; }}
h1, h2, h3 {{ color: #0b2942; line-height: 1.25; }}
h1 {{ font-size: 2rem; border-bottom: 3px solid #38bdf8; padding-bottom: .65rem; }}
h2 {{ font-size: 1.45rem; margin-top: 2rem; }}
h3 {{ font-size: 1.12rem; margin-top: 1.5rem; }}
a {{ color: #0369a1; }}
img {{ display: block; max-width: 100%; max-height: 680px; height: auto; margin: 1rem auto; object-fit: contain; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: .93rem; }}
th, td {{ border: 1px solid #cbd5e1; padding: .55rem .65rem; text-align: left; vertical-align: top; }}
th {{ background: #e0f2fe; color: #0b2942; }}
blockquote {{ border-left: 4px solid #38bdf8; padding: .2rem 1rem; margin-left: 0; color: #475569; }}
code {{ background: #f1f5f9; padding: .12rem .28rem; border-radius: 4px; }}
pre {{ overflow-wrap: anywhere; white-space: pre-wrap; background: #f1f5f9; padding: 1rem; border-radius: 8px; }}
@media print {{ body {{ max-width: none; margin: 0; padding: 0; border: 0; border-radius: 0; }} }}
</style>
</head>
<body>
<main>{body}</main>
</body>
</html>"""
    destination.write_text(document, encoding="utf-8")


def _excluded(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if any(part in EXCLUDED_DIRS for part in relative.parts):
        return True
    if path == ZIP_PATH or path.name.endswith(".log"):
        return True
    if path.name == "secrets.toml":
        return True
    return path.name.startswith(".env") and path.name != ".env.example"


def _build_zip() -> int:
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    count = 0
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for current, directories, filenames in os.walk(ROOT):
            current_path = Path(current)
            directories[:] = sorted(
                name for name in directories if name not in EXCLUDED_DIRS
            )
            for filename in sorted(filenames):
                path = current_path / filename
                if not _excluded(path):
                    archive.write(path, path.relative_to(ROOT).as_posix())
                    count += 1
    with zipfile.ZipFile(ZIP_PATH) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("The delivery archive failed its CRC integrity check.")
        members = set(archive.namelist())
        required = {
            "app.py",
            "README.md",
            "requirements.txt",
            "pyproject.toml",
            "run_app.bat",
            "run_app.sh",
            "Makefile",
            "assets/command_center.css",
            ".streamlit/config.toml",
            "data/raw/nyc_311_sample.csv",
            "data/raw/nyc_311_sample.metadata.json",
            "models/civicsense_pipeline.joblib",
            "notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb",
        }
        required.update(f"reports/generated/pdf_figures/{name}" for name in FIGURE_NAMES)
        for name in REPORT_NAMES:
            required.update(
                {
                    f"docs/{name}.md",
                    f"reports/{name}.html",
                    f"reports/{name}.pdf",
                }
            )
        required.update(f"reports/ui_screenshots/{name}" for name in SCREENSHOT_NAMES)
        missing = sorted(required - members)
        if missing:
            raise FileNotFoundError(f"Delivery archive is missing required files: {missing}")
        if any(name.startswith("private_submission/") for name in members):
            raise RuntimeError("Private submission files must not be included in the archive.")
    return count


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    for screenshot in SCREENSHOT_NAMES:
        path = SCREENSHOTS / screenshot
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"Required UI screenshot is missing or empty: {path}")
    for name in REPORT_NAMES:
        markdown_path = DOCS / f"{name}.md"
        if not markdown_path.is_file():
            raise FileNotFoundError(f"Master report source is missing: {markdown_path}")
        _render_html(markdown_path, REPORTS / f"{name}.html")
        _render_pdf(markdown_path, REPORTS / f"{name}.pdf")
    count = _build_zip()
    print(f"Rendered {len(REPORT_NAMES)} master reports and packaged {count} files.")
    print(f"Delivery archive: {ZIP_PATH}")


if __name__ == "__main__":
    main()
