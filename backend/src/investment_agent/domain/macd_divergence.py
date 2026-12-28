"""Phân kỳ MACD tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md): two highs in a row, the later one as high or higher on a
lower weekly MACD line, or two lows, the later one as low or lower on a higher line; the pivot between them is the lesson's Confirm level.
Prices are daily closes (domain/swings), the line is of finished weeks only. It describes; the record beside it tells what followed."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence
from datetime import date, datetime

from investment_agent.market.indicators import macd

from .moving_averages import monday, weeks
from .swings import swings

BEFORE, AFTER = 3, 1   # weeks around a pivot's own week its peak of the line is looked for in
REACH = 120            # sessions after the later pivot a pair is followed
OTHER = {"high": "low", "low": "high"}


def divergent(a: dict, z: dict, ends: Sequence[int], line: Sequence[float | None], until: int) -> tuple[int, int] | None:
    """The weeks of the line's two peaks (highs) or troughs (lows) when the pair is a divergence, on the weeks ended by session `until`."""
    sign = 1 if a["kind"] == "high" else -1
    if sign * (z["price"] - a["price"]) < 0:
        return None

    def peak(p: dict) -> int | None:
        own = bisect_left(ends, p["at"])
        near = [k for k in range(max(0, own - BEFORE), min(len(ends), own + AFTER + 1)) if line[k] is not None and ends[k] <= until]
        return max(near, key=lambda k: sign * line[k], default=None)
    x, y = peak(a), peak(z)
    return None if x is None or y is None or sign * (line[y] - line[x]) >= 0 else (x, y)


def _pairs(closes: Sequence[float], pivots: Sequence[dict], kind: str) -> list[tuple[dict, dict, dict, int | None]]:
    """(earlier, later, the pivot between, the first session that closes past that pivot within REACH)."""
    own, sign, out = [p for p in pivots if p["kind"] == kind], 1 if kind == "high" else -1, []
    for a, z in zip(own, own[1:]):
        between = next(p for p in pivots if p["kind"] == OTHER[kind] and a["at"] < p["at"] < z["at"])
        out.append((a, z, between, next((i for i in range(z["at"] + 1, min(len(closes), z["at"] + REACH + 1)) if sign * (closes[i] - between["price"]) < 0), None)))
    return out


def moments(closes: Sequence[float], ends: Sequence[int], line: Sequence[float | None], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """high, low: the session a divergence is known; …_passed: the session its Confirm level is passed, or known when passed before that. Each is
    judged with what was there on that session."""
    out: dict[str, list[int]] = {}
    for kind in ("high", "low"):
        found = _pairs(closes, pivots, kind)
        out[kind] = [z["known"] for a, z, _, _ in found if divergent(a, z, ends, line, z["known"])]
        out[f"{kind}_passed"] = [at for a, z, _, i in found if i is not None and divergent(a, z, ends, line, at := max(i, z["known"]))]
    return out


def story(rows: Sequence[tuple[date, float]], now: datetime) -> dict[str, dict | None]:
    """The divergence of the two newest highs and of the two newest lows, None when there is none, when a close has gone past the later one, or
    after REACH sessions. t, macd_t: Mondays, the weekly chart's own times; on, known, passed: sessions."""
    closes, done = [c for _, c in rows], weeks(rows, now)
    ends, line, pivots = [i for i, _, _ in done], macd([c for *_, c in done])[0], swings([c for _, c in rows])["pivots"]
    out: dict[str, dict | None] = {}
    for kind, sign in (("high", 1), ("low", -1)):
        out[kind] = None
        for a, z, between, passed in _pairs(closes, pivots, kind)[-1:]:
            weeks_of = divergent(a, z, ends, line, len(rows) - 1)
            if weeks_of is None or len(rows) - 1 - z["at"] > REACH or any(sign * (c - z["price"]) > 0 for c in closes[z["at"]:]):
                continue
            day = lambda i: rows[i][0].isoformat()  # noqa: E731
            week = lambda i: monday(rows[i][0]).isoformat()  # noqa: E731
            out[kind] = {"kind": kind, "known": day(z["known"]), "passed": None if passed is None else day(passed), "passed_t": None if passed is None else week(passed),
                         "points": [{"t": week(p["at"]), "on": day(p["at"]), "price": p["price"], "macd_t": done[k][1].isoformat(), "macd": round(line[k], 4)} for p, k in zip((a, z), weeks_of)],
                         "confirm": {"t": week(between["at"]), "on": day(between["at"]), "price": f"{between['price']:.2f}"}}
    return out
