from datetime import date, timedelta
from decimal import Decimal

from investment_agent.domain.price_room import price_room


def closes(values):
    return [((date(2026, 1, 1) + timedelta(days=i)).isoformat(), float(v)) for i, v in enumerate(values)]


def test_the_nearest_levels_on_both_sides_with_the_money():
    r = price_room(closes([100, 130, 100, 120, 90, 105]), Decimal(10_000_000))  # highs 130, 120; lows 100, 90
    assert r["above"] == {"level": "120.00", "on": "2026-01-04", "away": "0.1429", "money": "1428571"}
    assert r["below"]["level"] == "100.00" and r["room"] == "0.2000"  # the nearest by price, not the newest
    assert (r["narrow"], r["near_low"]) == (False, False)


def test_narrow_room_and_a_price_right_over_the_old_low_are_marked():
    r = price_room(closes([100, 112, 100, 110.5, 102]), Decimal(1))
    assert r["room"] == "0.1200" and r["above"]["level"] == "112.00"
    assert r["narrow"] and r["near_low"]


def test_a_side_without_an_old_level_is_none_and_makes_no_room():
    r = price_room(closes([100, 80, 100, 130]), Decimal(1))
    assert r["above"] is None and r["below"]["level"] == "80.00" and r["room"] is None and r["narrow"] is False
    assert price_room([], Decimal(1)) is None
