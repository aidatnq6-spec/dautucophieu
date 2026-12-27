"""Các lần MA50 cắt MA200 của VN-Index (DHE Bài 03, spec 2026-12-27): each cross since 2009 with its real date, how long it held and what
VN-Index did, beside the lesson's two laws: a rising spell of 18 to 30 months, and two crosses down in every long fall. Never a forecast."""

from __future__ import annotations

import statistics
from datetime import date

from .index_cycles import MONTH, SINCE, index_cycles
from .moving_averages import crosses, sma

AHEAD = 250  # sessions, about a year
LONG = (18, 30)  # months, the lesson's rising spell


def index_crosses(closes: list[tuple[date, float]]) -> dict | None:
    """closes: (day, close) oldest first, from before SINCE when there are any, so the averages are ready."""
    level = [float(v) for _, v in closes]
    found = [(i, way) for i, way in crosses(level) if closes[i][0] >= SINCE]
    if not found:
        return None
    last = len(level) - 1
    ahead = lambda i: round(level[i + AHEAD] / level[i] - 1, 4) if i + AHEAD <= last else None  # noqa: E731
    rows = []
    for k, (i, way) in enumerate(found):
        end = found[k + 1][0] if k + 1 < len(found) else None
        to = last if end is None else end
        rows.append({"kind": way, "on": closes[i][0].isoformat(), "close": level[i], "open": end is None, "months": round((closes[to][0] - closes[i][0]).days / MONTH, 1),
                     "change": round(level[to] / level[i] - 1, 4), "after": ahead(i)})

    def side(way):
        after = [r["after"] for r in rows if r["kind"] == way and r["after"] is not None]
        done = [r["months"] for r in rows if r["kind"] == way and not r["open"]]
        return {"count": sum(r["kind"] == way for r in rows), "done": len(done), "in_range": sum(LONG[0] <= m <= LONG[1] for m in done), "shortest": min(done, default=None), "longest": max(done, default=None),
                "known": len(after), "rose": sum(v > 0 for v in after), "median": round(statistics.median(after), 4) if after else None}
    usual = [v for i, (d, _) in enumerate(closes) if d >= SINCE and (v := ahead(i)) is not None]
    falls = [{"from": leg["from"]["date"], "to": leg["to"]["date"], "downs": sum(r["kind"] == "down" and leg["from"]["date"] <= r["on"] <= leg["to"]["date"] for r in rows)}
             for leg in (index_cycles(closes) or {"legs": []})["legs"] if leg["kind"] == "fall"]
    return {"date": closes[last][0].isoformat(), "close": level[last], "fast": round(sma(level, 50)[last], 2), "slow": round(sma(level, 200)[last], 2), "range": list(LONG), "rows": rows, "up": side("up"), "down": side("down"),
            "usual": {"median": round(statistics.median(usual), 4), "rose": round(sum(v > 0 for v in usual) / len(usual), 4)} if usual else None, "falls": falls}
