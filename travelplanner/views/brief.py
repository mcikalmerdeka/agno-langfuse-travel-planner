"""Idle state: trip brief, examples, and the inline planning run."""

from __future__ import annotations

import time
from datetime import datetime, timezone

import streamlit as st

from travelplanner import runner, session, ui
from travelplanner.config import has_openai_key, has_tavily_key
from travelplanner.runner import ProgressUpdate

EXAMPLES = {
    "Kyoto · 5 days": (
        "Plan a 5-day spring trip to Kyoto for a solo traveler interested in temples, "
        "local food, and quiet neighborhoods. Mid-range budget."
    ),
    "Paris · romantic": (
        "Plan a 7-day romantic trip to Paris for a couple, with museums, long walks, "
        "and a few memorable dinners. Luxury budget."
    ),
    "Tokyo · family": (
        "Plan a 4-day family trip to Tokyo with two children aged 8 and 10. Include "
        "kid-friendly activities, theme parks, and safe places to stay."
    ),
    "Istanbul · culture": (
        "Plan a 6-day cultural trip to Istanbul focused on history, architecture, and "
        "authentic Turkish food. Mid-range budget."
    ),
    "Thailand · backpacking": (
        "Plan a 10-day backpacking route through Thailand — Bangkok, Chiang Mai, and "
        "the islands — focused on street food, temples, and beaches."
    ),
}


def _fill_example() -> None:
    selected = st.session_state.get(session.EXAMPLE_CHOICE)
    if selected:
        st.session_state[session.BRIEF_INPUT] = EXAMPLES[selected]


def _run_plan() -> None:
    brief = st.session_state.get(session.BRIEF_INPUT, "").strip()
    if not brief:
        st.warning("Describe your trip before building a plan.")
        return

    effort = st.session_state[session.EFFORT]
    session_id = st.session_state[session.SESSION_ID]
    updates: list[ProgressUpdate] = []
    record: session.PlanRecord | None = None
    error: Exception | None = None

    st.session_state[session.RUN_STATUS] = "running"
    st.session_state[session.RUN_ERROR] = ""
    started_at = time.monotonic()

    with st.status("Planning your trip…", expanded=True) as status:
        placeholder = st.empty()

        def on_progress(update: ProgressUpdate) -> None:
            updates.append(update)
            with placeholder.container():
                ui.render_progress(updates)
            elapsed = time.monotonic() - started_at
            status.update(label=f"{update.label} · {elapsed:.0f}s")

        try:
            result = runner.run_workflow(brief, effort, session_id, on_progress)
            record = session.PlanRecord(
                id=session.next_plan_id(),
                brief=brief,
                plan=result.plan,
                effort=effort,
                approved=result.approved,
                iterations=result.iterations,
                critique=result.critique,
                research=result.research,
                research_errors=result.research_errors,
                created_at=datetime.now(timezone.utc).isoformat(),
                trace_id=result.trace_id,
            )
            elapsed = time.monotonic() - started_at
            status.update(label=f"Plan ready · {elapsed:.0f}s", state="complete")
        except Exception as exc:  # noqa: BLE001 - show a user-safe message
            error = exc
            status.update(label="Planning failed", state="error")

    if error is not None:
        st.session_state[session.RUN_STATUS] = "error"
        st.session_state[session.RUN_ERROR] = str(error)
        st.error(f"Could not build the plan: {error}")
        return

    if record is not None:
        session.add_plan(record)
        session.set_active_plan(record.id)
        st.session_state[session.RUN_STATUS] = "idle"
        st.rerun()


def render() -> None:
    run_status = st.session_state.get(session.RUN_STATUS)
    run_error = st.session_state.get(session.RUN_ERROR)
    if run_status == "error" and run_error:
        st.error(f"Could not build the plan: {run_error}")
        if st.button("Try again", icon=":material/refresh:"):
            st.session_state[session.RUN_STATUS] = "idle"
            st.session_state[session.RUN_ERROR] = ""
            st.rerun()

    st.subheader("Describe your trip")
    st.caption(
        "Three researchers gather current information, a planner writes the "
        "itinerary, and a manager reviews it before you see the plan."
    )

    with st.container(border=True):
        st.text_area(
            "Describe your trip",
            key=session.BRIEF_INPUT,
            height=180,
            placeholder=(
                "Example: Plan a 5-day spring trip to Kyoto for a solo traveler "
                "interested in temples, local food, and quiet neighborhoods. "
                "Mid-range budget."
            ),
        )
        st.pills(
            "Try an example",
            list(EXAMPLES),
            key=session.EXAMPLE_CHOICE,
            label_visibility="collapsed",
            on_change=_fill_example,
        )
        st.caption("Research usually takes 2–4 minutes. Higher effort is slower.")

        missing_openai = not has_openai_key()
        missing_tavily = not has_tavily_key()
        if missing_openai:
            st.error("OPENAI_API_KEY is not configured, so the planner cannot run.")
            st.code("OPENAI_API_KEY=sk-...", language="bash")
        if missing_tavily:
            st.error("TAVILY_API_KEY is not configured, so research cannot run.")
            st.code("TAVILY_API_KEY=tvly-...", language="bash")

        if st.button(
            "Build my plan",
            type="primary",
            icon=":material/auto_awesome:",
            width="stretch",
            disabled=missing_openai or missing_tavily,
        ):
            _run_plan()
