from travelplanner.agents import (
    build_critic,
    build_planner,
    build_refiner,
    build_research_agents,
    build_workbook_structurer,
)
from travelplanner.schemas import (
    AccommodationOptions,
    ActivitiesInfo,
    CritiqueResult,
    DestinationInfo,
    WorkbookPlan,
)


def test_research_agents_use_expected_schemas():
    agents = build_research_agents("Low")
    assert agents.destination.output_schema is DestinationInfo
    assert agents.stays.output_schema is AccommodationOptions
    assert agents.activities.output_schema is ActivitiesInfo
    assert agents.destination.model.reasoning_effort == "low"
    assert agents.destination.tools


def test_critic_uses_critique_schema():
    critic = build_critic("Medium")
    assert critic.output_schema is CritiqueResult
    assert critic.model.reasoning_effort == "medium"


def test_planner_and_refiner_have_no_output_schema():
    assert build_planner("Low").output_schema is None
    assert build_refiner("Low").output_schema is None


def test_workbook_structurer_uses_schema_without_tools():
    structurer = build_workbook_structurer("Low")
    assert structurer.output_schema is WorkbookPlan
    assert structurer.model.reasoning_effort == "low"
    assert not structurer.tools
    assert structurer.markdown is False
