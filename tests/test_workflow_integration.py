from types import SimpleNamespace

from travelplanner import workflow as workflow_module
from travelplanner.agents import ResearchAgents
from travelplanner.schemas import (
    AccommodationOptions,
    ActivitiesInfo,
    CritiqueResult,
    DestinationInfo,
)


class FakeResearchAgent:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def run(self, prompt):
        if self.error:
            raise self.error
        return SimpleNamespace(content=self.result)


class FakePlanner:
    def __init__(self, drafts):
        self.drafts = drafts
        self.calls = 0

    def run(self, prompt):
        index = min(self.calls, len(self.drafts) - 1)
        self.calls += 1
        return SimpleNamespace(content=self.drafts[index])


class FakeCritic:
    def __init__(self, approvals):
        self.approvals = approvals
        self.calls = 0

    def run(self, prompt):
        index = min(self.calls, len(self.approvals) - 1)
        approved = self.approvals[index]
        self.calls += 1
        return SimpleNamespace(
            content=CritiqueResult(
                is_approved=approved,
                overall_assessment="Reviewed",
                specific_feedback="Keep going" if not approved else "Good",
                improvement_suggestions="Tighten the pacing" if not approved else "None",
            )
        )


def destination():
    return DestinationInfo(
        destination="Kyoto",
        top_attractions="Temples",
        best_time_to_visit="Spring",
        local_tips="Walk early",
        weather_info="Mild",
    )


def stays():
    return AccommodationOptions(
        destination="Kyoto",
        hotel_recommendations="Central hotel",
        budget_range="Mid-range",
        booking_tips="Book early",
    )


def activities():
    return ActivitiesInfo(
        destination="Kyoto",
        recommended_activities="Tea ceremony",
        transportation_options="Bus",
        local_experiences="Nishiki Market",
        estimated_costs="Moderate",
    )


def patch_workflow(monkeypatch, research_agents, planner, critic):
    monkeypatch.setattr(workflow_module, "build_research_agents", lambda effort: research_agents)
    monkeypatch.setattr(workflow_module, "build_planner", lambda effort: planner)
    monkeypatch.setattr(workflow_module, "build_critic", lambda effort: critic)


def test_rejected_twice_returns_latest_draft_as_best_effort(monkeypatch):
    agents = ResearchAgents(
        destination=FakeResearchAgent(destination()),
        stays=FakeResearchAgent(stays()),
        activities=FakeResearchAgent(activities()),
    )
    patch_workflow(
        monkeypatch,
        agents,
        FakePlanner(["# Draft 1", "# Draft 2"]),
        FakeCritic([False, False]),
    )

    result = workflow_module.build_workflow("Low").run(input="Kyoto")
    final = result.content

    assert final.plan == "# Draft 2"
    assert final.approved is False
    assert final.iterations == 2
    assert final.critique["is_approved"] is False
    assert set(final.research) == {"destination", "stays", "activities"}


def test_first_draft_can_be_approved(monkeypatch):
    agents = ResearchAgents(
        destination=FakeResearchAgent(destination()),
        stays=FakeResearchAgent(stays()),
        activities=FakeResearchAgent(activities()),
    )
    patch_workflow(
        monkeypatch,
        agents,
        FakePlanner(["# Draft 1"]),
        FakeCritic([True]),
    )

    result = workflow_module.build_workflow("Low").run(input="Kyoto")
    final = result.content

    assert final.plan == "# Draft 1"
    assert final.approved is True
    assert final.iterations == 1


def test_partial_research_still_produces_a_plan(monkeypatch):
    agents = ResearchAgents(
        destination=FakeResearchAgent(error=RuntimeError("search unavailable")),
        stays=FakeResearchAgent(stays()),
        activities=FakeResearchAgent(activities()),
    )
    patch_workflow(
        monkeypatch,
        agents,
        FakePlanner(["# Draft"]),
        FakeCritic([True]),
    )

    result = workflow_module.build_workflow("Low").run(input="Kyoto")
    final = result.content

    assert final.plan == "# Draft"
    assert final.research_errors
    assert "Research unavailable" in final.research["destination"]
    assert "stays" in final.research
