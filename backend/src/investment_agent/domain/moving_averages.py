"""Đường trung bình (DHE Bài 03, spec 2026-12-27): simple averages of closes, the closes of finished weeks, and the lesson's three weekly states.
Pure; every number is an average of closes that are there, never of fewer than asked."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, time, timedelta

DAILY, WEEKLY = (20, 50, 200), (6, 10)
CLOSED = time(15)  # HOSE's session is over


def sma(values: Sequence[float], n: int) -> list[float | None]:
    out, total = [None] * len(values), 0.0
    for i, v in enumerate(values):
        total += v - (values[i - n] if i >= n else 0)
        if i >= n - 1:
            out[i] = total / n
    return out


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def weeks(rows: Sequence[tuple[date, float]], now: datetime | None = None) -> list[tuple[int, date, float]]:
    """(index of the week's last row, its Monday, its close) of each finished week. The newest week is finished once its Friday's session is
    over at `now` (Vietnam's clock); without `now` it is left out."""
    ends = [i for i in range(len(rows)) if i + 1 == len(rows) or monday(rows[i + 1][0]) != monday(rows[i][0])]
    if ends and not (now and now >= datetime.combine(monday(rows[-1][0]) + timedelta(days=4), CLOSED, now.tzinfo)):
        ends.pop()
    return [(i, monday(rows[i][0]), rows[i][1]) for i in ends]


def week_states(closes: Sequence[float]) -> list[str | None]:
    """The lesson's order on weekly closes: "up" when close > MA6 > MA10, "down" when close < MA6 < MA10, else "open" (not confirmed)."""
    fast, slow = (sma(closes, n) for n in WEEKLY)
    return [None if s is None else "up" if c > f > s else "down" if c < f < s else "open" for c, f, s in zip(closes, fast, slow)]


def crosses(closes: Sequence[float], fast: int = 50, slow: int = 200) -> list[tuple[int, str]]:
    """(session, "up" or "down") of each time the fast average passes the slow one."""
    a, b = sma(closes, fast), sma(closes, slow)
    out, side = [], None
    for i, (x, y) in enumerate(zip(a, b)):
        if y is None or x == y:
            continue
        here = "up" if x > y else "down"
        if side and here != side:
            out.append((i, here))
        side = here
    return out
