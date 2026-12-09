"""Shared styling and low-level cell helpers for the Excel workbook."""

from __future__ import annotations

import re
from collections.abc import Sequence

from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.worksheet import Worksheet

# Theme shared with the PDF export's navy/blue travel-journal palette.
NAVY = "17365D"
WHITE = "FFFFFF"
YELLOW = "FFF2CC"
GREEN = "E2F0D9"
ORANGE = "FCE4D6"
BLUE = "D9EAF7"
GRAY = "E7E6E6"

TITLE_FONT = Font(name="Aptos Display", size=18, bold=True, color=WHITE)
SUBTITLE_FONT = Font(name="Aptos", size=10, italic=True, color="666666")
HEADER_FONT = Font(name="Aptos", size=10, bold=True, color=WHITE)
BODY_FONT = Font(name="Aptos", size=10)
SECTION_FONT = Font(name="Aptos", size=14, bold=True, color=NAVY)
LINK_FONT = Font(name="Aptos", size=10, color="0563C1", underline="single")
WRAP_TOP = Alignment(wrap_text=True, vertical="top")

NAVY_FILL = PatternFill("solid", fgColor=NAVY)
YELLOW_FILL = PatternFill("solid", fgColor=YELLOW)
GREEN_FILL = PatternFill("solid", fgColor=GREEN)
ORANGE_FILL = PatternFill("solid", fgColor=ORANGE)

MAX_CELL_LENGTH = 32_767
_ILLEGAL_CHARACTERS = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")


def clean_text(value: object) -> str:
    """Normalize line endings, strip XML-illegal controls, and cap cell length."""
    text = "" if value is None else str(value)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _ILLEGAL_CHARACTERS.sub("", text)
    return text[:MAX_CELL_LENGTH]


def row_height(
    *texts: object,
    width: int = 50,
    base: int = 30,
    line: int = 13,
    maximum: int = 96,
) -> int:
    """Estimate a wrapped-text row height for a fixed column width."""
    longest = max((len(clean_text(text)) for text in texts), default=0)
    lines = max(1, (longest + width - 1) // width)
    return min(maximum, base + line * (lines - 1))


def write_text(ws: Worksheet, row: int, col: int, value: object, fill: str = "") -> None:
    cell = ws.cell(row, col)
    cell.value = clean_text(value)
    # Force text so a value such as "=SUM(...)" can never become a formula.
    cell.data_type = "s"
    cell.font = BODY_FONT
    cell.alignment = WRAP_TOP
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)


def write_number(
    ws: Worksheet,
    row: int,
    col: int,
    value: float | int | None,
    number_format: str = "#,##0.00",
    fill: str = "",
) -> None:
    cell = ws.cell(row, col)
    if value is not None:
        cell.value = value
        cell.number_format = number_format
    cell.font = BODY_FONT
    cell.alignment = Alignment(vertical="top")
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)


def write_link(ws: Worksheet, row: int, col: int, value: object) -> None:
    write_text(ws, row, col, value, fill=YELLOW)
    cell = ws.cell(row, col)
    url = str(value or "").strip()
    if url.startswith(("http://", "https://")):
        cell.hyperlink = url
        cell.font = LINK_FONT


def setup_sheet(ws: Worksheet, title: str, subtitle: str, last_col: int) -> None:
    ws.sheet_view.showGridLines = False
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws["A1"].fill = NAVY_FILL
    ws["A1"].alignment = Alignment(vertical="center")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    ws.row_dimensions[1].height = 32

    ws["A2"] = subtitle
    ws["A2"].font = SUBTITLE_FONT
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    ws.row_dimensions[2].height = 23


def write_headers(ws: Worksheet, headers: Sequence[str]) -> None:
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(4, col, header)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.border = Border(bottom=Side(style="medium", color=WHITE))
    ws.row_dimensions[4].height = 30


def add_table(ws: Worksheet, last_row: int, last_col: int, name: str) -> None:
    if last_row < 5:
        return
    ref = f"A4:{get_column_letter(last_col)}{last_row}"
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(table)


def add_list_validation(ws: Worksheet, formula: str, cell_range: str) -> None:
    validation = DataValidation(type="list", formula1=formula, allow_blank=True)
    ws.add_data_validation(validation)
    validation.add(cell_range)


def set_widths(ws: Worksheet, widths: Sequence[int]) -> None:
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width


def write_empty_note(ws: Worksheet, last_col: int, text: str, start_col: int = 1) -> None:
    cell = ws.cell(5, start_col, text)
    cell.font = SUBTITLE_FONT
    cell.alignment = Alignment(wrap_text=True, vertical="center")
    if last_col > start_col:
        ws.merge_cells(start_row=5, start_column=start_col, end_row=5, end_column=last_col)
    ws.row_dimensions[5].height = 30


def add_status_highlighting(ws: Worksheet, cell_range: str) -> None:
    first_cell = cell_range.split(":")[0]
    column = re.match(r"[A-Z]+", first_cell)
    row = re.search(r"\d+", first_cell)
    if not column or not row:
        return
    anchor = f"${column.group(0)}{row.group(0)}"
    ws.conditional_formatting.add(
        cell_range,
        FormulaRule(formula=[f'{anchor}="Done"'], fill=GREEN_FILL),
    )
    ws.conditional_formatting.add(
        cell_range,
        FormulaRule(formula=[f'{anchor}="To verify"'], fill=ORANGE_FILL),
    )
    ws.conditional_formatting.add(
        cell_range,
        FormulaRule(formula=[f'{anchor}="Skipped"'], fill=PatternFill("solid", fgColor=GRAY)),
    )


def finish_sheet(ws: Worksheet) -> None:
    ws.sheet_view.zoomScale = 85
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins.left = 0.25
    ws.page_margins.right = 0.25
    ws.page_margins.top = 0.5
    ws.page_margins.bottom = 0.5
