"""Kế hoạch lúc mua (spec 2026-12-27-ke-hoach-luc-mua-design.md)."""

from datetime import date
from decimal import Decimal

import pytest

from investment_agent.domain.trade_plan import TradePlan, anchored, plan_view


def plan(**over):
    base = {"price": "100000", "stop": "90", "stop_from": "old_low", "targets": [{"name": "old_high", "level": "120"}]}
    return TradePlan.model_validate({**base, **over})


CLOSES = [("2026-12-24", "99"), ("2026-12-25", "100")]


def test_the_ratio_comes_from_the_levels():
    v = plan_view(anchored(plan(), CLOSES), CLOSES)
    assert (v["loss"], v["targets"][0]["gain"], v["targets"][0]["ratio"]) == ("0.1000", "0.2000", "2.00")
    assert v["result"] == {"status": "waiting", "since": "2026-12-25"}


def test_levels_on_the_wrong_side_of_the_price_are_refused():
    for bad in ({"stop": "100"}, {"stop": "0"}, {"targets": [{"name": "old_high", "level": "100"}]}, {"targets": [{"name": "wave", "level": "130"}] * 2}):
        with pytest.raises(ValueError):
            plan(**bad)


def test_the_first_close_under_the_stop_and_at_the_target_are_dated():
    p = anchored(plan(), CLOSES)
    later = [*CLOSES, ("2026-12-28", "90"), ("2026-12-29", "89.9"), ("2026-12-30", "120"), ("2026-12-31", "80")]
    r = plan_view(p, later)["result"]
    assert r["status"] == "ok" and r["to"] == "2026-12-31" and r["stop_on"] == "2026-12-29" and r["targets"] == {"old_high": "2026-12-30"} and r["stop_now"] is None
    quiet = plan_view(p, [*CLOSES, ("2026-12-28", "101")])["result"]
    assert quiet["stop_on"] is None and quiet["targets"] == {"old_high": None}


def test_the_owners_own_target_is_kept_beside_the_two_the_app_finds():
    p = anchored(plan(targets=[{"name": "old_high", "level": "120"}, {"name": "wave", "level": "130"}, {"name": "own", "level": "115"}]), CLOSES)
    v = plan_view(p, [*CLOSES, ("2026-12-28", "116")])
    assert v["targets"][2] == {"name": "own", "level": "115", "gain": "0.1500", "ratio": "1.50"} and v["result"]["targets"]["own"] == "2026-12-28"


def test_a_later_dividend_moves_the_levels_with_the_prices():
    """The store rewrites every close to a new scale: 100 became 80, so 90 is now 72 and a close of 75 has not broken it."""
    p = anchored(plan(), CLOSES)
    r = plan_view(p, [("2026-12-24", "79.2"), ("2026-12-25", "80"), ("2026-12-28", "75"), ("2026-12-29", "71.9"), ("2026-12-30", "96")])["result"]
    assert r["stop_on"] == "2026-12-29" and r["targets"] == {"old_high": "2026-12-30"} and r["stop_now"] == "72.00"


def test_without_a_stored_price_the_result_is_missing_with_the_reason():
    bare = anchored(plan(), [])
    assert bare.anchor_on is None and plan_view(bare, CLOSES)["result"] == {"status": "missing", "reason": "no_price_then"}
    p = anchored(plan(), CLOSES)
    assert p.anchor_on == date(2026, 12, 25) and p.anchor_close == Decimal("100")
    assert plan_view(p, [("2026-12-24", "99")])["result"] == {"status": "missing", "reason": "day_gone"}
