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


def legs(*points):
    """A straight path through (sessions, price) points."""
    out = [points[0][1]]
    for (_, a), (n, b) in zip(points, points[1:]):
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return out


# a fast rise to 150, a fall to 130, a slow saw up to 155, then down
SLOW = [132 + 23 * k / 60 + (1.5 if k % 2 else -1.5) for k in range(1, 60)]
PATH = [*legs((0, 100), (20, 100.5), (20, 150), (10, 130)), *SLOW, 158.0]


def test_a_higher_high_on_a_weaker_rsi_is_a_divergence_with_the_low_between_as_its_confirm_level():
    from investment_agent.domain.divergence import divergences
    from investment_agent.domain.swings import swings
    closes = [*PATH, *legs((0, 158), (8, 140))[1:]]
    found = divergences(closes, rsi(closes), swings(closes)["pivots"])
    assert len(found) == 1
    d = found[0]
    assert (d["prices"], d["low"], d["broken"]) == ((150, 158), {"at": 50, "price": 130}, None) and d["rsi"][0] > d["rsi"][1] + 2
    assert closes[d["known"]] <= 158 * 0.9 and d["known"] > d["at"][1]


def test_the_rsi_of_a_high_is_not_read_past_the_session_it_was_known():
    from investment_agent.domain.divergence import divergences
    closes, strength = [10, 12, 9, 9, 9, 9, 14, 12, 12, 12], [50, 70, 40, 40, 40, 40, 60, 55, 99, 99]
    pivots = [{"kind": "high", "at": 1, "price": 12, "known": 2}, {"kind": "low", "at": 2, "price": 9, "known": 6}, {"kind": "high", "at": 6, "price": 14, "known": 7}]
    assert divergences(closes, strength, pivots)[0]["rsi"] == (70, 60)


def test_the_four_hour_rsi_is_of_two_bars_a_session_with_the_sessions_kept():
    """Elliott, Bài 10: the lesson reads it while the daily one is between 40 and 60."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.domain.rsi_zones import four_hours
    from investment_agent.market.indicators import rsi
    vn = timezone(timedelta(hours=7))
    points, ends = [], []
    for k in range(20):
        for h, v in ((9, 50), (10, 50 + k % 3), (11, 49), (13, 48), (14, 50 - k % 4)):
            points.append((datetime(2026, 12, 1, h, tzinfo=vn) + timedelta(days=k), float(v)))
        ends += [float(50 + k % 3), float(50 - k % 4)]          # the morning ends at 10:00's candle, the rest of the session at 14:00's
    assert four_hours(points) == {"rsi": round(rsi(ends)[-1], 1), "bar": "2026-12-20", "sessions": 20, "since": "2026-12-01"}
    assert four_hours(points[:20]) is None and four_hours([]) is None
