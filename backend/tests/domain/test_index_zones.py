from datetime import date, timedelta
from decimal import Decimal
from math import sin

import pytest
from pydantic import ValidationError

from investment_agent.domain.index_zones import IndexPlan, beta_after_falls, zone_change, zones_view

PLAN = IndexPlan.model_validate({"zones": [{"floor": "1900", "stocks": 50, "reason": "đắt"}, {"floor": "1600", "stocks": 70}, {"floor": None, "stocks": 90}]})
DAYS = [date(2026, 1, 1) + timedelta(days=i) for i in range(300)]


def closes(*last):
    return {d: 2000.0 for d in DAYS[:-len(last)]} | dict(zip(DAYS[-len(last):], last))


def test_zones_run_downwards_and_the_last_one_has_no_floor():
    for zones in ([{"floor": "1600", "stocks": 1}, {"floor": "1900", "stocks": 1}, {"floor": None, "stocks": 1}], [{"floor": "1600", "stocks": 1}, {"floor": "1500", "stocks": 1}],
                  [{"floor": None, "stocks": 1}], [{"floor": "1600", "stocks": 101}, {"floor": None, "stocks": 1}]):
        with pytest.raises(ValidationError):
            IndexPlan.model_validate({"zones": zones})


def test_the_zone_now_since_when_and_what_reaching_the_others_would_do():
    out = zones_view(PLAN, closes(1900.0, 1700.0, 1650.0), beta=Decimal("1.2"), held=Decimal(100_000_000))
    assert out["now"] == {"date": DAYS[-1].isoformat(), "value": "1650.00", "zone": 1, "since": DAYS[-2].isoformat(), "sessions": 2}
    top, here, low = out["rows"]
    assert (top["ceiling"], top["floor"], here["ceiling"], low["floor"]) == (None, "1900", "1900", None) and (top["sessions"], here["sessions"], low["sessions"]) == (248, 2, 0)
    assert here["reach"] is None and top["reach"] == {"level": "1900", "change": "0.1515", "effect": "18181818"} and low["reach"] == {"level": "1600", "change": "-0.0303", "effect": "-3636364"}
    assert zones_view(PLAN, closes(1650.0), beta=None, held=Decimal(5))["rows"][0]["reach"]["effect"] is None
    assert zones_view(PLAN, {}, beta=None, held=Decimal(0))["now"] is None


def test_a_new_zone_is_told_after_three_closes_and_an_edited_plan_starts_quietly():
    now = {"zone": 2, "sessions": 2}
    assert zone_change(PLAN, now, None) == "first" and zone_change(PLAN, now, {"key": PLAN.key(), "zone": 1}) is None
    assert zone_change(PLAN, {**now, "sessions": 3}, {"key": PLAN.key(), "zone": 1}) == "tell"
    assert zone_change(PLAN, {**now, "sessions": 3}, {"key": PLAN.key(), "zone": 2}) is None and zone_change(PLAN, now, {"key": "khác", "zone": 1}) == "first"


def test_what_high_and_low_beta_did_after_a_fall_of_a_fifth():
    index, level, days = {}, 1000.0, [date(2020, 1, 1) + timedelta(days=i) for i in range(700)]
    for i, d in enumerate(days):
        level *= 1 + 0.004 * sin(i) + (-0.03 if 300 <= i < 320 else 0.002 if i >= 320 else 0)
        index[d.isoformat()] = level
    order = sorted(index)

    def stock(k):
        out, p = {}, 50.0
        for a, b in zip([None, *order], order):
            p *= 1 + (k * (index[b] / index[a] - 1) if a else 0)
            out[b] = p
        return out
    (row,) = beta_after_falls({f"S{i}": stock(0.5 + 0.2 * i) for i in range(9)}, index, least=9)
    assert row["count"] == 3 and row["date"] == days[307].isoformat() and row["bottom"]["date"] == days[319].isoformat()
    assert Decimal(row["bottom"]["high"]) > Decimal(row["bottom"]["low"]) > 0
    assert beta_after_falls({"S": stock(1)}, index, least=9) == []
