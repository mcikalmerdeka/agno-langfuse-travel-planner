"""Agent factories for the travel planning workflow."""

from __future__ import annotations

from dataclasses import dataclass

from agno.agent import Agent
from agno.tools.tavily import TavilyTools

from .config import get_secret
from .models import build_model
from .prompts import (
    ACTIVITIES_INSTRUCTIONS,
    CRITIC_INSTRUCTIONS,
    DESTINATION_INSTRUCTIONS,
    PLANNER_INSTRUCTIONS,
    REFINER_INSTRUCTIONS,
    STAYS_INSTRUCTIONS,
    WORKBOOK_STRUCTURER_INSTRUCTIONS,
)
from .schemas import (
    AccommodationOptions,
    ActivitiesInfo,
    CritiqueResult,
    DestinationInfo,
    WorkbookPlan,
)


@dataclass(frozen=True)
class ResearchAgents:
    destination: Agent
    stays: Agent
    activities: Agent


def _tavily_tools() -> TavilyTools:
    return TavilyTools(
        api_key=get_secret("TAVILY_API_KEY"),
        search_depth="advanced",
        include_answer=True,
    )


def build_research_agents(effort: str) -> ResearchAgents:
    """Build the three parallel research agents for one effort level."""
    return ResearchAgents(
        destination=Agent(
            name="Destination Researcher",
            role="Destination and local-culture researcher",
            instructions=DESTINATION_INSTRUCTIONS,
            model=build_model(effort),
            tools=[_tavily_tools()],
            output_schema=DestinationInfo,
            markdown=True,
        ),
        stays=Agent(
            name="Stay Finder",
            role="Accommodation researcher",
            instructions=STAYS_INSTRUCTIONS,
            model=build_model(effort),
            tools=[_tavily_tools()],
            output_schema=AccommodationOptions,
            markdown=True,
        ),
        activities=Agent(
            name="Activities Researcher",
            role="Activities, food, and transport researcher",
            instructions=ACTIVITIES_INSTRUCTIONS,
            model=build_model(effort),
            tools=[_tavily_tools()],
            output_schema=ActivitiesInfo,
            markdown=True,
        ),
    )


def build_planner(effort: str) -> Agent:
    """Build the itinerary planner (team lead)."""
    return Agent(
        name="Itinerary Planner",
        role="Team lead who turns research into a practical itinerary",
        instructions=PLANNER_INSTRUCTIONS,
        model=build_model(effort),
        markdown=True,
    )


def build_critic(effort: str) -> Agent:
    """Build the manager that reviews and approves the plan."""
    return Agent(
        name="Plan Critic",
        role="Manager who reviews plans for quality and feasibility",
        instructions=CRITIC_INSTRUCTIONS,
        model=build_model(effort),
        output_schema=CritiqueResult,
        markdown=False,
    )


def build_refiner(effort: str) -> Agent:
    """Build the agent that applies traveler feedback to an existing plan."""
    return Agent(
        name="Plan Refiner",
        role="Travel planner who edits an existing plan with feedback",
        instructions=REFINER_INSTRUCTIONS,
        model=build_model(effort),
        markdown=True,
    )


def build_workbook_structurer(effort: str) -> Agent:
    """Build the agent that turns a plan into structured workbook data."""
    return Agent(
        name="Workbook Structurer",
        role="Analyst who turns a travel plan into structured workbook data",
        instructions=WORKBOOK_STRUCTURER_INSTRUCTIONS,
        model=build_model(effort),
        output_schema=WorkbookPlan,
        markdown=False,
    )
