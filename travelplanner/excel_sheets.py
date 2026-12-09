"""Start, overview, itinerary, and budget sheet builders."""

from __future__ import annotations

import re
from collections.abc import Sequence

from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from .excel_theme import (
    BLUE,
    BODY_FONT,
    GREEN,
    HEADER_FONT,
    NAVY,
    NAVY_FILL,
    ORANGE,
    SECTION_FONT,
    YELLOW,
    add_list_validation,
    add_status_highlighting,
    add_table,
    clean_text,
    row_height,
    set_widths,
    setup_sheet,
    write_empty_note,
    write_headers,
    write_link,
    write_number,
    write_text,
)
from .schemas import WorkbookBudgetItem, WorkbookPlan

_START_INSTRUCTIONS = [
    "Start with the Overview sheet and replace any sample or estimated values.",
    "Use Daily Itinerary as your live schedule; confirm times and opening hours.",
    "Track estimates against actual spending in Budget; currencies stay separate.",
    "Record flights, hotels, tickets, and restaurant reservations in Bookings.",
    "Compare accommodation choices in Stay Options before committing.",
    "Use Transport & Places for addresses, routes, and map links.",
    "Tick off preparation items in Checklist before departure.",
]

_SUMMARY_BUDGET_CATEGORIES = {"subtotal", "total", "grand total", "summary"}
_CURRENCY_CODE = re.compile(r"[A-Z]{3}")


def _is_summary_budget_row(item: WorkbookBudgetItem) -> bool:
    """True for derived subtotal/total rows that would double-count in the summary."""
    category = " ".join(str(item.category or "").split()).lower()
    return category in _SUMMARY_BUDGET_CATEGORIES


def _write_start_instructions(ws: Worksheet) -> int:
    row = 4
    ws.cell(row, 1, "How to use this workbook").font = SECTION_FONT
    row += 1
    for number, text in enumerate(_START_INSTRUCTIONS, start=1):
        ws.cell(row, 1, number).font = Font(name="Aptos", size=12, bold=True, color=NAVY)
        write_text(ws, row, 2, text)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=8)
        ws.row_dimensions[row].height = 30
        row += 1
    return row


def _write_start_notes(ws: Worksheet, data: WorkbookPlan, row: int) -> int:
    ws.cell(row, 1, "Important notes").font = SECTION_FONT
    row += 1
    notes = [
        "This workbook was generated from your itinerary. Prices, times, and availability "
        "are planning estimates, not live quotes.",
        "Confirm opening hours, ticket rules, room capacity, and fares before booking.",
        "Yellow cells are editable; blank booking, actual-spend, and confirmation fields "
        "are for you to fill in.",
    ]
    if data.overview.notes:
        notes.append(clean_text(data.overview.notes))
    for text in notes:
        write_text(ws, row, 1, f"• {text}")
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        ws.row_dimensions[row].height = row_height(text, width=120, base=22, maximum=60)
        row += 1
    return row


def _write_color_key(ws: Worksheet, row: int) -> None:
    ws.cell(row, 1, "Suggested color key").font = SECTION_FONT
    row += 1
    legend = [
        ("Editable / fill in", YELLOW),
        ("Confirmed / complete", GREEN),
        ("Needs verification", ORANGE),
        ("Reference / guidance", BLUE),
    ]
    for label, color in legend:
        cell = ws.cell(row, 1, label)
        cell.font = Font(name="Aptos", size=10, bold=True)
        cell.fill = PatternFill("solid", fgColor=color)
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
        row += 1


def fill_start_here(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "TRAVEL PLANNER | EXCEL WORKBOOK",
        "An editable master copy generated from your itinerary.",
        8,
    )
    row = _write_start_instructions(ws)
    row = _write_start_notes(ws, data, row + 1)
    _write_color_key(ws, row + 1)
    set_widths(ws, [24, 18, 18, 18, 18, 18, 18, 18])


def _write_overview_fields(ws: Worksheet, data: WorkbookPlan) -> None:
    overview = data.overview
    fields = [
        ("Destination", overview.destination),
        ("Trip length", overview.trip_length),
        ("Travel dates", overview.travel_dates),
        ("Travel group", overview.group),
        ("Accommodation base", overview.base_area),
        ("Hotel name", overview.hotel_name),
        ("Hotel address", overview.hotel_address),
        ("Notes", overview.notes),
    ]
    for col, header in ((1, "Field"), (2, "Trip details")):
        cell = ws.cell(4, col, header)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(vertical="center")
    for offset, (label, value) in enumerate(fields):
        row = 5 + offset
        ws.cell(row, 1, label).font = Font(name="Aptos", size=10, bold=True, color=NAVY)
        write_text(ws, row, 2, value, fill=YELLOW)
        ws.row_dimensions[row].height = row_height(value, width=45, base=18, maximum=60)


def _write_overview_metrics(ws: Worksheet) -> None:
    for col, header in ((4, "At-a-glance"), (5, "Value")):
        cell = ws.cell(4, col, header)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(vertical="center")

    metrics = [
        ("Planned itinerary items", "=COUNTA('Daily Itinerary'!D5:D200)"),
        (
            "Bookings to confirm",
            '=COUNTIF(Bookings!G5:G200,"To book")+COUNTIF(Bookings!G5:G200,"Pending")'
            '+COUNTIF(Bookings!G5:G200,"To verify")',
        ),
        ("Checklist items remaining", '=COUNTIF(Checklist!C5:C200,"No")'),
        ("Budget line items", "=COUNTA(Budget!A5:A200)"),
        ("Source links", "=COUNTA(Sources!A5:A200)"),
    ]
    for offset, (label, formula) in enumerate(metrics):
        row = 5 + offset
        ws.cell(row, 4, label).font = Font(name="Aptos", size=10, bold=True, color=NAVY)
        write_number(ws, row, 5, None)
        ws.cell(row, 5).value = formula
        ws.cell(row, 5).number_format = "#,##0"
        ws.cell(row, 5).alignment = Alignment(vertical="center")


def fill_overview(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "TRIP OVERVIEW",
        "Quick-reference trip details. Replace estimates with your confirmed information.",
        5,
    )
    _write_overview_fields(ws, data)
    _write_overview_metrics(ws)
    set_widths(ws, [25, 48, 4, 29, 18])
    ws.freeze_panes = "A5"


def fill_daily_itinerary(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "DAILY ITINERARY",
        "Live schedule. Confirm times, routes, and opening hours before each day.",
        11,
    )
    headers = [
        "Day",
        "Area",
        "Time block",
        "Planned activity",
        "Address / meeting point",
        "Transport / route",
        "Booking needed?",
        "Status",
        "Estimated cost",
        "Notes / Plan B",
        "Map / official link",
    ]
    write_headers(ws, headers)
    activities = data.activities
    if not activities:
        write_empty_note(ws, 11, "No itinerary items were extracted from this plan.")
    else:
        for offset, item in enumerate(activities):
            row = 5 + offset
            write_number(ws, row, 1, item.day, number_format="0")
            write_text(ws, row, 2, item.area)
            write_text(ws, row, 3, item.time_block)
            write_text(ws, row, 4, item.activity)
            write_text(ws, row, 5, item.address, fill=YELLOW)
            write_text(ws, row, 6, item.transport, fill=YELLOW)
            write_text(ws, row, 7, item.booking_needed, fill=YELLOW)
            write_text(ws, row, 8, item.status, fill=YELLOW)
            write_text(ws, row, 9, item.estimated_cost, fill=YELLOW)
            write_text(ws, row, 10, item.notes, fill=YELLOW)
            write_link(ws, row, 11, item.link)
            ws.row_dimensions[row].height = row_height(
                item.activity, item.notes, item.transport, width=38, base=40, maximum=96
            )
        add_table(ws, 4 + len(activities), 11, "DailyPlanTable")

    add_list_validation(ws, '"Yes,No,Maybe"', "G5:G200")
    add_list_validation(ws, '"Planned,To verify,Booked,Done,Skipped"', "H5:H200")
    add_status_highlighting(ws, "H5:H200")
    set_widths(ws, [9, 18, 19, 44, 33, 31, 16, 16, 16, 44, 38])
    ws.freeze_panes = "A5"


def _write_budget_rows(ws: Worksheet, items: Sequence[WorkbookBudgetItem]) -> int:
    if not items:
        write_empty_note(ws, 9, "No budget lines were extracted from this plan.", start_col=2)
        return 4
    for offset, item in enumerate(items):
        row = 5 + offset
        write_text(ws, row, 1, item.category)
        write_text(ws, row, 2, item.item)
        write_text(ws, row, 3, item.currency)
        write_number(ws, row, 4, item.estimated_low)
        high = item.estimated_high if item.estimated_high is not None else item.estimated_low
        write_number(ws, row, 5, high)
        write_number(ws, row, 6, item.actual, fill=YELLOW)
        write_text(ws, row, 7, item.paid_by, fill=YELLOW)
        write_text(ws, row, 8, item.payment_status, fill=YELLOW)
        write_text(ws, row, 9, item.notes)
        ws.row_dimensions[row].height = row_height(
            item.notes, item.item, width=48, base=30, maximum=96
        )
    add_table(ws, 4 + len(items), 9, "BudgetTable")
    return 4 + len(items)


def _write_budget_summary(ws: Worksheet, items: Sequence[WorkbookBudgetItem]) -> None:
    # Keep the summary outside A:I so the SUMIF criteria/sum ranges never
    # include the summary formulas themselves (a self-reference would error).
    band = ws.cell(4, 11, "Currency summary")
    band.font = HEADER_FONT
    band.fill = NAVY_FILL
    ws.merge_cells(start_row=4, start_column=11, end_row=4, end_column=14)

    summary_headers = [
        "Currency",
        "Estimated low total",
        "Estimated high total",
        "Actual total",
    ]
    for col, header in enumerate(summary_headers, start=11):
        cell = ws.cell(5, col, header)
        cell.font = HEADER_FONT
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")

    present = {
        item.currency.strip().upper()
        for item in items
        if _CURRENCY_CODE.fullmatch(item.currency.strip().upper())
    }
    currencies = ["JPY", "USD"] + sorted(present - {"JPY", "USD"})
    for offset, currency in enumerate(currencies):
        row = 6 + offset
        ws.cell(row, 11, currency).font = Font(name="Aptos", size=10, bold=True, color=NAVY)
        for col, source in ((12, "D"), (13, "E"), (14, "F")):
            cell = ws.cell(row, col)
            cell.value = f'=SUMIF($C$5:$C$200,"{currency}",${source}$5:${source}$200)'
            cell.number_format = "#,##0.00"
            cell.font = BODY_FONT


def fill_budget(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "TRIP BUDGET",
        "Keep currencies separate. Estimates are planning figures, not live quotes.",
        9,
    )
    headers = [
        "Category",
        "Item / basis",
        "Currency",
        "Estimated low",
        "Estimated high",
        "Actual",
        "Paid by",
        "Payment status",
        "Notes",
    ]
    write_headers(ws, headers)
    items = [item for item in data.budget if not _is_summary_budget_row(item)]
    _write_budget_rows(ws, items)
    _write_budget_summary(ws, items)
    add_list_validation(
        ws,
        '"Not paid,Partially paid,Paid,To verify,Not applicable,Not booked"',
        "H5:H200",
    )
    set_widths(ws, [20, 34, 12, 16, 16, 14, 18, 18, 52, 3, 14, 18, 18, 14])
    ws.freeze_panes = "A5"
