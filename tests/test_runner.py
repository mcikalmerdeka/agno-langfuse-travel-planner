from types import SimpleNamespace

import pytest

from travelplanner import runner
from travelplanner.runner import (
    PlanRunResult,
    RefinementError,
    WorkflowExecutionError,
    _safe_error_message,
    execute_refinement,
    execute_workflow,
    progress_from_event,
    run_workflow,
)
from travelplanner.schemas import FinalPlan


class FakeWorkflow:
    def __init__(self, events):
        self.events = events

    def run(self, **kwargs):
        return iter(self.events)


def test_progress_from_step_started():
    event = SimpleNamespace(event="StepStarted", step_name="Research destination")
    update = progress_from_event(event)
    assert update.state == "active"
    assert "destination" in update.label.lower()


def test_execute_workflow_returns_final_plan():
    final = FinalPlan(plan="# Plan", approved=True, iterations=1, critique={}, research={})
    events = [
        SimpleNamespace(event="WorkflowStarted"),
        SimpleNamespace(event="StepStarted", step_name="Draft plan"),
        SimpleNamespace(event="StepCompleted", step_name="Draft plan"),
        SimpleNamespace(event="WorkflowCompleted", content=final),
    ]
    result = execute_workflow(FakeWorkflow(events), "Kyoto", "session-1")
    assert isinstance(result, PlanRunResult)
    assert result.plan == "# Plan"
    assert result.approved is True


def test_execute_workflow_returns_best_effort():
    final = FinalPlan(plan="# Draft", approved=False, iterations=2, critique={"is_approved": False})
    events = [SimpleNamespace(event="WorkflowCompleted", content=final)]
    result = execute_workflow(FakeWorkflow(events), "Kyoto", "session-1")
    assert result.approved is False
    assert result.iterations == 2


def test_execute_workflow_raises_without_final_plan():
    events = [
        SimpleNamespace(event="WorkflowStarted"),
        SimpleNamespace(event="WorkflowCompleted", content=None),
    ]
    with pytest.raises(WorkflowExecutionError):
        execute_workflow(FakeWorkflow(events), "Kyoto", "session-1")


def test_execute_refinement_returns_text():
    agent = SimpleNamespace(run=lambda prompt: SimpleNamespace(content="# Revised"))
    assert execute_refinement(agent, "Kyoto", "# Old", "Quieter") == "# Revised"


def test_execute_refinement_wraps_errors():
    def fail(prompt):
        raise RuntimeError("provider down")

    agent = SimpleNamespace(run=fail)
    with pytest.raises(RefinementError) as exc_info:
        execute_refinement(agent, "Kyoto", "# Old", "Quieter")
    message = str(exc_info.value)
    assert "provider down" not in message
    assert "could not" in message.lower() or "failed" in message.lower()


def test_execute_refinement_hides_key_material():
    def fail(prompt):
        raise RuntimeError("Incorrect API key provided: sk-secret123")

    agent = SimpleNamespace(run=fail)
    with pytest.raises(RefinementError) as exc_info:
        execute_refinement(agent, "Kyoto", "# Old", "Quieter")
    message = str(exc_info.value)
    assert "sk-secret123" not in message
    assert "OPENAI_API_KEY" in message


def test_safe_error_message_maps_rate_limits():
    message = _safe_error_message(RuntimeError("429 rate limit exceeded"))
    assert "rate limit" in message.lower()
    assert "429" not in message


def test_run_workflow_without_tracing_returns_no_trace(monkeypatch):
    final = FinalPlan(plan="# Plan", approved=True, iterations=1)
    fake = FakeWorkflow([SimpleNamespace(event="WorkflowCompleted", content=final)])
    monkeypatch.setattr(runner, "load_environment", lambda: None)
    monkeypatch.setattr(runner, "build_workflow", lambda effort: fake)
    monkeypatch.setattr(runner, "_get_langfuse", lambda: None)
    result = run_workflow("Kyoto", "Low", "session-1")
    assert result.plan == "# Plan"
    assert result.trace_id is None
