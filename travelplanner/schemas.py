"""Pydantic schemas for research, critique, and final plan payloads."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DestinationInfo(BaseModel):
    destination: str = Field(..., description="Name of the destination city or region")
    top_attractions: str = Field(..., description="Top must-visit attractions")
    best_time_to_visit: str = Field(..., description="Best season or months to visit")
    local_tips: str = Field(..., description="Practical local tips and etiquette")
    weather_info: str = Field(..., description="Current weather and forecast context")


class AccommodationOptions(BaseModel):
    destination: str = Field(..., description="Name of the destination")
    hotel_recommendations: str = Field(..., description="Specific hotel recommendations")
    budget_range: str = Field(..., description="Estimated nightly price range")
    booking_tips: str = Field(..., description="When and where to book for value")


class ActivitiesInfo(BaseModel):
    destination: str = Field(..., description="Name of the destination")
    recommended_activities: str = Field(..., description="Specific activities and tours")
    transportation_options: str = Field(..., description="Best ways to get around")
    local_experiences: str = Field(..., description="Unique cultural and food experiences")
    estimated_costs: str = Field(..., description="Estimated activity and transport costs")


class CritiqueResult(BaseModel):
    is_approved: bool = Field(..., description="True when the plan is ready for the traveler")
    overall_assessment: str = Field(..., description="Brief summary of the review")
    specific_feedback: str = Field(..., description="What works and what needs improvement")
    improvement_suggestions: str = Field(..., description="Actionable changes for the planner")


class FinalPlan(BaseModel):
    """Workflow payload carrying the plan and the review metadata."""

    plan: str
    approved: bool
    iterations: int
    critique: dict | None = None
    research: dict[str, str] = Field(default_factory=dict)
    research_errors: list[str] = Field(default_factory=list)


class WorkbookOverview(BaseModel):
    """Trip details extracted for the Overview sheet."""

    destination: str = Field(default="", description="Destination city or region")
    trip_length: str = Field(default="", description="Trip length, e.g. 5 days / 4 nights")
    travel_dates: str = Field(default="", description="Travel dates or date range, or Not specified")
    group: str = Field(default="", description="Travelers and group composition")
    base_area: str = Field(default="", description="Recommended neighborhood or base area")
    hotel_name: str = Field(default="", description="Recommended hotel or accommodation name")
    hotel_address: str = Field(default="", description="Hotel address when the plan provides one")
    notes: str = Field(default="", description="Key trip caveats or planning notes")


class WorkbookActivity(BaseModel):
    """One timed itinerary row for the Daily Itinerary sheet."""

    day: int = Field(default=1, description="Day number of the trip")
    area: str = Field(default="", description="Neighborhood, district, or area")
    time_block: str = Field(
        default="",
        description="Time window such as Morning, Lunch, Afternoon, Evening",
    )
    activity: str = Field(default="", description="Planned activity, kept concise")
    address: str = Field(default="", description="Address or meeting point if the plan provides one")
    transport: str = Field(default="", description="Transport mode and route if the plan provides one")
    booking_needed: str = Field(
        default="No",
        description="Yes, No, or Maybe based on whether the plan says to book or verify",
    )
    status: str = Field(
        default="Planned",
        description="Planned, To verify, Booked, Done, or Skipped",
    )
    estimated_cost: str = Field(default="", description="Estimated cost as written, e.g. ¥500")
    notes: str = Field(default="", description="Practical notes or a bad-weather/rest Plan B")
    link: str = Field(default="", description="Official or map URL if the plan provides one")


class WorkbookBudgetItem(BaseModel):
    """One budget line for the Budget sheet."""

    category: str = Field(default="", description="Budget category")
    item: str = Field(default="", description="What the estimate covers")
    currency: str = Field(default="", description="Currency code such as JPY or USD")
    estimated_low: float | None = Field(
        default=None, description="Low end of the estimate in the stated currency"
    )
    estimated_high: float | None = Field(
        default=None, description="High end of the estimate; same as low for a fixed estimate"
    )
    actual: float | None = Field(default=None, description="Actual spend; leave blank when unknown")
    paid_by: str = Field(default="", description="Person or card used for payment")
    payment_status: str = Field(
        default="Planned",
        description=(
            "Not paid, Partially paid, Paid, To verify, Not applicable, or Not booked"
        ),
    )
    notes: str = Field(default="", description="Caveats, exclusions, or non-numeric cost context")


class WorkbookBooking(BaseModel):
    """One reservation to track in the Bookings sheet."""

    type: str = Field(default="", description="Hotel, flight, attraction, dining, transport, or other")
    provider: str = Field(default="", description="Provider, venue, or service name")
    date: str = Field(default="", description="Booking or visit date when known")
    time: str = Field(default="", description="Booking or visit time when known")
    details: str = Field(default="", description="Guest, room, or ticket details")
    confirmation: str = Field(default="", description="Confirmation number; leave blank when unknown")
    status: str = Field(
        default="To verify",
        description="To book, Pending, To verify, Booked, Cancelled, or Optional",
    )
    amount: float | None = Field(default=None, description="Booking amount when known")
    currency: str = Field(default="", description="Currency code for the amount")
    cancellation: str = Field(default="", description="Cancellation deadline or policy")
    notes: str = Field(default="", description="Official link or practical notes")


class WorkbookStay(BaseModel):
    """One accommodation option for the Stay Options sheet."""

    area: str = Field(default="", description="Neighborhood or area")
    property: str = Field(default="", description="Property or hotel name")
    price_context: str = Field(default="", description="Indicative nightly price or price range")
    currency: str = Field(default="", description="Currency code for the price context")
    room_fit: str = Field(default="", description="Whether the room fits the group, or Not verified")
    distance: str = Field(default="", description="Distance or route to the nearest station")
    cancellation: str = Field(default="", description="Cancellation terms")
    decision: str = Field(default="Compare", description="Compare, Shortlist, Booked, or Rejected")
    verify: str = Field(default="", description="What to verify before booking")


class WorkbookTransport(BaseModel):
    """One route or place for the Transport & Places sheet."""

    day: int = Field(default=1, description="Trip day for the route")
    from_place: str = Field(default="", description="Starting point")
    to_place: str = Field(default="", description="Destination or place name")
    mode: str = Field(default="", description="Train, subway, bus, walk, taxi, or other")
    route_notes: str = Field(default="", description="Line, station, or route guidance")
    duration: str = Field(default="", description="Estimated travel time")
    address: str = Field(default="", description="Address of the destination when known")
    map_link: str = Field(default="", description="Map URL when the plan provides one")
    notes: str = Field(default="", description="Extra navigation or timing notes")


class WorkbookChecklistItem(BaseModel):
    """One preparation task for the Checklist sheet."""

    category: str = Field(default="", description="Documents, accommodation, packing, money, or other")
    task: str = Field(default="", description="Concrete task to complete")
    done: str = Field(default="No", description="No, Yes, or Not applicable")
    owner: str = Field(default="", description="Person responsible")
    due: str = Field(default="", description="Due date or timing")
    notes: str = Field(default="", description="Supporting detail")


class WorkbookPlan(BaseModel):
    """Structured data used to render the Excel planning workbook."""

    overview: WorkbookOverview = Field(default_factory=WorkbookOverview)
    activities: list[WorkbookActivity] = Field(default_factory=list)
    budget: list[WorkbookBudgetItem] = Field(default_factory=list)
    bookings: list[WorkbookBooking] = Field(default_factory=list)
    stays: list[WorkbookStay] = Field(default_factory=list)
    transport: list[WorkbookTransport] = Field(default_factory=list)
    checklist: list[WorkbookChecklistItem] = Field(default_factory=list)
