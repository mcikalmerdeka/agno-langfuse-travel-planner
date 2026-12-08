from travelplanner.session import PlanRecord
from travelplanner.ui import critique_markdown, plan_download_markdown, short_brief


def make_record():
    return PlanRecord(
        id="id-1",
        brief="A quiet spring trip to Kyoto",
        plan="# Kyoto\n\nDay 1",
        effort="Medium",
        approved=False,
        iterations=2,
        critique={
            "is_approved": False,
            "overall_assessment": "Nearly there",
            "specific_feedback": "Add rest",
            "improvement_suggestions": "Slow down day 2",
        },
        research={"destination": "Temples"},
        research_errors=["stays failed"],
        created_at="2026-12-08T00:00:00Z",
        trace_id="abc123",
    )


def test_short_brief_truncates():
    assert short_brief("x" * 100, limit=10) == "x" * 10 + "…"
    assert short_brief("short", limit=10) == "short"


def test_plan_download_contains_metadata_and_plan():
    text = plan_download_markdown(make_record())
    assert "# Kyoto" in text
    assert "Medium" in text
    assert "Best effort" in text
    assert "A quiet spring trip to Kyoto" in text


def test_plan_download_shows_refined_status():
    record = make_record()
    record.refined = True
    text = plan_download_markdown(record)
    assert "Refined" in text
    assert "Best effort" not in text


def test_critique_markdown_handles_none():
    assert critique_markdown(None) == "No manager review was recorded."
