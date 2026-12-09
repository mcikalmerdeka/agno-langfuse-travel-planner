from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_idle_page_renders(monkeypatch):
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    assert not at.exception
    assert any("Describe your trip" in area.label for area in at.text_area)
    assert any("Build my plan" in button.label for button in at.button)


def test_missing_openai_key_disables_run(monkeypatch):
    from travelplanner import config

    real_get_secret = config.get_secret

    def fake_get_secret(name):
        if name == "OPENAI_API_KEY":
            return None
        if name == "TAVILY_API_KEY":
            return "test-tavily-key"
        return real_get_secret(name)

    monkeypatch.setattr(config, "get_secret", fake_get_secret)
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    assert not at.exception
    assert any("OPENAI_API_KEY is not configured" in error.value for error in at.error)
    button = next(button for button in at.button if button.label == "Build my plan")
    assert button.disabled


def test_failed_run_persists_and_can_retry(monkeypatch):
    from travelplanner import runner

    def fail(*args, **kwargs):
        raise runner.PlannerError("OpenAI rejected the API key. Check OPENAI_API_KEY.")

    monkeypatch.setattr(runner, "run_workflow", fail)
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.session_state["brief_input"] = "Kyoto"
    at.run()
    next(button for button in at.button if button.label == "Build my plan").click().run()
    assert any("Could not build the plan" in error.value for error in at.error)

    at.run()
    assert any("Could not build the plan" in error.value for error in at.error)
    next(button for button in at.button if button.label == "Try again").click().run()
    assert not any("Could not build the plan" in error.value for error in at.error)


def test_plan_page_renders():
    from travelplanner.session import ACTIVE_PLAN_ID, PLANS, PlanRecord

    record = PlanRecord(
        id="plan-1",
        brief="A quiet spring trip to Kyoto",
        plan="# Kyoto Plan\n\nDay 1: temples",
        effort="Low",
        approved=True,
        iterations=1,
        critique={
            "is_approved": True,
            "overall_assessment": "Solid",
            "specific_feedback": "None",
            "improvement_suggestions": "None",
        },
        research={"destination": "Temples"},
        research_errors=[],
        created_at="2026-12-08T00:00:00Z",
        trace_id="trace-1",
    )
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.session_state[ACTIVE_PLAN_ID] = record.id
    at.session_state[PLANS] = [record]
    at.run()
    assert not at.exception
    assert any("Kyoto Plan" in md.value for md in at.markdown)
    assert any("Download Markdown" in button.label for button in at.download_button)
    assert any("Download PDF" in button.label for button in at.download_button)
    assert any("Revise plan" in button.label for button in at.button)


def test_pdf_failure_keeps_markdown_download(monkeypatch):
    from travelplanner import export
    from travelplanner.session import ACTIVE_PLAN_ID, PLANS, PlanRecord
    from travelplanner.views import plan

    plan._plan_pdf.clear()
    record = PlanRecord(
        id="plan-pdf-fail",
        brief="A quiet spring trip to Kyoto",
        plan="# Kyoto Plan\n\nDay 1: PDF failure path",
        effort="Low",
        approved=True,
        iterations=1,
        critique={"is_approved": True, "overall_assessment": "Solid"},
        research={"destination": "Temples"},
        research_errors=[],
        created_at="2026-12-08T00:00:00Z",
        trace_id="trace-1",
    )

    def fail(*args, **kwargs):
        raise RuntimeError("Fonts are missing.")

    monkeypatch.setattr(export, "markdown_to_pdf", fail)
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.session_state[ACTIVE_PLAN_ID] = record.id
    at.session_state[PLANS] = [record]
    at.run()

    assert any("Could not build the PDF" in error.value for error in at.error)
    assert any(button.label == "Download Markdown" for button in at.download_button)
    pdf_button = next(
        button for button in at.download_button if button.label == "Download PDF"
    )
    assert pdf_button.disabled


def test_refine_failure_keeps_plan(monkeypatch):
    from travelplanner import runner
    from travelplanner.session import ACTIVE_PLAN_ID, PLANS, PlanRecord

    record = PlanRecord(
        id="plan-refine",
        brief="A quiet spring trip to Kyoto",
        plan="# Kyoto Plan\n\nDay 1: temples",
        effort="Low",
        approved=True,
        iterations=1,
        critique={"is_approved": True, "overall_assessment": "Solid"},
        research={"destination": "Temples"},
        research_errors=[],
        created_at="2026-12-08T00:00:00Z",
        trace_id="trace-1",
    )

    def fail(*args, **kwargs):
        raise runner.RefinementError("OpenAI rejected the API key. Check OPENAI_API_KEY.")

    monkeypatch.setattr(runner, "run_refinement", fail)
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.session_state[ACTIVE_PLAN_ID] = record.id
    at.session_state[PLANS] = [record]
    at.run()

    area = next(area for area in at.text_area if area.label == "What should change?")
    area.input("Make day 1 quieter")
    next(button for button in at.form_submit_button if button.label == "Revise plan").click().run()
    assert any("Kyoto Plan" in md.value for md in at.markdown)
    assert any("Could not revise the plan" in error.value for error in at.error)
