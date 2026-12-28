"""RSI theo bài (DHE cao cấp, Bài 01, spec 2026-12-28-rsi-theo-bai-design.md)."""

import random
from datetime import date, datetime, timedelta

import pytest

from investment_agent.domain.rsi_zones import frames, trend_of, zone
from investment_agent.market.indicators import rsi, rsi_close


def walk(n, seed=1, drift=0.0):
    rng, out = random.Random(seed), [50.0]
    for _ in range(n - 1):
        out.append(out[-1] * (1 + drift + rng.uniform(-0.03, 0.03)))
    return out


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("level", (20, 40, 60, 80))
def test_the_close_that_brings_rsi_to_a_level_does_so(seed, level):
    closes = walk(120, seed)
    price = rsi_close(closes, level)
    assert price is None or rsi([*closes, price])[-1] == pytest.approx(level)
    assert price is not None or rsi(closes)[-1] > level  # only a fall can ask for a price under zero


def test_no_close_is_told_without_enough_bars_or_movement_or_above_zero():
    assert rsi_close(walk(14), 40) is None and rsi_close(walk(15), 40) is not None
    assert rsi_close([10.0] * 40, 40) is None
    assert rsi_close([1.0 * 1.5 ** i for i in range(30)], 1) is None  # the fall needed is larger than the price
    rising, falling = [10.0 + i for i in range(30)], [50.0 - i for i in range(30)]
    assert rsi([*rising, rsi_close(rising, 80)])[-1] == pytest.approx(80) and rsi([*falling, rsi_close(falling, 20)])[-1] == pytest.approx(20)


def test_the_zones_meet_at_the_lessons_levels():
    assert [zone(v) for v in (19.9, 20, 20.1, 39.9, 40, 59.9, 60, 79.9, 80)] == ["under20", "under20", "down", "down", "both", "both", "up", "up", "over80"]


def test_each_frame_is_read_on_finished_bars_and_away_is_from_the_newest_close():
    first, closes = date(2024, 1, 1), walk(720, 3)
    days = [d for i in range(1100) if (d := first + timedelta(days=i)).weekday() < 5][:720]
    rows = list(zip(days, closes))
    thursday = next(i for i in range(700, 720) if days[i].weekday() == 3)
    rows = rows[:thursday + 1]
    out = frames(rows, datetime.combine(days[thursday], datetime.min.time()).replace(hour=16))
    assert set(out) == {"day", "week", "month"} and out["day"]["bar"] == days[thursday].isoformat()
    assert out["week"]["bar"] == (days[thursday] - timedelta(days=10)).isoformat()   # Monday of the week before
    weekly = [c for (d, c), (e, _) in zip(rows, rows[1:]) if d.isocalendar()[:2] != e.isocalendar()[:2]]
    assert out["week"]["rsi"] == round(rsi(weekly)[-1], 1)
    for level in out["week"]["levels"]:
        assert level["price"] is None or level["away"] == pytest.approx(rsi_close(weekly, level["level"]) / rows[-1][1] - 1, abs=1e-4)
    assert [x["level"] for x in out["day"]["levels"]] == [20, 40, 60, 80]
    assert frames(rows[:40], datetime(2024, 3, 1, 16))["month"] is None


def test_the_trend_is_the_50_day_average_against_the_200_day_one():
    assert trend_of(walk(199)) is None and trend_of([10 + i for i in range(200)]) == "up" and trend_of([300 - i for i in range(200)]) == "down"
