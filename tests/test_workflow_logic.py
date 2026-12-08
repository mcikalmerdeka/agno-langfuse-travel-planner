from types import SimpleNamespace

import pytest
from agno.run import RunContext
from agno.workflow import StepInput, StepOutput

from travelplanner.schemas import CritiqueResult, DestinationInfo
from travelplanner.workflow import (
    STATE_APPROVED,
    STATE_BRIEF,
    STATE_CRITIQUE,
    STATE_DRAFT,
    STATE_ITERATIONS,
    STATE_RESEARCH,
    STATE_RESEARCH_ERRORS,
    approved_from_outputs,
    finalize_plan,
    make_critique_step,
    make_draft_step,
    make_research_step,
    seed_state,
    synthesize_research,
)


class FakeAgent:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def run(self, prompt):
        self.calls.append(prompt)
        if self.error:
            raise self.error
        return SimpleNamespace(content=self.result)


def step_input(brief="Kyoto in spring", state=None):
    inp = StepInput(input=brief, previous_step_content=brief)
    inp.workflow_session = SimpleNamespace(session_state=state or {})
    return inp


def test_seed_state_initializes_run_state():
    inp = step_input()
    out = seed_state(inp)
    assert out.content == "Kyoto in spring"
    assert inp.workflow_session.session_state[STATE_RESEARCH] == {}
    assert inp.workflow_session.session_state[STATE_ITERATIONS] == 0


def test_steps_use_run_context_state():
    run_context = RunContext(run_id="run-1", session_id="session-1", session_state={})
    out = seed_state(step_input(), run_context)
    assert out.content == "Kyoto in spring"
    assert run_context.session_state[STATE_RESEARCH] == {}
    assert run_context.session_state[STATE_ITERATIONS] == 0


def test_research_step_stores_formatted_result():
    state = {STATE_RESEARCH: {}, STATE_RESEARCH_ERRORS: []}
    agent = FakeAgent(
        DestinationInfo(
            destination="Kyoto",
            top_attractions="Temples",
            best_time_to_visit="Spring",
            local_tips="Walk early",
            weather_info="Mild",
        )
    )
    out = make_research_step(agent, "destination", "Destination research")(step_input(state=state))
    assert out.success is True
    assert "Kyoto" in state[STATE_RESEARCH]["destination"]
    assert state[STATE_RESEARCH_ERRORS] == []


def test_research_step_survives_agent_failure():
    state = {STATE_RESEARCH: {}, STATE_RESEARCH_ERRORS: []}
    out = make_research_step(
        FakeAgent(error=RuntimeError("boom")), "destination", "Destination research"
    )(step_input(state=state))
    assert out.success is True
    assert "Research unavailable" in out.content
    assert len(state[STATE_RESEARCH_ERRORS]) == 1


def test_research_step_treats_empty_content_as_failure():
    state = {STATE_RESEARCH: {}, STATE_RESEARCH_ERRORS: []}
    out = make_research_step(FakeAgent(""), "destination", "Destination research")(
        step_input(state=state)
    )
    assert "Research unavailable" in out.content
    assert len(state[STATE_RESEARCH_ERRORS]) == 1


def test_synthesize_research_joins_all_parts():
    state = {
        STATE_RESEARCH: {"destination": "DEST", "stays": "STAYS", "activities": "ACT"},
        STATE_RESEARCH_ERRORS: [],
    }
    out = synthesize_research(step_input(state=state))
    assert "DEST" in out.content and "STAYS" in out.content and "ACT" in out.content


def test_draft_step_increments_iterations_and_stores_draft():
    state = {STATE_BRIEF: "Kyoto", "research_brief": "RESEARCH", STATE_ITERATIONS: 0}
    out = make_draft_step(FakeAgent("# Draft"))(step_input(state=state))
    assert out.content == "# Draft"
    assert state[STATE_DRAFT] == "# Draft"
    assert state[STATE_ITERATIONS] == 1


def test_draft_step_retry_does_not_double_count():
    class FlakyAgent:
        def __init__(self):
            self.calls = 0

        def run(self, prompt):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("transient")
            return SimpleNamespace(content="# Draft")

    state = {STATE_BRIEF: "Kyoto", "research_brief": "RESEARCH", STATE_ITERATIONS: 0}
    agent = FlakyAgent()
    step = make_draft_step(agent)
    with pytest.raises(RuntimeError):
        step(step_input(state=state))
    assert state[STATE_ITERATIONS] == 0
    out = step(step_input(state=state))
    assert out.content == "# Draft"
    assert state[STATE_ITERATIONS] == 1


def test_draft_step_rejects_empty_output():
    state = {STATE_BRIEF: "Kyoto", "research_brief": "RESEARCH", STATE_ITERATIONS: 0}
    with pytest.raises(ValueError, match="empty"):
        make_draft_step(FakeAgent(""))(step_input(state=state))
    assert state[STATE_ITERATIONS] == 0
    assert state.get(STATE_DRAFT) in (None, "")


def test_critique_step_returns_json_safe_dict():
    state = {STATE_BRIEF: "Kyoto", STATE_DRAFT: "# Draft", STATE_ITERATIONS: 1}
    critique = CritiqueResult(
        is_approved=True,
        overall_assessment="Good",
        specific_feedback="None",
        improvement_suggestions="None",
    )
    out = make_critique_step(FakeAgent(critique))(step_input(state=state))
    assert out.content["is_approved"] is True
    assert state[STATE_APPROVED] is True


def test_approved_condition_reads_dict_and_json():
    assert approved_from_outputs([StepOutput(content={"is_approved": True})]) is True
    assert approved_from_outputs([StepOutput(content='{"is_approved": true}')]) is True


def test_approved_condition_reads_pydantic_critique():
    critique = CritiqueResult(
        is_approved=True,
        overall_assessment="Good",
        specific_feedback="None",
        improvement_suggestions="None",
    )
    assert approved_from_outputs([StepOutput(content=critique)]) is True


def test_approved_condition_rejects_missing_or_invalid():
    assert approved_from_outputs([]) is False
    assert approved_from_outputs([StepOutput(content="not json")]) is False
    assert approved_from_outputs([StepOutput(content={"is_approved": False})]) is False
    assert approved_from_outputs([StepOutput(content={"is_approved": "false"})]) is False
    assert approved_from_outputs([StepOutput(content='{"is_approved": "false"}')]) is False


def test_finalize_plan_returns_draft_and_metadata():
    state = {
        STATE_DRAFT: "# Final",
        STATE_APPROVED: False,
        STATE_ITERATIONS: 2,
        STATE_CRITIQUE: {"is_approved": False},
        STATE_RESEARCH: {"destination": "DEST"},
        STATE_RESEARCH_ERRORS: ["one warning"],
    }
    out = finalize_plan(step_input(state=state))
    assert out.content.plan == "# Final"
    assert out.content.approved is False
    assert out.content.iterations == 2
    assert out.content.research_errors == ["one warning"]
