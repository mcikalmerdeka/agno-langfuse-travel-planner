"""Session-state keys, plan records, and history helpers."""

from __future__ import annotations

from collections.abc import MutableMapping
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import streamlit as st

from .config import DEFAULT_EFFORT, MAX_PLAN_HISTORY

SESSION_ID = "session_id"
EFFORT = "effort"
BRIEF_INPUT = "brief_input"
ACTIVE_PLAN_ID = "active_plan_id"
PLANS = "plans"
RUN_STATUS = "run_status"
RUN_ERROR = "run_error"
RECENT_CHOICE = "recent_choice"
EXAMPLE_CHOICE = "example_choice"

State = MutableMapping[str, Any]


@dataclass
class PlanRecord:
    id: str
    brief: str
    plan: str
    effort: str
    approved: bool
    iterations: int
    critique: dict | None
    research: dict[str, str]
    research_errors: list[str]
    created_at: str
    trace_id: str | None
    refined: bool = False


def _state(state: State | None = None) -> State:
    return state if state is not None else st.session_state


def next_plan_id() -> str:
    return uuid4().hex


def init_session_state(state: State | None = None) -> None:
    """Create every app-level session key exactly once."""
    state = _state(state)
    state.setdefault(SESSION_ID, uuid4().hex)
    state.setdefault(EFFORT, DEFAULT_EFFORT)
    state.setdefault(BRIEF_INPUT, "")
    state.setdefault(ACTIVE_PLAN_ID, None)
    state.setdefault(PLANS, [])
    state.setdefault(RUN_STATUS, "idle")
    state.setdefault(RUN_ERROR, "")
    state.setdefault(RECENT_CHOICE, None)
    state.setdefault(EXAMPLE_CHOICE, None)


def add_plan(record: PlanRecord, state: State | None = None) -> None:
    """Add a plan at the front and keep only the newest records."""
    state = _state(state)
    plans = state.setdefault(PLANS, [])
    plans.insert(0, record)
    del plans[MAX_PLAN_HISTORY:]


def get_plans(state: State | None = None) -> list[PlanRecord]:
    return list(_state(state).get(PLANS) or [])


def get_active_plan(state: State | None = None) -> PlanRecord | None:
    state = _state(state)
    active_id = state.get(ACTIVE_PLAN_ID)
    if not active_id:
        return None
    for plan in state.get(PLANS) or []:
        if plan.id == active_id:
            return plan
    return None


def set_active_plan(plan_id: str | None, state: State | None = None) -> None:
    _state(state)[ACTIVE_PLAN_ID] = plan_id


def start_new_trip(state: State | None = None) -> None:
    """Return to the brief without deleting history."""
    state = _state(state)
    state[ACTIVE_PLAN_ID] = None
    state[BRIEF_INPUT] = ""
    state[EXAMPLE_CHOICE] = None
    state[RUN_STATUS] = "idle"
    state[RUN_ERROR] = ""


def sync_recent_choice(state: State | None = None) -> None:
    """Keep the sidebar selector aligned with the active plan."""
    state = _state(state)
    options = {record.id for record in state.get(PLANS) or []}
    active_id = state.get(ACTIVE_PLAN_ID)
    state[RECENT_CHOICE] = active_id if active_id in options else None


def clear_history(state: State | None = None) -> None:
    state = _state(state)
    state[PLANS] = []
    state[ACTIVE_PLAN_ID] = None
    state[RUN_STATUS] = "idle"
    state[RUN_ERROR] = ""


def update_plan_text(plan_id: str, plan: str, state: State | None = None) -> None:
    """Replace the plan text and mark it as refined but not re-reviewed."""
    for record in _state(state).get(PLANS) or []:
        if record.id == plan_id:
            record.plan = plan
            record.approved = False
            record.refined = True
            record.critique = None
            record.trace_id = None
            return


def format_plan_option(record: PlanRecord) -> str:
    brief = " ".join(record.brief.split())
    return f"{brief[:50]} · {record.effort}"
