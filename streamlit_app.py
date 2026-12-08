"""Travel Planner — single-page Streamlit entry point."""

from __future__ import annotations

import streamlit as st

from travelplanner import session, ui
from travelplanner.config import load_environment
from travelplanner.logging_config import setup_logging
from travelplanner.models import MODEL_LABEL
from travelplanner.runtime import get_langfuse
from travelplanner.views import brief, plan, sidebar

st.set_page_config(
    page_title="Travel Planner",
    page_icon=":material/flight_takeoff:",
    layout="wide",
)

load_environment()
setup_logging()
session.init_session_state()
langfuse = get_langfuse()

sidebar.render()

st.title("Plan a trip that fits.")
st.caption(
    "Parallel research, a practical itinerary, and a manager review before the plan reaches you."
)
ui.render_header_badges(
    st.session_state[session.EFFORT],
    len(session.get_plans()),
    tracing_on=langfuse is not None,
)

if session.get_active_plan() is None:
    brief.render()
else:
    plan.render()

st.caption(f"{MODEL_LABEL} · Parallel research + manager review · Session-only history")
