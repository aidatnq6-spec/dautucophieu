"""Chu kỳ VN-Index bằng ngày thật (DHE Bài 02, spec 2026-12-27): VN-Index's rises and falls of 25% or more by their real dates, closes
only, and where today stands in the one still open. Too few to time the next one: they are shown, never averaged into a forecast."""

from __future__ import annotations

from datetime import date

from .swings import swings

TURN = 0.25  # owner, 27/12/2026
SINCE = date(2009, 1, 1)
MONTH = 30.4375


def _months(a: date, b: date) -> int:
    return round((b - a).days / MONTH)


def index_cycles(closes: list[tuple[date, float]]) -> dict | None:
    """closes: (day, close) oldest first, from before SINCE when there are any, so the first turn is a real one."""
    level = [float(v) for _, v in closes]
    turns = [p for p in swings(level, TURN)["pivots"] if closes[p["at"]][0] >= SINCE]
    if not turns:
        return None

    def point(i):
        return {"date": closes[i][0].isoformat(), "close": level[i]}

    legs = [{"kind": "rise" if a["kind"] == "low" else "fall", "from": point(a["at"]), "to": point(b["at"]), "change": round(b["price"] / a["price"] - 1, 4),
             "months": _months(closes[a["at"]][0], closes[b["at"]][0])} for a, b in zip(turns, turns[1:])]
    spread = {kind: {"count": len(m), "shortest": min(m), "longest": max(m)} if (m := [r["months"] for r in legs if r["kind"] == kind]) else None for kind in ("rise", "fall")}
    lows = [closes[p["at"]][0] for p in turns if p["kind"] == "low"]
    start, last = turns[-1]["at"], len(level) - 1
    rising = turns[-1]["kind"] == "low"
    extreme = (max if rising else min)(range(start, last + 1), key=lambda i: level[i])
    now = {"kind": "rise" if rising else "fall", "from": point(start), "extreme": point(extreme), "date": closes[last][0].isoformat(), "close": level[last],
           "months": _months(closes[start][0], closes[last][0]), "change": round(level[last] / level[start] - 1, 4), "off": round(level[last] / level[extreme] - 1, 4),
           "ends_at": round(level[extreme] * (1 - TURN if rising else 1 + TURN), 2)}
    return {"turn": TURN, "legs": legs, "spread": spread, "low_gaps": [_months(a, b) for a, b in zip(lows, lows[1:])], "now": now}
