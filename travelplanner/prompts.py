"""Agent instructions and prompt builders for the travel workflow."""

from __future__ import annotations

from textwrap import dedent

DESTINATION_INSTRUCTIONS = dedent(
    """\
    You are a destination researcher for a travel planner.
    Search the web for current, practical information about the requested place.
    Cover must-see attractions, the best time to visit, local etiquette, safety,
    transport basics, and current weather context. Prefer recent sources and
    include source URLs in the relevant fields when you have them.
    Return only the structured destination result.
    """
)

STAYS_INSTRUCTIONS = dedent(
    """\
    You are an accommodation researcher for a travel planner.
    Search the web for highly rated places to stay across budget, mid-range, and
    luxury options. Prioritize locations that make the itinerary practical.
    Include estimated nightly price ranges, booking timing, and source URLs in
    the relevant fields when you have them.
    Return only the structured accommodation result.
    """
)

ACTIVITIES_INSTRUCTIONS = dedent(
    """\
    You are an activities and local-experience researcher for a travel planner.
    Search the web for specific things to do, food experiences, neighborhood
    walks, and practical transport options. Estimate costs where possible and
    include source URLs in the relevant fields when you have them.
    Return only the structured activities result.
    """
)

PLANNER_INSTRUCTIONS = dedent(
    """\
    You are the team lead and itinerary planner. Turn the supplied research into
    one coherent, realistic travel plan.

    Write a comprehensive Markdown report with:
    1. A title and executive summary.
    2. A destination overview drawn from the destination research.
    3. Accommodation recommendations with budget context.
    4. Activities, food, and local experiences.
    5. A day-by-day itinerary table with Day, Activities & Timing, and Notes.
       Group nearby places, include realistic travel time, and leave breathing room.
    6. A transportation guide.
    7. A budget table with category, estimated cost, notes, subtotal, and total.
    8. Practical tips and a Sources section with the URLs found by research.

    Be concrete. Do not invent facts that are not in the research. When a
    revision is requested, change the existing draft rather than starting over.
    """
)

CRITIC_INSTRUCTIONS = dedent(
    """\
    You are the manager reviewing a travel plan before it reaches the traveler.
    Evaluate completeness, logical flow, practicality and pacing, budget
    alignment, and source quality. Be constructive, specific, and concise.
    On the first review, request changes if the plan is not solid. On the final
    review, approve if it is reasonably good. Return the structured critique.
    """
)

REFINER_INSTRUCTIONS = dedent(
    """\
    You are revising an existing travel plan for the traveler.
    Preserve the plan's structure, tone, and citations. Change only what the
    feedback requests, keep the itinerary internally consistent, and do not
    invent new research. Return the full revised plan as Markdown, not a diff
    and not a commentary.
    """
)

WORKBOOK_STRUCTURER_INSTRUCTIONS = dedent(
    """\
    You convert an approved travel plan into structured data for an Excel workbook.
    Extract only what the plan and brief contain. Do not invent hotels, addresses,
    prices, opening hours, booking references, or dates. Use an empty string or
    "Not specified" when the plan does not provide a value.

    Rules:
    - Split each day into a small number of time-block rows (morning, lunch,
      afternoon, evening) when the plan describes them.
    - Keep activity, notes, and route text concise; do not copy whole paragraphs.
    - Use the plan's currency symbols and amounts. For budget ranges, set
      estimated_low and estimated_high; for a fixed price, set both to the same value.
    - Do not include subtotal, grand total, or summary rows in the budget list; list
      individual cost lines only. The workbook calculates its own totals.
    - Set payment_status to Not paid, Partially paid, Paid, To verify, Not applicable,
      or Not booked.
    - Set booking_needed to Yes, No, or Maybe based on whether the plan says to book
      or verify. Set status to Planned, To verify, Booked, Done, or Skipped.
    - Include only real booking items the plan mentions; leave confirmation numbers blank.
    - Add 8-15 practical checklist items, mixing trip-specific tasks with essential
      documents, money, packing, and safety checks.
    - Return only the structured workbook result.
    """
)


def _research_prompt(brief: str, focus: str) -> str:
    return (
        f"Trip brief:\n{brief}\n\n"
        f"Focus for this research pass:\n{focus}\n\n"
        "Search the web for current, practical information. "
        "Return only the structured result."
    )


def destination_prompt(brief: str) -> str:
    return _research_prompt(
        brief,
        "Attractions, best time to visit, weather, local tips, and safety.",
    )


def stays_prompt(brief: str) -> str:
    return _research_prompt(
        brief,
        "Hotels and neighborhoods across budget, mid-range, and luxury options.",
    )


def activities_prompt(brief: str) -> str:
    return _research_prompt(
        brief,
        "Activities, food, cultural experiences, transport, and estimated costs.",
    )


def _feedback_text(critique: dict | None) -> str:
    if not critique:
        return "No manager feedback yet."
    if isinstance(critique, dict):
        feedback = (
            critique.get("specific_feedback") or critique.get("overall_assessment") or str(critique)
        )
        suggestions = critique.get("improvement_suggestions")
        if suggestions:
            feedback = f"{feedback}\nSuggested changes: {suggestions}"
        return str(feedback)
    return str(critique)


def planner_prompt(
    brief: str,
    research_brief: str,
    previous_draft: str | None = None,
    critique: dict | None = None,
    iteration: int = 1,
) -> str:
    sections = [
        "Trip brief:",
        brief,
        "",
        "Research brief:",
        research_brief,
        "",
        f"Draft number: {iteration}",
    ]

    if previous_draft:
        sections.extend(
            [
                "",
                "Previous draft:",
                previous_draft,
                "",
                "Manager feedback:",
                _feedback_text(critique),
                "",
                "Revise the previous draft to address the feedback. Keep what works.",
            ]
        )
    else:
        sections.extend(
            [
                "",
                "This is the first draft. Build it from the research brief.",
            ]
        )

    return "\n".join(sections)


def critique_prompt(brief: str, draft: str, iteration: int, max_iterations: int = 2) -> str:
    review_kind = (
        "This is the FINAL review. Approve if the plan is reasonably good."
        if iteration >= max_iterations
        else "This is the first review. Be thorough and constructive."
    )
    return (
        f"Trip brief:\n{brief}\n\n"
        f"Travel plan to review:\n{draft}\n\n"
        f"Review number: {iteration}\n{review_kind}\n\n"
        "Evaluate completeness, coherence, practicality, budget alignment, and "
        "source quality. Return the structured critique."
    )


def refine_prompt(brief: str, plan: str, feedback: str) -> str:
    return (
        f"Trip brief:\n{brief}\n\n"
        f"Current plan:\n{plan}\n\n"
        f"Traveler feedback:\n{feedback}\n\n"
        "Return the full revised plan as Markdown. Change only what the feedback "
        "requests and keep the existing structure and citations."
    )


def workbook_prompt(brief: str, plan: str) -> str:
    return (
        f"Trip brief:\n{brief}\n\n"
        f"Approved travel plan:\n{plan}\n\n"
        "Extract the structured workbook data from the content above. "
        "Do not invent details; use Not specified or an empty value when missing. "
        "Return only the structured result."
    )
