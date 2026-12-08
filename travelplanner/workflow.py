"""Per-run Agno workflow for travel research, drafting, and review."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from agno.agent import Agent
from agno.run import RunContext
from agno.workflow import Loop, Parallel, Step, StepInput, StepOutput, Workflow
from pydantic import BaseModel

from .agents import build_critic, build_planner, build_research_agents
from .config import MAX_PLAN_ITERATIONS
from .prompts import (
    activities_prompt,
    critique_prompt,
    destination_prompt,
    planner_prompt,
    stays_prompt,
)
from .schemas import FinalPlan

logger = logging.getLogger(__name__)

STATE_BRIEF = "brief"
STATE_RESEARCH = "research"
STATE_RESEARCH_ERRORS = "research_errors"
STATE_RESEARCH_BRIEF = "research_brief"
STATE_DRAFT = "draft"
STATE_CRITIQUE = "critique"
STATE_APPROVED = "approved"
STATE_ITERATIONS = "iterations"

_PROMPT_BUILDERS = {
    "destination": destination_prompt,
    "stays": stays_prompt,
    "activities": activities_prompt,
}


def _state(step_input: StepInput, run_context: RunContext | None = None) -> dict[str, Any]:
    """Return the run-scoped state.

    Agno 3.x passes session state through ``RunContext``. The fallback keeps
    direct unit tests (which only provide a workflow session) working.
    """
    if run_context is not None:
        if run_context.session_state is None:
            run_context.session_state = {}
        return run_context.session_state

    session = step_input.workflow_session
    if session is not None:
        data = getattr(session, "session_data", None)
        if isinstance(data, dict) and isinstance(data.get("session_state"), dict):
            return data["session_state"]
        legacy = getattr(session, "session_state", None)
        if isinstance(legacy, dict):
            return legacy
    return {}


def _brief(step_input: StepInput, state: dict[str, Any]) -> str:
    return state.get(STATE_BRIEF) or step_input.get_input_as_string() or ""


def format_research(title: str, result: BaseModel | dict) -> str:
    """Render a structured research result as readable Markdown."""
    if isinstance(result, BaseModel):
        data = result.model_dump()
    elif isinstance(result, dict):
        data = result
    else:
        return f"## {title}\n{result}"

    parts = [f"## {title}"]
    for key, value in data.items():
        if value in (None, "", [], {}):
            continue
        label = key.replace("_", " ").title()
        parts.append(f"### {label}\n{value}")
    return "\n\n".join(parts)


def seed_state(step_input: StepInput, run_context: RunContext | None = None) -> StepOutput:
    """Create the per-run state before parallel research starts."""
    brief = step_input.get_input_as_string() or ""
    state = _state(step_input, run_context)
    state.update(
        {
            STATE_BRIEF: brief,
            STATE_RESEARCH: {},
            STATE_RESEARCH_ERRORS: [],
            STATE_RESEARCH_BRIEF: "",
            STATE_DRAFT: "",
            STATE_CRITIQUE: None,
            STATE_APPROVED: False,
            STATE_ITERATIONS: 0,
        }
    )
    return StepOutput(content=brief)


def make_research_step(agent: Agent, research_key: str, title: str) -> Callable[..., StepOutput]:
    """Build one parallel research step that never aborts the workflow."""
    build_prompt = _PROMPT_BUILDERS.get(research_key, destination_prompt)

    def run(step_input: StepInput, run_context: RunContext | None = None) -> StepOutput:
        state = _state(step_input, run_context)
        research = state.setdefault(STATE_RESEARCH, {})
        errors = state.setdefault(STATE_RESEARCH_ERRORS, [])
        brief = _brief(step_input, state)
        try:
            response = agent.run(build_prompt(brief))
            content = response.content
            if content is None or (isinstance(content, str) and not content.strip()):
                raise ValueError("The research agent returned an empty response.")
            formatted = format_research(title, content)
        except Exception as exc:  # noqa: BLE001 - partial research is recoverable
            logger.exception("%s failed", title)
            errors.append(f"{title}: {exc}")
            formatted = f"Research unavailable: {title}. ({exc})"

        research[research_key] = formatted
        return StepOutput(content=formatted)

    return run


def synthesize_research(step_input: StepInput, run_context: RunContext | None = None) -> StepOutput:
    """Join all research outputs into one brief for the planner."""
    state = _state(step_input, run_context)
    research = state.get(STATE_RESEARCH) or {}
    parts = ["# Research brief"]
    for key in ("destination", "stays", "activities"):
        content = research.get(key)
        if content:
            parts.append(str(content))

    errors = state.get(STATE_RESEARCH_ERRORS) or []
    if errors:
        warning_lines = "\n".join(f"- {error}" for error in errors)
        parts.append(f"## Research warnings\n{warning_lines}")

    brief = "\n\n".join(parts)
    state[STATE_RESEARCH_BRIEF] = brief
    return StepOutput(content=brief)


def make_draft_step(planner: Agent) -> Callable[..., StepOutput]:
    """Build the planner step used on the first draft and each revision."""

    def run(step_input: StepInput, run_context: RunContext | None = None) -> StepOutput:
        state = _state(step_input, run_context)
        iteration = int(state.get(STATE_ITERATIONS, 0)) + 1
        prompt = planner_prompt(
            _brief(step_input, state),
            state.get(STATE_RESEARCH_BRIEF) or "",
            previous_draft=state.get(STATE_DRAFT) or None,
            critique=state.get(STATE_CRITIQUE),
            iteration=iteration,
        )
        response = planner.run(prompt)
        draft = str(response.content or "").strip()
        if not draft:
            raise ValueError("The planner returned an empty draft.")
        state[STATE_ITERATIONS] = iteration
        state[STATE_DRAFT] = draft
        return StepOutput(content=draft)

    return run


def make_critique_step(critic: Agent) -> Callable[..., StepOutput]:
    """Build the manager review step and store a JSON-safe critique."""

    def run(step_input: StepInput, run_context: RunContext | None = None) -> StepOutput:
        state = _state(step_input, run_context)
        iteration = int(state.get(STATE_ITERATIONS, 0))
        prompt = critique_prompt(
            _brief(step_input, state),
            state.get(STATE_DRAFT) or "",
            iteration,
            max_iterations=MAX_PLAN_ITERATIONS,
        )
        response = critic.run(prompt)
        critique = _as_critique_dict(response.content)
        state[STATE_CRITIQUE] = critique
        state[STATE_APPROVED] = _is_approved_value(critique.get("is_approved"))
        return StepOutput(content=critique)

    return run


def _is_approved_value(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "approved"}
    return False


def _as_critique_dict(content: Any) -> dict[str, Any]:
    if isinstance(content, BaseModel):
        return content.model_dump()
    if isinstance(content, dict):
        return content
    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError, TypeError:
            parsed = None
        if isinstance(parsed, dict):
            return parsed
        return {
            "is_approved": False,
            "overall_assessment": content,
            "specific_feedback": content,
            "improvement_suggestions": "",
        }
    return {
        "is_approved": False,
        "overall_assessment": str(content),
        "specific_feedback": "",
        "improvement_suggestions": "",
    }


def approved_from_outputs(outputs: list[StepOutput]) -> bool:
    """Loop end condition: break only when the critic approved the latest draft."""
    if not outputs:
        return False

    content = outputs[-1].content
    if isinstance(content, BaseModel):
        return _is_approved_value(getattr(content, "is_approved", False))
    if isinstance(content, dict):
        return _is_approved_value(content.get("is_approved"))
    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError, TypeError:
            return False
        return _is_approved_value(parsed.get("is_approved")) if isinstance(parsed, dict) else False
    return False


def finalize_plan(step_input: StepInput, run_context: RunContext | None = None) -> StepOutput:
    """Return the latest draft with its review metadata; no extra LLM call."""
    state = _state(step_input, run_context)
    return StepOutput(
        content=FinalPlan(
            plan=state.get(STATE_DRAFT) or "No plan was generated.",
            approved=bool(state.get(STATE_APPROVED, False)),
            iterations=int(state.get(STATE_ITERATIONS, 0)),
            critique=state.get(STATE_CRITIQUE),
            research=dict(state.get(STATE_RESEARCH) or {}),
            research_errors=list(state.get(STATE_RESEARCH_ERRORS) or []),
        )
    )


def build_workflow(effort: str) -> Workflow:
    """Assemble the research, draft, review, and finalize workflow."""
    research = build_research_agents(effort)
    planner = build_planner(effort)
    critic = build_critic(effort)

    return Workflow(
        name="Travel planning workflow",
        description=(
            "Parallel destination, stay, and activity research; an itinerary "
            "planner; a manager review loop; and a final approved plan."
        ),
        steps=[
            Step(name="Seed plan state", executor=seed_state),
            Parallel(
                Step(
                    name="Research destination",
                    executor=make_research_step(
                        research.destination, "destination", "Destination research"
                    ),
                ),
                Step(
                    name="Find stays",
                    executor=make_research_step(research.stays, "stays", "Stay research"),
                ),
                Step(
                    name="Research activities",
                    executor=make_research_step(
                        research.activities, "activities", "Activities research"
                    ),
                ),
                name="Research team",
            ),
            Step(name="Synthesize research", executor=synthesize_research),
            Loop(
                name="Manager review loop",
                steps=[
                    Step(
                        name="Draft plan",
                        executor=make_draft_step(planner),
                        max_retries=1,
                    ),
                    Step(
                        name="Manager review",
                        executor=make_critique_step(critic),
                        max_retries=1,
                    ),
                ],
                max_iterations=MAX_PLAN_ITERATIONS,
                end_condition=approved_from_outputs,
            ),
            Step(name="Finalize plan", executor=finalize_plan),
        ],
    )
