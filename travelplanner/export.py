"""Markdown to PDF export for travel plans."""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import WrapMode
from fpdf.fonts import FontFace
from markdown_it import MarkdownIt
from markdown_it.token import Token

from .config import PROJECT_ROOT

FONTS_DIR = PROJECT_ROOT / "assets" / "fonts"
FONT_FAMILY = "DejaVu"
BODY_SIZE = 10.5
BODY_LINE_HEIGHT = 6
PAGE_MARGIN = 18
HEADING_SIZES = {1: 20, 2: 15, 3: 13, 4: 11.5, 5: 11, 6: 10.5}
TABLE_HEADING_STYLE = FontFace(emphasis="BOLD", fill_color=(232, 236, 242))


class _PlanPdf(FPDF):
    """A4 plan document with page-number footers."""

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font(FONT_FAMILY, "", 8)
        self.set_text_color(110, 110, 110)
        self.cell(
            0,
            6,
            f"Page {self.page_no()} of {{nb}}",
            align="C",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        self.set_text_color(0, 0, 0)


def _new_pdf() -> FPDF:
    pdf = _PlanPdf(format="A4")
    pdf.set_auto_page_break(auto=True, margin=PAGE_MARGIN)
    pdf.set_margins(left=PAGE_MARGIN, top=PAGE_MARGIN, right=PAGE_MARGIN)
    regular = str(FONTS_DIR / "DejaVuSans.ttf")
    bold = str(FONTS_DIR / "DejaVuSans-Bold.ttf")
    pdf.add_font(FONT_FAMILY, "", regular)
    pdf.add_font(FONT_FAMILY, "B", bold)
    # Italic faces map to the regular/bold files: the plan only needs one weight.
    pdf.add_font(FONT_FAMILY, "I", regular)
    pdf.add_font(FONT_FAMILY, "BI", bold)
    pdf.set_font(FONT_FAMILY, size=BODY_SIZE)
    pdf.set_title("Travel plan")
    pdf.add_page()
    pdf.alias_nb_pages()
    return pdf


def _inline_text(token: Token) -> str:
    """Rebuild inline markdown that fpdf2's markdown mode understands."""
    parts: list[str] = []
    for child in token.children or []:
        if child.type == "text":
            parts.append(child.content)
        elif child.type in {"softbreak", "hardbreak"}:
            parts.append("\n")
        elif child.type == "code_inline":
            parts.append(child.content)
        elif child.type == "strong_open":
            parts.append("**")
        elif child.type == "strong_close":
            parts.append("**")
        elif child.type == "em_open":
            parts.append("__")
        elif child.type == "em_close":
            parts.append("__")
    return "".join(parts)


def _table_rows(tokens: list[Token]) -> tuple[list[list[tuple[str, str | None]]], int]:
    """Extract cell text, alignment, and heading-row count from a table block."""
    rows: list[list[tuple[str, str | None]]] = []
    row: list[tuple[str, str | None]] = []
    cell_parts: list[str] | None = None
    cell_align: str | None = None
    heading_rows = 0
    in_heading = False

    for token in tokens:
        if token.type == "thead_open":
            in_heading = True
        elif token.type == "thead_close":
            in_heading = False
        elif token.type == "tr_open":
            row = []
        elif token.type in {"th_open", "td_open"}:
            cell_parts = []
            style = (token.attrs or {}).get("style", "")
            cell_align = "RIGHT" if "right" in style else ("CENTER" if "center" in style else None)
        elif token.type == "inline" and cell_parts is not None:
            cell_parts.append(_inline_text(token))
        elif token.type in {"th_close", "td_close"}:
            row.append(("".join(cell_parts or []), cell_align))
            cell_parts = None
        elif token.type == "tr_close" and row:
            rows.append(row)
            if in_heading:
                heading_rows += 1

    return rows, heading_rows


def _render_table(pdf: FPDF, tokens: list[Token]) -> None:
    rows, heading_rows = _table_rows(tokens)
    if not rows:
        return

    pdf.set_font(FONT_FAMILY, "", BODY_SIZE)
    pdf.ln(1)
    with pdf.table(
        headings_style=TABLE_HEADING_STYLE,
        first_row_as_headings=heading_rows > 0,
        num_heading_rows=max(heading_rows, 1),
        line_height=BODY_LINE_HEIGHT,
        markdown=True,
        text_align="LEFT",
        v_align="TOP",
        wrapmode=WrapMode.WORD,
    ) as table:
        for row_data in rows:
            table_row = table.row()
            for text, align in row_data:
                table_row.cell(text or " ", align=align)
    pdf.set_font(FONT_FAMILY, "", BODY_SIZE)
    pdf.ln(2)


def markdown_to_pdf(markdown: str) -> bytes:
    """Render a plan export sheet as a PDF document."""
    pdf = _new_pdf()
    tokens = MarkdownIt("commonmark", {"html": False}).enable("table").parse(markdown)
    lists: list[dict[str, int | bool]] = []
    marker: str | None = None
    quote_depth = 0
    index = 0

    while index < len(tokens):
        token = tokens[index]

        if token.type == "table_open":
            close = next(
                (
                    offset
                    for offset in range(index, len(tokens))
                    if tokens[offset].type == "table_close"
                ),
                len(tokens) - 1,
            )
            _render_table(pdf, tokens[index : close + 1])
            index = close + 1
            continue

        if token.type == "heading_open":
            level = int(token.tag[1])
            pdf.ln(2)
            pdf.set_font(FONT_FAMILY, "B", HEADING_SIZES.get(level, 11))
        elif token.type == "bullet_list_open":
            lists.append({"ordered": False, "next": 1})
        elif token.type == "ordered_list_open":
            lists.append({"ordered": True, "next": int((token.attrs or {}).get("start", 1))})
        elif token.type in {"bullet_list_close", "ordered_list_close"}:
            if lists:
                lists.pop()
            pdf.ln(2)
        elif token.type == "list_item_open":
            current = lists[-1] if lists else {"ordered": False, "next": 1}
            marker = f"{current['next']}." if current["ordered"] else "•"
            current["next"] = int(current["next"]) + 1
            indent = PAGE_MARGIN + 5 * max(len(lists), 1)
            pdf.set_font(FONT_FAMILY, "", BODY_SIZE)
            pdf.set_left_margin(indent)
            pdf.set_x(indent)
            pdf.cell(pdf.get_string_width(marker + " ") + 1, BODY_LINE_HEIGHT, marker)
        elif token.type == "paragraph_open":
            pdf.set_font(FONT_FAMILY, "", BODY_SIZE)
        elif token.type in {"fence", "code_block"}:
            code = token.content.replace("\t", "    ").rstrip("\n")
            if code:
                pdf.ln(1)
                pdf.set_font("Courier", "", 9)
                pdf.set_fill_color(243, 244, 246)
                pdf.multi_cell(
                    0,
                    4.8,
                    code,
                    fill=True,
                    align="L",
                    wrapmode=WrapMode.CHAR,
                    new_x="LMARGIN",
                    new_y="NEXT",
                )
                pdf.set_fill_color(255, 255, 255)
                pdf.set_font(FONT_FAMILY, "", BODY_SIZE)
                pdf.ln(2)
        elif token.type == "hr":
            pdf.ln(2)
            rule_y = pdf.get_y()
            pdf.set_draw_color(200, 200, 200)
            pdf.line(PAGE_MARGIN, rule_y, pdf.w - PAGE_MARGIN, rule_y)
            pdf.set_draw_color(0, 0, 0)
            pdf.ln(4)
        elif token.type == "blockquote_open":
            quote_depth += 1
            indent = PAGE_MARGIN + 6 * quote_depth
            pdf.set_left_margin(indent)
            pdf.set_x(indent)
            pdf.set_text_color(80, 80, 80)
        elif token.type == "blockquote_close":
            quote_depth = max(quote_depth - 1, 0)
            pdf.set_left_margin(PAGE_MARGIN + 6 * quote_depth)
            pdf.set_x(pdf.l_margin)
            pdf.set_text_color(0, 0, 0)
            pdf.ln(2)
        elif token.type == "inline":
            pdf.multi_cell(
                0,
                BODY_LINE_HEIGHT,
                _inline_text(token),
                markdown=True,
                align="L",
                new_x="LMARGIN",
                new_y="NEXT",
            )
        elif token.type == "list_item_close":
            marker = None
            pdf.set_left_margin(PAGE_MARGIN)
            pdf.set_x(PAGE_MARGIN)
        elif token.type in {"heading_close", "paragraph_close"}:
            pdf.ln(2)

        index += 1

    return bytes(pdf.output())
