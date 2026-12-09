"""Render a structured travel plan as an editable Excel workbook."""

from __future__ import annotations

import io
import re
from collections.abc import Sequence

from openpyxl import Workbook

from .excel_sheets import fill_budget, fill_daily_itinerary, fill_overview, fill_start_here
from .excel_theme import finish_sheet
from .excel_tracking import (
    fill_bookings,
    fill_checklist,
    fill_sources,
    fill_stay_options,
    fill_transport,
)
from .schemas import WorkbookPlan

_URL_PATTERN = re.compile(r"https?://[^\s<>\"']+")
_URL_TRAILING = ".,;:!?)]}"


def extract_source_urls(markdown: str) -> list[str]:
    """Collect unique http(s) URLs from plan text, dropping trailing punctuation."""
    urls: list[str] = []
    seen: set[str] = set()
    for match in _URL_PATTERN.findall(markdown or ""):
        url = match.rstrip(_URL_TRAILING)
        if url and url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def workbook_to_xlsx(data: WorkbookPlan, sources: Sequence[str] | None = None) -> bytes:
    """Render a validated workbook payload as Excel bytes."""
    wb = Workbook()
    start = wb.active
    start.title = "Start Here"

    fill_start_here(start, data)
    fill_overview(wb.create_sheet("Overview"), data)
    fill_daily_itinerary(wb.create_sheet("Daily Itinerary"), data)
    fill_budget(wb.create_sheet("Budget"), data)
    fill_bookings(wb.create_sheet("Bookings"), data)
    fill_stay_options(wb.create_sheet("Stay Options"), data)
    fill_transport(wb.create_sheet("Transport & Places"), data)
    fill_checklist(wb.create_sheet("Checklist"), data)
    fill_sources(wb.create_sheet("Sources"), sources or [])

    for ws in wb.worksheets:
        finish_sheet(ws)

    wb.active = 0
    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()
