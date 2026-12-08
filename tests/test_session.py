from travelplanner.session import (
    ACTIVE_PLAN_ID,
    BRIEF_INPUT,
    EFFORT,
    EXAMPLE_CHOICE,
    PLANS,
    RECENT_CHOICE,
    PlanRecord,
    add_plan,
    clear_history,
    get_active_plan,
    init_session_state,
    set_active_plan,
    start_new_trip,
    sync_recent_choice,
    update_plan_text,
)


def record(index: int) -> PlanRecord:
    return PlanRecord(
        id=f"id-{index}",
        brief=f"Brief {index}",
        plan=f"Plan {index}",
        effort="Low",
        approved=True,
        iterations=1,
        critique=None,
        research={},
        research_errors=[],
        created_at="2026-12-08T00:00:00Z",
        trace_id=None,
    )


def test_init_session_state_sets_defaults():
    state = {}
    init_session_state(state)
    assert state[EFFORT] == "Low"
    assert state[PLANS] == []
    assert state[ACTIVE_PLAN_ID] is None


def test_add_plan_caps_history_at_ten():
    state = {}
    init_session_state(state)
    for index in range(12):
        add_plan(record(index), state)
    assert len(state[PLANS]) == 10
    assert state[PLANS][0].id == "id-11"


def test_get_active_plan_returns_selected():
    state = {}
    init_session_state(state)
    add_plan(record(1), state)
    set_active_plan("id-1", state)
    assert get_active_plan(state).id == "id-1"


def test_start_new_trip_clears_active_and_brief():
    state = {}
    init_session_state(state)
    add_plan(record(1), state)
    set_active_plan("id-1", state)
    state[BRIEF_INPUT] = "Kyoto"
    start_new_trip(state)
    assert state[ACTIVE_PLAN_ID] is None
    assert state[BRIEF_INPUT] == ""
    assert len(state[PLANS]) == 1


def test_clear_history_removes_everything():
    state = {}
    init_session_state(state)
    add_plan(record(1), state)
    set_active_plan("id-1", state)
    clear_history(state)
    assert state[PLANS] == []
    assert state[ACTIVE_PLAN_ID] is None


def test_sync_recent_choice_follows_active_plan():
    state = {}
    init_session_state(state)
    add_plan(record(1), state)
    add_plan(record(2), state)
    set_active_plan("id-2", state)
    sync_recent_choice(state)
    assert state[RECENT_CHOICE] == "id-2"

    set_active_plan(None, state)
    sync_recent_choice(state)
    assert state[RECENT_CHOICE] is None


def test_start_new_trip_clears_example_choice():
    state = {}
    init_session_state(state)
    state[EXAMPLE_CHOICE] = "Kyoto · 5 days"
    start_new_trip(state)
    assert state[EXAMPLE_CHOICE] is None


def test_update_plan_text_marks_refined():
    state = {}
    init_session_state(state)
    saved = record(1)
    saved.approved = True
    saved.critique = {"is_approved": True}
    saved.trace_id = "trace-1"
    add_plan(saved, state)
    update_plan_text("id-1", "# Revised", state)
    updated = get_active_plan(state) or state[PLANS][0]
    assert updated.plan == "# Revised"
    assert updated.approved is False
    assert updated.refined is True
    assert updated.critique is None
    assert updated.trace_id is None
