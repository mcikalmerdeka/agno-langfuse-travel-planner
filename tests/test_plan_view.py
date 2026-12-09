from pathlib import Path

from streamlit.testing.v1 import AppTest

from travelplanner import export
from travelplanner.session import ACTIVE_PLAN_ID, PLANS, PlanRecord
from travelplanner.views import plan

APP_PATH = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_plan_pdf_is_cached_between_reruns(monkeypatch):
    calls: list[str] = []
    real_markdown_to_pdf = export.markdown_to_pdf

    def counting_markdown_to_pdf(markdown: str) -> bytes:
        calls.append(markdown)
        return real_markdown_to_pdf(markdown)

    monkeypatch.setattr(export, "markdown_to_pdf", counting_markdown_to_pdf)
    plan._plan_pdf.clear()

    record = PlanRecord(
        id="plan-cache-test",
        brief="Cache test trip",
        plan="# Cache Test Plan\n\nA unique itinerary for the cache test.",
        effort="Low",
        approved=True,
        iterations=1,
        critique={"is_approved": True, "overall_assessment": "Solid"},
        research={"destination": "Cache test"},
        research_errors=[],
        created_at="2026-12-09T00:00:00Z",
        trace_id="trace-cache",
    )
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.session_state[ACTIVE_PLAN_ID] = record.id
    at.session_state[PLANS] = [record]
    at.run()
    assert not at.exception
    assert len(calls) == 1

    at.run()
    assert not at.exception
    assert len(calls) == 1
