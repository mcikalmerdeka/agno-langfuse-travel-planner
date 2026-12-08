"""Shared presentation helpers for the travel planner."""

from __future__ import annotations

import streamlit as st

from .models import MODEL_LABEL
from .runner import ProgressUpdate
from .session import PlanRecord


def short_brief(brief: str, limit: int = 60) -> str:
    """Collapse whitespace and truncate a brief for labels."""
    text = " ".join(brief.split())
    if len(text) <= limit:
        return text
    return text[:limit] + "…"


def plan_status_label(record: PlanRecord) -> str:
    if record.approved:
        return "Manager approved"
    if record.refined:
        return "Refined — not re-reviewed"
    return "Best effort — further changes requested"


def plan_download_markdown(record: PlanRecord) -> str:
    """Build the Markdown payload for the download button."""
    status = plan_status_label(record)
    return (
        "# Travel plan\n\n"
        f"**Brief:** {record.brief}\n\n"
        f"**Effort:** {record.effort}\n\n"
        f"**Status:** {status}\n\n"
        f"**Drafts:** {record.iterations}\n\n"
        f"**Created:** {record.created_at}\n\n"
        f"**Langfuse trace:** {record.trace_id or 'not recorded'}\n\n"
        "---\n\n"
        f"{record.plan}\n"
    )


def critique_markdown(critique: dict | None) -> str:
    """Render a structured manager review."""
    if not critique:
        return "No manager review was recorded."

    decision = "Approved" if critique.get("is_approved") else "Changes requested"
    parts = [f"**Decision:** {decision}"]
    fields = (
        ("overall_assessment", "Overall assessment"),
        ("specific_feedback", "Specific feedback"),
        ("improvement_suggestions", "Improvement suggestions"),
    )
    for key, label in fields:
        value = critique.get(key)
        if value:
            parts.append(f"**{label}:** {value}")
    return "\n\n".join(parts)


def render_header_badges(effort: str, plans_count: int, tracing_on: bool) -> None:
    with st.container(horizontal=True):
        st.badge(MODEL_LABEL, icon=":material/model_training:", color="blue")
        st.badge(f"Effort: {effort}", icon=":material/psychology:", color="violet")
        st.badge("Manager review", icon=":material/fact_check:", color="green")
        if plans_count:
            st.badge(
                f"{plans_count} saved plan{'s' if plans_count != 1 else ''}",
                icon=":material/bookmarks:",
                color="gray",
            )
    st.caption("Langfuse tracing on" if tracing_on else "Langfuse tracing off")


def render_plan_header(record: PlanRecord) -> None:
    with st.container(horizontal=True):
        st.badge(f"Effort: {record.effort}", icon=":material/psychology:", color="blue")
        if record.approved:
            st.badge("Manager approved", icon=":material/verified:", color="green")
        elif record.refined:
            st.badge("Refined — not re-reviewed", icon=":material/edit:", color="orange")
        else:
            st.badge("Best effort", icon=":material/pending:", color="orange")
        st.badge(
            f"{record.iterations} draft{'s' if record.iterations != 1 else ''}",
            icon=":material/edit_note:",
            color="gray",
        )
    if record.trace_id:
        st.caption(f"Langfuse trace: {record.trace_id}")


def render_progress(updates: list[ProgressUpdate]) -> None:
    icons = {
        "active": ":material/pending:",
        "done": ":material/check_circle:",
        "error": ":material/error:",
    }
    for update in updates:
        detail = f" — {update.detail}" if update.detail else ""
        st.markdown(f"{icons[update.state]} {update.label}{detail}")


def render_research_notes(record: PlanRecord) -> None:
    if not record.research and not record.research_errors:
        st.caption("No research notes were recorded.")
        return

    labels = {
        "destination": "Destination research",
        "stays": "Stay research",
        "activities": "Activities research",
    }
    with st.expander("Research notes", icon=":material/library_books:"):
        for key, content in record.research.items():
            with st.expander(labels.get(key, key.replace("_", " ").title())):
                st.markdown(content)
        if record.research_errors:
            st.caption("Research warnings")
            for error in record.research_errors:
                st.warning(error)
