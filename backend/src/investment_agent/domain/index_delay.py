"""Độ trễ khi xác nhận đỉnh, đáy VN-Index (DHE Bài 09, spec 2026-12-27-do-tre-xac-nhan-design.md): at each large turn since 2009, when five usual
ways changed side after it, how far the index had gone by then, and how often each way changes side in all. A record, never a forecast."""

from __future__ import annotations

import statistics
from datetime import date, datetime

from investment_agent.market.indicators import macd

from .index_cycles import MONTH, SINCE, TURN
from .macd_state import months
from .moving_averages import sma, week_states, weeks
from .swings import swings

WAYS = ("week_ma10", "week_order", "macd_week", "ma50_200", "macd_month")


def _sides(closes: list[tuple[date, float]], now: datetime) -> dict[str, list[tuple[int, str | None]]]:
    """way -> (session, "up", "down" or None) at the close of each of its bars."""
    level = [v for _, v in closes]
    week, month = weeks(closes, now), months(closes, now)
    over = lambda a, b: [None if x is None or y is None or x == y else "up" if x > y else "down" for x, y in zip(a, b)]  # noqa: E731
    w, m = [v for *_, v in week], [v for *_, v in month]
    at = lambda bars, sides: [(b[0], s) for b, s in zip(bars, sides)]  # noqa: E731
    return {"week_ma10": at(week, over(w, sma(w, 10))), "week_order": at(week, [s if s in ("up", "down") else None for s in week_states(w)]),
            "macd_week": at(week, over(*macd(w))), "ma50_200": list(enumerate(over(sma(level, 50), sma(level, 200)))), "macd_month": at(month, over(*macd(m)))}


def _told(sides: list[tuple[int, str | None]], want: str, turn: int, end: int | None) -> dict:
    """before: already on that side at the turn; late: the next turn came first; waiting: not yet; ok: the session it changed."""
    known = [s for i, s in sides if i <= turn]
    if known and known[-1] == want:
        return {"state": "before"}
    hit = next((i for i, s in sides if i > turn and s == want), None)
    if hit is None:
        return {"state": "waiting" if end is None else "late"}
    return {"state": "late"} if end is not None and hit >= end else {"state": "ok", "at": hit}


def _changes(sides: list[tuple[int, str | None]], first: int) -> int:
    seen = [s for i, s in sides if i >= first and s]
    return sum(a != b for a, b in zip(seen, seen[1:]))


def index_delay(closes: list[tuple[date, float]], now: datetime) -> dict | None:
    """closes: (day, close) oldest first, from before SINCE when there are any, so the lines are ready."""
    level = [float(v) for _, v in closes]
    turns = [p for p in swings(level, TURN)["pivots"] if closes[p["at"]][0] >= SINCE]
    if not turns:
        return None
    sides, rows = _sides(closes, now), []
    for p, after in zip(turns, [*turns[1:], None]):
        want, end = "up" if p["kind"] == "low" else "down", after["at"] if after else None
        ways = {}
        for way in WAYS:
            got = _told(sides[way], want, p["at"], end)
            if (i := got.pop("at", None)) is not None:
                got |= {"on": closes[i][0].isoformat(), "months": round((closes[i][0] - closes[p["at"]][0]).days / MONTH, 1), "moved": round(level[i] / p["price"] - 1, 4),
                        "left": round(after["price"] / level[i] - 1, 4) if after else None}
            ways[way] = got
        rows.append({"kind": p["kind"], "on": closes[p["at"]][0].isoformat(), "close": p["price"], "next": closes[end][0].isoformat() if after else None, "ways": ways})

    def spread(way, kind):
        mine = [r["ways"][way] for r in rows if r["kind"] == kind]
        ok = [m for m in mine if m["state"] == "ok"]
        return {"count": len(mine), "ok": len(ok), "late": sum(m["state"] == "late" for m in mine), "before": sum(m["state"] == "before" for m in mine),
                "months": round(statistics.median(m["months"] for m in ok), 1) if ok else None, "moved": round(statistics.median(m["moved"] for m in ok), 4) if ok else None}
    first = next(i for i, (d, _) in enumerate(closes) if d >= SINCE)
    return {"date": closes[-1][0].isoformat(), "turn": TURN, "rows": rows,
            "ways": {way: {"low": spread(way, "low"), "high": spread(way, "high"), "changes": _changes(sides[way], first)} for way in WAYS}}
