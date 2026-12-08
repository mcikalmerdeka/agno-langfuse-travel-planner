"""Global sidebar controls and About content."""

from __future__ import annotations

import streamlit as st

from travelplanner import session
from travelplanner.config import (
    has_langfuse_keys,
    has_openai_key,
    has_tavily_key,
    tracing_disabled,
)
from travelplanner.models import EFFORT_LEVELS, MODEL_LABEL
from travelplanner.runtime import get_langfuse


def _load_recent_plan() -> None:
    selected = st.session_state.get(session.RECENT_CHOICE)
    if selected:
        session.set_active_plan(selected)


def _open_reset_dialog() -> None:
    @st.dialog("Reset session history")
    def confirm() -> None:
        st.warning("This clears every plan in this browser session. It cannot be undone.")
        left, right = st.columns(2)
        if left.button("Reset history", type="primary", width="stretch"):
            session.clear_history()
            st.rerun()
        if right.button("Cancel", width="stretch"):
            st.rerun()

    confirm()


def render() -> None:
    with st.sidebar:
        st.header("Configuration")
        st.badge(MODEL_LABEL, icon=":material/model_training:", color="blue")
        st.segmented_control(
            "Reasoning effort",
            EFFORT_LEVELS,
            key=session.EFFORT,
            required=True,
        )
        st.caption("Higher effort is slower and costs more.")

        st.space("small")
        if st.button("New trip", icon=":material/add:", width="stretch"):
            session.start_new_trip()
            st.rerun()

        plans = session.get_plans()
        if plans:
            options = [record.id for record in plans]
            labels = {record.id: session.format_plan_option(record) for record in plans}
            session.sync_recent_choice()
            st.selectbox(
                "Recent plans",
                options,
                key=session.RECENT_CHOICE,
                index=None,
                placeholder="Open a recent plan…",
                format_func=lambda plan_id: labels[plan_id],
                on_change=_load_recent_plan,
            )
            if st.button(
                "Reset history",
                icon=":material/delete_sweep:",
                type="tertiary",
                width="stretch",
            ):
                _open_reset_dialog()
        else:
            st.caption("No plans yet. Your session history will appear here.")

        st.space("small")
        with st.expander("About", icon=":material/info:"):
            st.markdown(
                "**GPT-6 Luna** with None / Low / Medium / High reasoning effort.\n\n"
                "Three researchers gather destination, stay, and activity information "
                "in parallel. A planner writes the itinerary, and a manager reviews it "
                "before you see the plan."
            )
            st.caption("Plans are session-only and disappear when this tab closes.")
            if get_langfuse() is not None:
                st.caption("Langfuse tracing is on.")
            elif tracing_disabled():
                st.caption("Langfuse tracing is disabled by TRAVELPLANNER_DISABLE_TRACING.")
            elif not has_langfuse_keys():
                st.caption(
                    "Langfuse tracing is off: add LANGFUSE_PUBLIC_KEY and "
                    "LANGFUSE_SECRET_KEY to enable it."
                )
            else:
                st.caption("Langfuse tracing is off; check the Langfuse credentials and host.")
            missing = []
            if not has_openai_key():
                missing.append("OPENAI_API_KEY")
            if not has_tavily_key():
                missing.append("TAVILY_API_KEY")
            if missing:
                st.warning(f"Missing credentials: {', '.join(missing)}")
