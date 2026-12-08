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
