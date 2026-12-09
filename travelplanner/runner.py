"""Workflow execution, progress mapping, and refinement."""

from __future__ import annotations

import logging
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from typing import Any, Literal

from langfuse import propagate_attributes
from opentelemetry import trace
from pydantic import BaseModel

from .agents import build_refiner, build_workbook_structurer
from .config import load_environment
from .prompts import refine_prompt, workbook_prompt
from .schemas import FinalPlan, WorkbookPlan
from .workflow import build_workflow

logger = logging.getLogger(__name__)

ProgressState = Literal["active", "done", "error"]

_STEP_LABELS = {
    "Seed plan state": "Preparing your trip",
    "Research destination": "Researching the destination",
    "Find stays": "Finding places to stay",
    "Research activities": "Finding activities and food",
    "Synthesize research": "Synthesizing the research",
    "Draft plan": "Writing the itinerary",
    "Manager review": "Manager is reviewing the plan",
    "Finalize plan": "Finalizing your plan",
}


@dataclass(frozen=True)
class ProgressUpdate:
    label: str
    state: ProgressState
    detail: str | None = None


@dataclass
class PlanRunResult:
    plan: str
    approved: bool
    iterations: int
    critique: dict | None
    research: dict[str, str]
    research_errors: list[str]
    trace_id: str | None


class WorkflowExecutionError(RuntimeError):
    """Raised when the workflow ends without a usable final plan."""


class PlannerError(RuntimeError):
    """Raised for provider failures with a user-safe message."""


class RefinementError(RuntimeError):
    """Raised when the refinement agent cannot return a revised plan."""


class WorkbookBuildError(RuntimeError):
    """Raised when the workbook structurer cannot return usable data."""


def _safe_error_message(exc: Exception) -> str:
    """Map provider failures to messages that never echo credentials or raw details."""
    name = type(exc).__name__.lower()
    text = str(exc).lower()

    def matches(*tokens: str) -> bool:
        return any(token in name or token in text for token in tokens)

    if matches("authentication", "api key", "401", "unauthorized", "invalid_api_key"):
        return "OpenAI rejected the API key. Check OPENAI_API_KEY and restart the app."
    if matches("ratelimit", "rate limit", "429", "quota"):
        return "The OpenAI rate limit was reached. Wait a moment and try again."
    if matches("timeout", "connection", "connect", "network"):
        return "Could not reach OpenAI. Check the network and try again."
    if matches("permission", "403", "forbidden"):
        return "OpenAI denied access to this model. Check the project permissions and API key."
    return "The request could not finish. Check the logs and try again."


def _step_label(step_name: str | None) -> str:
    if not step_name:
        return "Working"
    return _STEP_LABELS.get(step_name, step_name)


def progress_from_event(event: Any) -> ProgressUpdate | None:
    """Translate one Agno workflow event into a user-facing progress update."""
    event_name = getattr(event, "event", "") or type(event).__name__
    step_name = getattr(event, "step_name", None)

    if event_name == "WorkflowStarted":
        return ProgressUpdate("Starting the research team", "active")
    if event_name == "ParallelExecutionStarted":
        return ProgressUpdate("Research team is working", "active")
    if event_name == "ParallelExecutionCompleted":
        return ProgressUpdate("Research complete", "done")
    if event_name == "StepStarted":
        return ProgressUpdate(_step_label(step_name), "active")
    if event_name == "StepCompleted":
        return ProgressUpdate(_step_label(step_name), "done")
    if event_name == "StepError":
        detail = getattr(event, "error", None) or getattr(event, "content", None)
        return ProgressUpdate(_step_label(step_name), "error", str(detail) if detail else None)
    if event_name == "LoopIterationStarted":
        iteration = int(getattr(event, "iteration", 0) or 0)
        label = (
            "Writing the first draft"
            if iteration <= 1
            else f"Revising the plan (round {iteration})"
        )
        return ProgressUpdate(label, "active")
    if event_name == "WorkflowCompleted":
        return ProgressUpdate("Plan ready", "done")
    if event_name == "WorkflowError":
        detail = getattr(event, "error", None) or getattr(event, "content", None)
        return ProgressUpdate("Planning failed", "error", str(detail) if detail else None)
    return None


def _coerce_final_plan(content: Any) -> FinalPlan:
    if isinstance(content, FinalPlan):
        return content
    if isinstance(content, BaseModel):
        return FinalPlan.model_validate(content.model_dump())
    if isinstance(content, dict):
        return FinalPlan.model_validate(content)
    if isinstance(content, str):
        try:
            return FinalPlan.model_validate_json(content)
        except Exception:  # noqa: BLE001 - plain Markdown fallback
            logger.warning("Final plan payload was not FinalPlan JSON; using plain-text fallback.")
            return FinalPlan(plan=content, approved=False, iterations=0)
    return FinalPlan(plan=str(content), approved=False, iterations=0)


def _current_trace_id() -> str | None:
    try:
        span_context = trace.get_current_span().get_span_context()
        if span_context.is_valid:
            return format(span_context.trace_id, "032x")
    except Exception:  # noqa: BLE001 - tracing is optional
        logger.debug("Could not read the current trace id", exc_info=True)
    return None


def execute_workflow(
    workflow: Any,
    brief: str,
    session_id: str,
    on_progress: Any = None,
) -> PlanRunResult:
    """Run one workflow stream and return its final plan and review metadata."""
    final_content: Any = None

    for event in workflow.run(
        input=brief,
        session_id=session_id,
        user_id="local-traveler",
        stream=True,
        stream_events=True,
        stream_executor_events=False,
    ):
        update = progress_from_event(event)
        if update is not None and on_progress is not None:
            on_progress(update)

        event_name = getattr(event, "event", "")
        if event_name == "WorkflowCompleted":
            final_content = getattr(event, "content", None)
        elif (
            event_name == "StepCompleted"
            and getattr(event, "step_name", None) == "Finalize plan"
            and final_content is None
        ):
            final_content = getattr(event, "content", None)

    if final_content is None:
        raise WorkflowExecutionError("The workflow completed without a final plan.")

    payload = _coerce_final_plan(final_content)
    if not payload.plan.strip():
        raise WorkflowExecutionError("The workflow returned an empty plan.")

    return PlanRunResult(
        plan=payload.plan,
        approved=payload.approved,
        iterations=payload.iterations,
        critique=payload.critique,
        research=payload.research,
        research_errors=payload.research_errors,
        trace_id=_current_trace_id(),
    )


def execute_refinement(agent: Any, brief: str, plan: str, feedback: str) -> str:
    """Apply one refinement pass and return the full revised plan."""
    try:
        response = agent.run(refine_prompt(brief, plan, feedback))
    except Exception as exc:  # noqa: BLE001 - surface a user-safe domain error
        logger.exception("Refinement failed")
        raise RefinementError(_safe_error_message(exc)) from exc

    revised = str(response.content or "").strip()
    if not revised:
        raise RefinementError("The refinement returned an empty plan.")
    return revised


def _coerce_workbook_plan(content: Any) -> WorkbookPlan:
    if isinstance(content, WorkbookPlan):
        return content
    if isinstance(content, BaseModel):
        return WorkbookPlan.model_validate(content.model_dump())
    if isinstance(content, dict):
        return WorkbookPlan.model_validate(content)
    if isinstance(content, str):
        try:
            return WorkbookPlan.model_validate_json(content)
        except Exception as exc:  # noqa: BLE001 - malformed structured output
            raise WorkbookBuildError(
                "The workbook data could not be read. Try again."
            ) from exc
    raise WorkbookBuildError("The workbook builder returned no data. Try again.")


def _has_workbook_content(data: WorkbookPlan) -> bool:
    return bool(
        data.overview.destination.strip()
        or data.activities
        or data.budget
        or data.bookings
        or data.stays
        or data.transport
        or data.checklist
    )


def execute_workbook_build(agent: Any, brief: str, plan: str) -> WorkbookPlan:
    """Extract structured workbook data from an approved plan."""
    try:
        response = agent.run(workbook_prompt(brief, plan))
    except Exception as exc:  # noqa: BLE001 - surface a user-safe domain error
        logger.exception("Workbook extraction failed")
        raise WorkbookBuildError(_safe_error_message(exc)) from exc

    data = _coerce_workbook_plan(getattr(response, "content", None))
    if not _has_workbook_content(data):
        raise WorkbookBuildError(
            "The plan did not contain enough detail to build a workbook."
        )
    return data


@contextmanager
def _trace_span(
    client: Any,
    brief: str,
    effort: str,
    session_id: str,
    *,
    name: str = "Travel planning",
    tags: list[str] | None = None,
    metadata: dict[str, str] | None = None,
):
    if client is None:
        yield
        return

    raw_title = " ".join(brief.split())[:120]
    title = raw_title.encode("ascii", "ignore").decode().strip() or "trip"
    with ExitStack() as stack:
        try:
            stack.enter_context(
                client.start_as_current_observation(name=name, as_type="span")
            )
            stack.enter_context(
                propagate_attributes(
                    trace_name=f"Travel plan - {title}",
                    session_id=session_id,
                    user_id="local-traveler",
                    tags=tags or ["travel-planner", effort.lower(), "manager-review"],
                    metadata=metadata
                    or {"effort": effort, "workflow": "parallel-research-loop"},
                )
            )
        except Exception:  # noqa: BLE001 - tracing must never block planning
            logger.exception("Langfuse tracing setup failed")
        yield


def _get_langfuse() -> Any:
    try:
        from .runtime import get_langfuse

        return get_langfuse()
    except Exception:  # noqa: BLE001 - tracing is optional
        logger.exception("Could not initialize Langfuse")
        return None


def _flush(client: Any) -> None:
    if client is None:
        return
    try:
        client.flush()
    except Exception:  # noqa: BLE001 - flushing is best effort
        logger.exception("Could not flush Langfuse")


def run_workflow(
    brief: str,
    effort: str,
    session_id: str,
    on_progress: Any = None,
) -> PlanRunResult:
    """Build the workflow, run it with optional tracing, and flush the trace."""
    load_environment()
    workflow = build_workflow(effort)
    client = _get_langfuse()
    try:
        with _trace_span(client, brief, effort, session_id):
            return execute_workflow(workflow, brief, session_id, on_progress)
    except WorkflowExecutionError:
        raise
    except Exception as exc:  # noqa: BLE001 - do not echo provider details in the UI
        logger.exception("Workflow failed")
        raise PlannerError(_safe_error_message(exc)) from exc
    finally:
        _flush(client)


def run_refinement(
    plan: str,
    brief: str,
    feedback: str,
    effort: str,
    session_id: str,
    on_progress: Any = None,
) -> str:
    """Apply traveler feedback to an existing plan with optional tracing."""
    load_environment()
    agent = build_refiner(effort)
    client = _get_langfuse()
    try:
        with _trace_span(client, f"Refine: {brief}", effort, session_id):
            if on_progress is not None:
                on_progress(ProgressUpdate("Revising your plan", "active"))
            revised = execute_refinement(agent, brief, plan, feedback)
            if on_progress is not None:
                on_progress(ProgressUpdate("Revision ready", "done"))
            return revised
    except RefinementError:
        raise
    except Exception as exc:  # noqa: BLE001 - do not echo provider details in the UI
        logger.exception("Refinement failed")
        raise RefinementError(_safe_error_message(exc)) from exc
    finally:
        _flush(client)


def run_workbook_build(
    plan: str,
    brief: str,
    effort: str,
    session_id: str,
) -> WorkbookPlan:
    """Build structured workbook data from a plan with optional tracing."""
    load_environment()
    agent = build_workbook_structurer(effort)
    client = _get_langfuse()
    try:
        with _trace_span(
            client,
            f"Workbook: {brief}",
            effort,
            session_id,
            name="Workbook export",
            tags=["travel-planner", effort.lower(), "excel-export"],
            metadata={"effort": effort, "workflow": "excel-workbook"},
        ):
            return execute_workbook_build(agent, brief, plan)
    except WorkbookBuildError:
        raise
    except Exception as exc:  # noqa: BLE001 - do not echo provider details in the UI
        logger.exception("Workbook build failed")
        raise WorkbookBuildError(_safe_error_message(exc)) from exc
    finally:
        _flush(client)
