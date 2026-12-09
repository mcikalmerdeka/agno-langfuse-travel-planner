"""Done state: plan, manager review, research notes, export, and refinement."""

from __future__ import annotations

import logging

import streamlit as st

from travelplanner import excel_export, export, runner, session, ui

logger = logging.getLogger(__name__)


def _refine(record: session.PlanRecord, feedback: str) -> None:
    feedback = feedback.strip()
    if not feedback:
        st.warning("Describe what should change before revising the plan.")
        return

    with st.status("Revising your plan…", expanded=True) as status:
        try:
            revised = runner.run_refinement(
                record.plan,
                record.brief,
                feedback,
                record.effort,
                st.session_state[session.SESSION_ID],
            )
            session.update_plan_text(record.id, revised)
            status.update(label="Revision ready", state="complete")
        except Exception as exc:  # noqa: BLE001 - keep the old plan on failure
            status.update(label="Revision failed", state="error")
            st.error(f"Could not revise the plan: {exc}")
            return
    st.rerun()


@st.cache_data(show_spinner=False, max_entries=10)
def _plan_pdf(markdown: str) -> bytes:
    """Render the export sheet once per plan; reruns reuse the cached bytes."""
    return export.markdown_to_pdf(markdown)


def _render_downloads(record: session.PlanRecord) -> None:
    """Offer the same export sheet as Markdown and PDF."""
    plan_markdown = ui.plan_download_markdown(record)
    pdf_error = ""
    try:
        plan_pdf: bytes | None = _plan_pdf(plan_markdown)
    except Exception as exc:  # noqa: BLE001 - the plan must stay usable without PDF
        logger.exception("Could not render the plan PDF")
        plan_pdf = None
        pdf_error = str(exc)

    with st.container(horizontal=True, horizontal_alignment="distribute"):
        st.download_button(
            "Download Markdown",
            data=plan_markdown,
            file_name=f"travel-plan-{record.id[:8]}.md",
            mime="text/markdown",
            icon=":material/description:",
            width="stretch",
        )
        st.download_button(
            "Download PDF",
            data=plan_pdf if plan_pdf is not None else b"",
            file_name=f"travel-plan-{record.id[:8]}.pdf",
            mime="application/pdf",
            icon=":material/picture_as_pdf:",
            width="stretch",
            disabled=plan_pdf is None,
        )
    if pdf_error:
        st.error(f"Could not build the PDF: {pdf_error}")


def _build_workbook(record: session.PlanRecord) -> None:
    with st.status("Building your Excel workbook…", expanded=True) as status:
        try:
            data = runner.run_workbook_build(
                record.plan,
                record.brief,
                record.effort,
                st.session_state[session.SESSION_ID],
            )
            sources = excel_export.extract_source_urls(record.plan)
            payload = excel_export.workbook_to_xlsx(data, sources)
            session.store_workbook(record, payload)
            status.update(label="Excel workbook ready", state="complete")
        except runner.WorkbookBuildError as exc:
            status.update(label="Workbook build failed", state="error")
            st.error(f"Could not build the Excel workbook: {exc}")
            return
        except Exception:  # noqa: BLE001 - the plan must stay usable without Excel
            logger.exception("Could not build the Excel workbook")
            status.update(label="Workbook build failed", state="error")
            st.error("Could not build the Excel workbook. Check the logs and try again.")
            return
    st.rerun()


def _render_workbook(record: session.PlanRecord) -> None:
    st.subheader("Excel planning workbook")
    st.caption(
        "An editable master copy for the itinerary, budget, bookings, and checklist. "
        "Building it uses one extra model call."
    )
    workbook = session.get_workbook(record)
    if workbook is None:
        if st.button(
            "Build Excel workbook",
            icon=":material/table_view:",
            width="stretch",
        ):
            _build_workbook(record)
        return

    with st.container(horizontal=True, horizontal_alignment="distribute"):
        st.download_button(
            "Download Excel",
            data=workbook,
            file_name=f"travel-plan-{record.id[:8]}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            icon=":material/table_view:",
            width="stretch",
        )
        if st.button("Rebuild workbook", icon=":material/refresh:", width="stretch"):
            session.clear_workbook(record.id)
            st.rerun()


def render() -> None:
    record = session.get_active_plan()
    if record is None:
        st.warning("No plan is selected.")
        return

    ui.render_plan_header(record)
    st.markdown(record.plan)
    _render_downloads(record)
    _render_workbook(record)

    with st.form("refine_plan", clear_on_submit=True):
        feedback = st.text_area(
            "What should change?",
            placeholder="Example: Make day 3 quieter and swap the hotel.",
            height=100,
        )
        submitted = st.form_submit_button(
            "Revise plan",
            type="primary",
            icon=":material/edit:",
            width="stretch",
        )
    if submitted:
        _refine(record, feedback)

    with st.expander("Manager review", icon=":material/fact_check:"):
        st.markdown(ui.critique_markdown(record.critique))

    ui.render_research_notes(record)

    if st.button("Plan another trip", icon=":material/add:", type="secondary"):
        session.start_new_trip()
        st.rerun()
