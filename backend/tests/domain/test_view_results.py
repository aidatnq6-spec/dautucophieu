"""So các Nhận định đã lưu với giá sau đó (spec 2026-12-27-ket-qua-nhan-dinh-design.md)."""

from datetime import date, timedelta

import pytest

from investment_agent.domain.view_results import by_strategy, view_result

DAYS = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(100)]
CLOSES = [(d, 100.0 + i) for i, d in enumerate(DAYS)]
INDEX = {d: 1000.0 + 5 * i for i, d in enumerate(DAYS)}


def test_the_change_is_counted_from_the_session_of_the_view_less_the_index():
    out = view_result(date(2026, 1, 1), CLOSES[:41], INDEX)
    assert out["after"] == {"20": {"to": DAYS[20], "change": 0.2, "excess": 0.1}, "60": None}
    assert (out["passed"], out["now"]) == (40, {"to": DAYS[40], "change": 0.4, "excess": 0.2})


def test_on_its_own_day_there_is_nothing_yet_and_a_missing_index_day_is_not_filled_in():
    assert view_result(date(2026, 1, 1), CLOSES[:1], INDEX)["now"] is None
    out = view_result(date(2026, 1, 1), CLOSES[:21], {DAYS[0]: 1000.0})
    assert out["after"]["20"] == {"to": DAYS[20], "change": 0.2, "excess": None}


@pytest.mark.parametrize("on, closes, index, status", [(None, CLOSES, INDEX, "no_start"), (date(2025, 1, 1), CLOSES, INDEX, "no_price"), (date(2026, 1, 1), [], INDEX, "no_price"),
                                                       (date(2026, 1, 1), CLOSES, {}, "no_index")])
def test_what_is_missing_is_named(on, closes, index, status):
    assert view_result(on, closes, index) == {"status": status}


def test_a_strategy_tells_its_middle_only_from_ten_results():
    good = view_result(date(2026, 1, 1), CLOSES, INDEX)
    few = by_strategy([("stay_out", good)] * 9 + [("stay_out", {"status": "no_price"}), ("buy_now", good)])
    assert [(s["strategy"], s["written"], s["h"]["20"]) for s in few] == [("stay_out", 10, {"n": 9, "median": None, "beat": None}), ("buy_now", 1, {"n": 1, "median": None, "beat": None})]
    assert by_strategy([("stay_out", good)] * 10)[0]["h"]["20"] == {"n": 10, "median": 0.1, "beat": 10}
    assert by_strategy([]) == []
