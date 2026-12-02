"""Markdown brief to a small PDF. No network, no extra system packages."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

_REGULAR = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
)
_BOLD = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
)


def build_pdf(markdown: str) -> bytes:
    pdf = FPDF(format="A4")
    pdf.compress = False
    pdf.set_auto_page_break(auto=True, margin=16)
    regular, bold = _fonts()
    if regular:
        pdf.add_font("Desk", "", regular)
        pdf.add_font("Desk", "B", bold or regular)
        family = "Desk"
    else:
        family = "Helvetica"
        markdown = _ascii(markdown)
    pdf.add_page()
    pdf.set_fill_color(143, 77, 50)
    pdf.set_text_color(255, 250, 246)
    # Core font so the banner is stored as literal text, not glyph indexes.
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 8, "SYNTHETIC DEMO DATA", fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_text_color(28, 25, 21)
    for kind, text in _blocks(markdown):
        pdf.set_x(pdf.l_margin)
        if kind == "h1":
            pdf.set_font(family, "B", 16)
            pdf.multi_cell(0, 8, text)
            pdf.ln(1)
        elif kind == "h2":
            pdf.ln(1)
            pdf.set_x(pdf.l_margin)
            pdf.set_font(family, "B", 12)
            pdf.multi_cell(0, 7, text)
        elif kind == "bullet":
            pdf.set_font(family, "", 10)
            pdf.multi_cell(0, 5.5, f"- {text}")
        elif kind == "table":
            _table(pdf, family, text)
        else:
            pdf.set_font(family, "B" if kind == "bold" else "", 10)
            pdf.multi_cell(0, 5.5, text)
            pdf.ln(0.8)
    out = pdf.output()
    return bytes(out)


def _fonts() -> tuple[str | None, str | None]:
    regular = next((path for path in _REGULAR if Path(path).exists()), None)
    bold = next((path for path in _BOLD if Path(path).exists()), None)
    return regular, bold


def _ascii(text: str) -> str:
    return (
        text.replace("—", "-")
        .replace("–", "-")
        .replace("→", "->")
        .replace("·", "|")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
    )


def _blocks(markdown: str) -> list[tuple[str, object]]:
    blocks: list[tuple[str, object]] = []
    table: list[list[str]] = []

    def flush_table() -> None:
        nonlocal table
        if table:
            blocks.append(("table", table))
            table = []

    for raw in markdown.splitlines():
        line = raw.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if all(set(cell) <= set("-: ") and cell for cell in cells):
                continue
            table.append(cells)
            continue
        flush_table()
        if not line:
            continue
        if line.startswith("# "):
            blocks.append(("h1", _inline(line[2:])))
        elif line.startswith("## "):
            blocks.append(("h2", _inline(line[3:])))
        elif line.startswith("- "):
            blocks.append(("bullet", _inline(line[2:])))
        elif line.startswith("**") and line.endswith("**"):
            blocks.append(("bold", _inline(line)))
        else:
            blocks.append(("p", _inline(line)))
    flush_table()
    return blocks


def _inline(text: str) -> str:
    return text.replace("**", "")


def _table(pdf: FPDF, family: str, rows: list[list[str]]) -> None:
    """Render a markdown table as wrapped lines so narrow columns cannot overflow."""
    for index, row in enumerate(rows):
        pdf.set_x(pdf.l_margin)
        pdf.set_font(family, "B" if index == 0 else "", 9)
        line = " | ".join(" ".join(cell.split()) for cell in row)
        pdf.multi_cell(0, 5, line)
    pdf.ln(1)
