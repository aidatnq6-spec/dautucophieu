"""Trạng thái MACD theo bài (DHE Bài 04, spec 2026-12-27): which of the lesson's four cases a close series is in and since when, and how many
rising weekly spells the running monthly one holds. Finished bars only; it names what is there and foretells nothing."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from investment_agent.market.indicators import macd

from .moving_averages import weeks
from .rule_checks import macd_case

Rows = Sequence[tuple[date, float]]


def months(rows: Rows, now: datetime) -> list[tuple[int, date, float]]:
    """(index of the month's last row, its first day, its close); the calendar month still running is left out."""
    ends = [i for i in range(len(rows)) if i + 1 == len(rows) or (rows[i + 1][0].year, rows[i + 1][0].month) != (rows[i][0].year, rows[i][0].month)]
    if ends and (rows[-1][0].year, rows[-1][0].month) == (now.year, now.month):
        ends.pop()
    return [(i, rows[i][0].replace(day=1), rows[i][1]) for i in ends]


def case_now(rows: Rows) -> dict | None:
    """The case of the last bar, the first bar of its unbroken run, and the two lines."""
    line, signal = macd([v for _, v in rows])
    cases = [macd_case(a, s) for a, s in zip(line, signal)]
    if not cases or cases[-1] is None:
        return None
    k = len(cases) - 1
    while k and cases[k - 1] == cases[-1]:
        k -= 1
    return {"case": cases[-1], "since": rows[k][0].isoformat(), "bar": rows[-1][0].isoformat(), "line": round(line[-1], 4), "signal": round(signal[-1], 4)}


def _rising(closes: list[float]) -> list[bool | None]:
    line, signal = macd(closes)
    return [None if s is None else a > s for a, s in zip(line, signal)]


def month_spells(rows: Rows, now: datetime) -> list[dict]:
    """Each spell of the monthly MACD over its signal, with the rising weekly spells inside it. The first is left out when it was already
    running where the figures begin. "open": it still runs."""
    month, week = months(rows, now), weeks(rows, now)
    up, wup = _rising([v for *_, v in month]), _rising([v for *_, v in week])
    out, start = [], None
    for k in range(1, len(month) + 1):
        here = up[k] if k < len(month) else None
        if start is None and here and up[k - 1] is False:
            start = k
        elif start is not None and not here:
            first, last = month[start - 1][0], month[k - 1][0] if k == len(month) else month[k][0]
            inside = [j for j in range(1, len(week)) if first < week[j][0] and (week[j][0] <= last or k == len(month)) and wup[j] is not None]
            out.append({"from": month[start][1].isoformat(), "open": k == len(month), "weeks": sum(bool(wup[j]) and (j == inside[0] or not wup[j - 1]) for j in inside)})
            start = None
    return out


def month_rising(rows: Rows, now: datetime) -> bool | None:
    up = _rising([v for *_, v in months(rows, now)])
    return up[-1] if up else None
