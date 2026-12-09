"""Bookings, stay, transport, checklist, and source sheet builders."""

from __future__ import annotations

from collections.abc import Sequence

from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.worksheet import Worksheet

from .excel_theme import (
    GREEN_FILL,
    YELLOW,
    add_list_validation,
    add_table,
    row_height,
    set_widths,
    setup_sheet,
    write_empty_note,
    write_headers,
    write_link,
    write_number,
    write_text,
)
from .schemas import WorkbookPlan


def fill_bookings(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "BOOKINGS & RESERVATIONS",
        "Track anything that needs a ticket, reservation, confirmation, or cancellation deadline.",
        11,
    )
    headers = [
        "Type",
        "Provider / place",
        "Date",
        "Time",
        "Guest / room details",
        "Confirmation number",
        "Status",
        "Amount",
        "Currency",
        "Cancellation deadline",
        "Official link / notes",
    ]
    write_headers(ws, headers)
    bookings = data.bookings
    if not bookings:
        write_empty_note(ws, 11, "No bookings were extracted from this plan; add them here.")
    else:
        for offset, item in enumerate(bookings):
            row = 5 + offset
            write_text(ws, row, 1, item.type)
            write_text(ws, row, 2, item.provider)
            write_text(ws, row, 3, item.date)
            write_text(ws, row, 4, item.time)
            write_text(ws, row, 5, item.details)
            write_text(ws, row, 6, item.confirmation, fill=YELLOW)
            write_text(ws, row, 7, item.status, fill=YELLOW)
            write_number(ws, row, 8, item.amount, fill=YELLOW)
            write_text(ws, row, 9, item.currency, fill=YELLOW)
            write_text(ws, row, 10, item.cancellation, fill=YELLOW)
            write_text(ws, row, 11, item.notes, fill=YELLOW)
            ws.row_dimensions[row].height = row_height(
                item.notes, item.details, width=45, base=32, maximum=96
            )
        add_table(ws, 4 + len(bookings), 11, "BookingsTable")

    add_list_validation(
        ws,
        '"To book,Pending,To verify,Booked,Cancelled,Optional"',
        "G5:G200",
    )
    set_widths(ws, [17, 29, 15, 12, 32, 20, 16, 14, 12, 22, 52])
    ws.freeze_panes = "A5"


def fill_stay_options(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "ACCOMMODATION COMPARISON",
        "Compare total stay cost and practical fit before committing.",
        9,
    )
    headers = [
        "Area",
        "Property / option",
        "Indicative price context",
        "Currency",
        "Room fit for group?",
        "Distance / route to station",
        "Cancellation terms",
        "Decision",
        "What to verify",
    ]
    write_headers(ws, headers)
    stays = data.stays
    if not stays:
        write_empty_note(ws, 9, "No accommodation options were extracted from this plan.")
    else:
        for offset, item in enumerate(stays):
            row = 5 + offset
            write_text(ws, row, 1, item.area)
            write_text(ws, row, 2, item.property)
            write_text(ws, row, 3, item.price_context)
            write_text(ws, row, 4, item.currency)
            write_text(ws, row, 5, item.room_fit, fill=YELLOW)
            write_text(ws, row, 6, item.distance, fill=YELLOW)
            write_text(ws, row, 7, item.cancellation, fill=YELLOW)
            write_text(ws, row, 8, item.decision, fill=YELLOW)
            write_text(ws, row, 9, item.verify, fill=YELLOW)
            ws.row_dimensions[row].height = row_height(
                item.verify, item.price_context, width=38, base=40, maximum=96
            )
        add_table(ws, 4 + len(stays), 9, "StayOptionsTable")

    add_list_validation(ws, '"Compare,Shortlist,Booked,Rejected"', "H5:H200")
    set_widths(ws, [22, 33, 40, 12, 22, 28, 24, 16, 52])
    ws.freeze_panes = "A5"


def fill_transport(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "TRANSPORT & PLACES",
        "Addresses and route notes for quick navigation during the trip.",
        9,
    )
    headers = [
        "Day",
        "From",
        "To / place",
        "Mode",
        "Route / station notes",
        "Estimated duration",
        "Address",
        "Map link",
        "Extra notes",
    ]
    write_headers(ws, headers)
    transport = data.transport
    if not transport:
        write_empty_note(ws, 9, "No transport or place details were extracted from this plan.")
    else:
        for offset, item in enumerate(transport):
            row = 5 + offset
            write_number(ws, row, 1, item.day, number_format="0")
            write_text(ws, row, 2, item.from_place)
            write_text(ws, row, 3, item.to_place)
            write_text(ws, row, 4, item.mode)
            write_text(ws, row, 5, item.route_notes, fill=YELLOW)
            write_text(ws, row, 6, item.duration, fill=YELLOW)
            write_text(ws, row, 7, item.address, fill=YELLOW)
            write_link(ws, row, 8, item.map_link)
            write_text(ws, row, 9, item.notes, fill=YELLOW)
            ws.row_dimensions[row].height = row_height(
                item.route_notes, item.notes, width=42, base=32, maximum=96
            )
        add_table(ws, 4 + len(transport), 9, "TransportTable")

    set_widths(ws, [9, 28, 30, 20, 42, 19, 35, 52, 48])
    ws.freeze_panes = "A5"


def fill_checklist(ws: Worksheet, data: WorkbookPlan) -> None:
    setup_sheet(
        ws,
        "TRAVEL CHECKLIST",
        "Preparation and on-trip reminders. Customize for your destination and group.",
        6,
    )
    headers = ["Category", "Task", "Done?", "Owner", "Due date", "Notes"]
    write_headers(ws, headers)
    checklist = data.checklist
    if not checklist:
        write_empty_note(ws, 6, "No checklist items were extracted from this plan.")
    else:
        for offset, item in enumerate(checklist):
            row = 5 + offset
            write_text(ws, row, 1, item.category)
            write_text(ws, row, 2, item.task)
            write_text(ws, row, 3, item.done, fill=YELLOW)
            write_text(ws, row, 4, item.owner, fill=YELLOW)
            write_text(ws, row, 5, item.due, fill=YELLOW)
            write_text(ws, row, 6, item.notes)
            ws.row_dimensions[row].height = row_height(
                item.task, item.notes, width=55, base=24, maximum=64
            )
        add_table(ws, 4 + len(checklist), 6, "ChecklistTable")

    add_list_validation(ws, '"No,Yes,Not applicable"', "C5:C200")
    ws.conditional_formatting.add(
        "C5:C200",
        FormulaRule(formula=['$C5="Yes"'], fill=GREEN_FILL),
    )
    set_widths(ws, [19, 60, 14, 18, 16, 50])
    ws.freeze_panes = "A5"


def fill_sources(ws: Worksheet, sources: Sequence[str]) -> None:
    setup_sheet(
        ws,
        "SOURCES",
        "Links found in the plan text. Verify time-sensitive information at the source.",
        2,
    )
    write_headers(ws, ["Source URL", "Notes"])
    if not sources:
        write_empty_note(ws, 2, "No source URLs were found in the plan.", start_col=2)
        ws.freeze_panes = "A5"
        set_widths(ws, [90, 40])
        return

    for offset, url in enumerate(sources):
        row = 5 + offset
        write_link(ws, row, 1, url)
        write_text(ws, row, 2, "Extracted from the plan text.")
        ws.row_dimensions[row].height = 26
    add_table(ws, 4 + len(sources), 2, "SourcesTable")
    ws.freeze_panes = "A5"
    set_widths(ws, [90, 40])
