from datetime import date

from investment_agent.domain.allocation_reasons import add_months, changes, needs_reason, reason_states

A = {"deposit": "20", "bond": "5", "gold": "15", "stocks": "55", "crypto": "5"}
B = {**A, "deposit": "30", "stocks": "45"}
NONE = {"up": None, "down": None, "flat": None}


def entry(i, on, phase="down", reviews=()):
    return {"id": i, "on": on, "reason": "x", "changes": [{"phase": phase, "before": A, "after": B}], "reviews": list(reviews)}


def test_only_the_phases_whose_mix_moved_are_changes():
    assert changes({**NONE, "down": A}, {**NONE, "down": B, "up": A}) == [{"phase": "up", "before": None, "after": A}, {"phase": "down", "before": A, "after": B}]
    assert changes({**NONE, "down": A}, {**NONE, "down": {**A, "stocks": "55.00"}}) == []


def test_a_first_mix_needs_no_reason_a_changed_or_cleared_one_does():
    assert not needs_reason(changes(NONE, {**NONE, "down": A}))
    assert needs_reason(changes({**NONE, "down": A}, {**NONE, "down": B})) and needs_reason(changes({**NONE, "down": A}, NONE))


def test_a_reason_comes_due_after_six_months_and_again_when_it_still_holds():
    state = lambda entries, today: {s["id"]: (s["status"], s["due_on"]) for s in reason_states(entries, today=today)}  # noqa: E731
    assert state([entry("a", "2026-08-31")], date(2027, 2, 27))["a"] == ("waiting", "2027-02-28")
    assert state([entry("a", "2026-08-31")], date(2027, 2, 28))["a"] == ("due", "2027-02-28")
    held = entry("a", "2026-08-31", reviews=[{"on": "2027-03-01", "holds": True, "note": ""}])
    assert state([held], date(2027, 3, 2))["a"] == ("waiting", "2027-09-01")
    gone = entry("a", "2026-08-31", reviews=[{"on": "2027-03-01", "holds": False, "note": ""}])
    assert state([gone], date(2028, 3, 2))["a"] == ("no_longer", None)


def test_a_mix_changed_again_closes_the_older_reason():
    got = {s["id"]: s["status"] for s in reason_states([entry("a", "2026-01-01"), entry("b", "2026-02-01"), entry("c", "2026-02-02", "up")], today=date(2026, 9, 1))}
    assert got == {"a": "replaced", "b": "due", "c": "due"}


def test_month_ends_are_kept():
    assert add_months(date(2026, 8, 31), 6) == date(2027, 2, 28) and add_months(date(2026, 12, 15), 1) == date(2027, 1, 15)
