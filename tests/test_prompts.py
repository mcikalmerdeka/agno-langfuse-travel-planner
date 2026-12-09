from travelplanner.prompts import (
    WORKBOOK_STRUCTURER_INSTRUCTIONS,
    activities_prompt,
    critique_prompt,
    destination_prompt,
    planner_prompt,
    refine_prompt,
    stays_prompt,
    workbook_prompt,
)


def test_research_prompts_include_brief():
    for prompt in (
        destination_prompt("Kyoto in spring"),
        stays_prompt("Kyoto in spring"),
        activities_prompt("Kyoto in spring"),
    ):
        assert "Kyoto in spring" in prompt
        assert "Search" in prompt or "search" in prompt


def test_planner_prompt_includes_research_draft_and_critique():
    text = planner_prompt(
        "Kyoto in spring",
        "RESEARCH BRIEF",
        previous_draft="OLD DRAFT",
        critique={"specific_feedback": "Add a rest afternoon"},
        iteration=2,
    )
    assert "Kyoto in spring" in text
    assert "RESEARCH BRIEF" in text
    assert "OLD DRAFT" in text
    assert "Add a rest afternoon" in text
    assert "{revision_iteration}" not in text


def test_critique_prompt_marks_final_review():
    first = critique_prompt("Kyoto", "DRAFT", iteration=1)
    final = critique_prompt("Kyoto", "DRAFT", iteration=2)
    assert "DRAFT" in first and "DRAFT" in final
    assert "final" in final.lower()


def test_critique_prompt_respects_max_iterations():
    text = critique_prompt("Kyoto", "DRAFT", iteration=2, max_iterations=3)
    assert "final" not in text.lower()


def test_refine_prompt_includes_plan_and_feedback():
    text = refine_prompt("Kyoto", "# Plan\nDay 1", "Make day 1 quieter")
    assert "# Plan" in text
    assert "Make day 1 quieter" in text
    assert "full revised plan" in text.lower()


def test_workbook_prompt_includes_plan_and_extraction_constraints():
    text = workbook_prompt("Kyoto in spring", "# Plan\nDay 1: temples")
    assert "Kyoto in spring" in text
    assert "Day 1: temples" in text
    assert "do not invent" in text.lower()
    assert "not specified" in text.lower()


def test_workbook_instructions_exclude_summary_rows_and_list_payment_statuses():
    instructions = WORKBOOK_STRUCTURER_INSTRUCTIONS.lower()
    assert "subtotal" in instructions
    assert "grand total" in instructions
    assert "not booked" in instructions
