"""Stochastic tháng của VN-Index (DHE cao cấp, Bài 03, spec 2026-12-28-nhip-chinh-design.md)."""

from datetime import date, timedelta

import pytest

from investment_agent.domain.index_stretch import index_stretch


def daily(months):
    """Two sessions a month: the level given, held."""
    out = []
    for k, level in enumerate(months):
        first = date(2010 + k // 12, k % 12 + 1, 4)
        out += [(first, level), (first + timedelta(days=20), level)]
    return out


FLAT = [100.0 + (k % 2) for k in range(20)]
RISE, FALL = [110.0, 120.0, 130.0, 140.0, 150.0], [120.0, 100.0, 90.0, 95.0, 90.0, 92.0, 91.0, 90.0, 95.0, 93.0, 92.0, 94.0, 93.0]


def test_a_spell_runs_from_its_first_hot_month_to_its_last_with_what_the_index_did():
    out = index_stretch(daily(FLAT + RISE + FALL + [90.0]))   # the last month has not ended
    (spell,) = out["spells"]
    assert (spell["from"], spell["to"], spell["open"]) == ("2011-10", "2012-01", False)
    assert spell["months"] == 4 and spell["change"] == pytest.approx(150 / 120 - 1, abs=1e-4)
    assert spell["after3"] == pytest.approx(150 / 120 - 1, abs=1e-4) and spell["after12"] == pytest.approx(95 / 120 - 1, abs=1e-4)
    assert (out["month"], out["now"] < 85, out["count"], out["longest"]) == ("2013-02", True, 1, 4)
    assert out["hot"]["n"] == 4 and out["usual"]["n"] == len(FLAT + RISE + FALL) - 15 - 3


def test_a_spell_still_running_is_open_and_a_later_change_not_yet_known_is_none():
    out = index_stretch(daily(FLAT + RISE + [150.0]))
    assert out["spells"][-1]["open"] and out["spells"][-1]["after12"] is None and out["now"] >= 85


def test_too_short_a_history_says_nothing():
    assert index_stretch(daily(FLAT[:10])) is None and index_stretch([]) is None
