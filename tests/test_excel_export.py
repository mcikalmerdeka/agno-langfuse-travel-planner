import io

from openpyxl import load_workbook

from travelplanner.excel_export import extract_source_urls, workbook_to_xlsx
from travelplanner.schemas import (
    WorkbookActivity,
    WorkbookBooking,
    WorkbookBudgetItem,
    WorkbookChecklistItem,
    WorkbookOverview,
    WorkbookPlan,
    WorkbookStay,
    WorkbookTransport,
)

EXPECTED_SHEETS = [
    "Start Here",
    "Overview",
    "Daily Itinerary",
    "Budget",
    "Bookings",
    "Stay Options",
    "Transport & Places",
    "Checklist",
    "Sources",
]


def sample_plan() -> WorkbookPlan:
    return WorkbookPlan(
        overview=WorkbookOverview(
            destination="Kyoto, Japan",
            trip_length="5 days / 4 nights",
            travel_dates="May 2027",
            group="1 adult",
            base_area="Nakagyo / Kawaramachi",
            hotel_name="Cross Hotel Kyoto",
            hotel_address="71-1 Daikoku-cho, Nakagyo-ku",
            notes="Estimates only; confirm prices before booking.",
        ),
        activities=[
            WorkbookActivity(
                day=1,
                area="Central Kyoto",
                time_block="Morning",
                activity="Nishiki Market",
                address="Nishiki Market, Kyoto",
                transport="Walk from hotel",
                booking_needed="No",
                status="Planned",
                estimated_cost="¥2,000",
                notes="Go early; many stalls close by late afternoon.",
                link="https://example.com/nishiki",
            ),
            WorkbookActivity(
                day=2,
                area="Higashiyama",
                time_block="Early morning",
                activity="Kiyomizu-dera",
                address="1-294 Kiyomizu, Higashiyama-ku",
                transport="Bus 206",
                booking_needed="No",
                status="To verify",
                estimated_cost="¥500",
                notes="Verify opening hours.",
                link="",
            ),
        ],
        budget=[
            WorkbookBudgetItem(
                category="Accommodation",
                item="Four nights, mid-range room",
                currency="USD",
                estimated_low=700,
                estimated_high=1100,
                notes="Confirm taxes and cancellation terms.",
            ),
            WorkbookBudgetItem(
                category="Meals",
                item="Five days of casual meals",
                currency="JPY",
                estimated_low=35000,
                estimated_high=50000,
                notes="Planning allowance.",
            ),
            WorkbookBudgetItem(
                category="Subtotal",
                item="Local costs before contingency",
                currency="JPY",
                estimated_low=47500,
                estimated_high=67500,
            ),
            WorkbookBudgetItem(
                category="Total",
                item="Lodging plus local costs",
                currency="Mixed: USD and JPY",
                notes="$700–$1,100 + ¥52,500–¥74,500",
            ),
        ],
        bookings=[
            WorkbookBooking(
                type="Hotel",
                provider="Cross Hotel Kyoto",
                status="To book",
                currency="USD",
                notes="Prefer a refundable rate.",
            )
        ],
        stays=[
            WorkbookStay(
                area="Nakagyo",
                property="Cross Hotel Kyoto",
                price_context="$130/night",
                currency="USD",
                room_fit="Not verified",
                decision="Compare",
                verify="Confirm room capacity and taxes.",
            )
        ],
        transport=[
            WorkbookTransport(
                day=2,
                from_place="Hotel",
                to_place="Kiyomizu-dera",
                mode="Bus",
                route_notes="Bus 206 from central Kyoto",
                duration="20 minutes",
                address="1-294 Kiyomizu, Higashiyama-ku",
                map_link="https://maps.example.com/kiyomizu",
            )
        ],
        checklist=[
            WorkbookChecklistItem(
                category="Documents",
                task="Check passport validity",
                due="2027-04-01",
            )
        ],
    )


def load(data: bytes):
    return load_workbook(io.BytesIO(data))


def test_workbook_has_expected_sheets_and_key_content():
    workbook = load(
        workbook_to_xlsx(sample_plan(), sources=["https://example.com/source"])
    )

    assert workbook.sheetnames == EXPECTED_SHEETS
    assert workbook["Overview"]["B5"].value == "Kyoto, Japan"
    assert workbook["Daily Itinerary"]["A5"].value == 1
    assert workbook["Daily Itinerary"]["D5"].value == "Nishiki Market"
    assert workbook["Daily Itinerary"]["H6"].value == "To verify"
    assert workbook["Budget"]["A5"].value == "Accommodation"
    assert workbook["Bookings"]["B5"].value == "Cross Hotel Kyoto"
    assert workbook["Stay Options"]["B5"].value == "Cross Hotel Kyoto"
    assert workbook["Transport & Places"]["C5"].value == "Kiyomizu-dera"
    assert workbook["Checklist"]["B5"].value == "Check passport validity"
    assert workbook["Sources"]["A5"].value == "https://example.com/source"


def test_budget_summary_keeps_currencies_separate_with_jpy_and_usd_formulas():
    workbook = load(workbook_to_xlsx(sample_plan()))
    budget = workbook["Budget"]

    summary_row = next(
        row
        for row in range(1, budget.max_row + 1)
        if budget.cell(row, 11).value == "Currency summary"
    )
    labels = [budget.cell(summary_row + offset, 11).value for offset in (2, 3)]
    assert labels == ["JPY", "USD"]

    assert budget.cell(summary_row + 4, 11).value is None

    jpy_row = summary_row + 2
    assert budget.cell(jpy_row, 12).value == (
        '=SUMIF($C$5:$C$200,"JPY",$D$5:$D$200)'
    )
    assert budget.cell(jpy_row, 13).value == (
        '=SUMIF($C$5:$C$200,"JPY",$E$5:$E$200)'
    )
    assert budget.cell(jpy_row, 14).value == (
        '=SUMIF($C$5:$C$200,"JPY",$F$5:$F$200)'
    )


def test_budget_summary_sits_outside_the_data_columns():
    workbook = load(workbook_to_xlsx(sample_plan()))
    budget = workbook["Budget"]

    data_categories = [
        budget.cell(row, 1).value for row in range(5, budget.max_row + 1)
    ]
    assert "Currency summary" not in data_categories
    assert "Currency" not in data_categories
    assert budget.cell(4, 11).value == "Currency summary"


def test_budget_skips_subtotal_and_total_summary_rows():
    workbook = load(workbook_to_xlsx(sample_plan()))
    budget = workbook["Budget"]
    categories = [
        budget.cell(row, 1).value for row in range(5, budget.max_row + 1)
    ]
    assert "Subtotal" not in categories
    assert "Total" not in categories
    assert "Accommodation" in categories


def test_workbook_adds_status_dropdowns_and_checklist_highlighting():
    workbook = load(workbook_to_xlsx(sample_plan()))

    itinerary_formulas = [
        validation.formula1
        for validation in workbook["Daily Itinerary"].data_validations.dataValidation
    ]
    assert any("Planned" in formula and "Skipped" in formula for formula in itinerary_formulas)

    budget_formulas = [
        validation.formula1
        for validation in workbook["Budget"].data_validations.dataValidation
    ]
    assert any("Not booked" in formula for formula in budget_formulas)

    checklist_formulas = [
        validation.formula1
        for validation in workbook["Checklist"].data_validations.dataValidation
    ]
    assert any("No" in formula and "Yes" in formula for formula in checklist_formulas)
    assert len(workbook["Checklist"].conditional_formatting) > 0


def test_formula_like_text_is_written_as_text():
    plan = WorkbookPlan(
        activities=[WorkbookActivity(activity="=SUM(A1:A2)", notes="@danger")],
        checklist=[WorkbookChecklistItem(task="+cmd")],
    )
    workbook = load(workbook_to_xlsx(plan))

    activity_cell = workbook["Daily Itinerary"]["D5"]
    assert activity_cell.data_type == "s"
    assert activity_cell.value == "=SUM(A1:A2)"
    assert workbook["Daily Itinerary"]["J5"].data_type == "s"
    assert workbook["Daily Itinerary"]["J5"].value == "@danger"
    assert workbook["Checklist"]["B5"].data_type == "s"
    assert workbook["Checklist"]["B5"].value == "+cmd"


def test_empty_workbook_still_renders_all_sheets_and_headers():
    workbook = load(workbook_to_xlsx(WorkbookPlan()))

    assert workbook.sheetnames == EXPECTED_SHEETS
    assert workbook["Daily Itinerary"]["D4"].value == "Planned activity"
    assert workbook["Budget"]["A4"].value == "Category"
    assert workbook["Checklist"]["C4"].value == "Done?"


def test_empty_budget_and_sources_leave_metric_columns_clear():
    workbook = load(workbook_to_xlsx(WorkbookPlan()))

    assert workbook["Budget"]["A5"].value is None
    assert "No budget lines" in workbook["Budget"]["B5"].value
    assert workbook["Sources"]["A5"].value is None
    assert "No source URLs" in workbook["Sources"]["B5"].value


def test_workbook_freezes_header_rows():
    workbook = load(workbook_to_xlsx(sample_plan()))

    for name in (
        "Overview",
        "Daily Itinerary",
        "Budget",
        "Bookings",
        "Stay Options",
        "Transport & Places",
        "Checklist",
    ):
        assert workbook[name].freeze_panes == "A5"


def test_extract_source_urls_deduplicates_and_strips_trailing_punctuation():
    markdown = (
        "See [Kyoto](https://kyoto.travel/en/news/4-guidelines). "
        "Also https://example.com/a, and https://example.com/a."
    )
    assert extract_source_urls(markdown) == [
        "https://kyoto.travel/en/news/4-guidelines",
        "https://example.com/a",
    ]
