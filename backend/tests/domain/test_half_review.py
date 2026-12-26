"""Rà soát 6 tháng (spec 2026-12-26, mục 4): the gap against the plan split in three parts that add up to it exactly."""

from datetime import date
from decimal import Decimal

from investment_agent.domain.half_review import half_review, review_window

D = Decimal
START, END = date(2026, 5, 29), date(2026, 11, 30)


def review(**over):
    base = {"start": D(100_000_000), "end": D(100_000_000), "flows": [], "index": {START: 1000.0, END: 1000.0}, "start_day": START, "end_day": END,
            "rate": D(0), "planned": [D(0)] * 6}
    return half_review(**{**base, **over})


def test_a_falling_market_is_the_objective_part():
    out = review(end=D(90_000_000), index={START: 1000.0, END: 900.0})
    assert out["gap"] == "-10000000" and out["parts"] == {"market": "-10000000", "own": "0", "contribution": "0"} and out["verdict"] == "goal"


def test_doing_worse_than_the_index_or_putting_in_less_is_the_owners_part():
    out = review(end=D(95_000_000), index={START: 1000.0, END: 1100.0}, planned=[D(1_000_000)] * 6)
    assert out["parts"] == {"market": "10000000", "own": "-15000000", "contribution": "-6000000"} and out["gap"] == "-11000000"
    assert out["verdict"] == "habits"


def test_the_parts_always_add_up_to_the_gap():
    mid = date(2026, 8, 14)
    out = review(end=D(131_234_567), flows=[(mid, D(20_000_000)), (date(2026, 9, 5), D(-3_000_000))], rate=D(8), planned=[D(2_000_000)] * 6,
                 index={START: 1000.0, mid: 1250.0, date(2026, 9, 4): 1300.0, END: 1200.0})
    assert abs(sum(D(v) for v in out["parts"].values()) - D(out["gap"])) <= 2  # each rounded to one đồng
    assert out["verdict"] == ("on_track" if D(out["gap"]) >= 0 else out["verdict"])


def test_at_or_above_the_plan_suggests_nothing():
    assert review(end=D(101_000_000))["verdict"] == "on_track"


def test_without_a_contribution_plan_that_part_is_left_out():
    out = review(end=D(110_000_000), flows=[(date(2026, 8, 14), D(10_000_000))], planned=None)
    assert out["parts"]["contribution"] is None and out["gap"] == "0"


def test_the_window_is_six_closed_months_or_as_many_as_the_ledger_has():
    sessions = [date(2026, m, 28) for m in range(1, 13)]
    six = review_window(sessions, first_event=date(2025, 1, 5), today=date(2026, 12, 26))
    assert six == {"start": date(2026, 5, 28), "end": date(2026, 11, 28), "months": ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]}
    young = review_window(sessions, first_event=date(2026, 9, 10), today=date(2026, 12, 26))
    assert young["start"] == date(2026, 9, 28) and young["months"] == ["2026-10", "2026-11"]
    late = review_window(sessions, first_event=date(2026, 9, 30), today=date(2026, 12, 26))  # after September's last session
    assert late["months"] == ["2026-11"]
    assert review_window(sessions, first_event=date(2026, 11, 10), today=date(2026, 12, 26)) is None
    assert review_window(sessions[:9], first_event=date(2025, 1, 5), today=date(2026, 12, 26)) is None  # November has no session stored
