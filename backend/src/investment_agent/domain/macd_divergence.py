"""Phân kỳ MACD, RSI theo tuần và ngày (specs 2026-12-28-phan-ky-macd-tuan-design.md, 2026-12-28-ma-co-phan-ky-design.md): two highs in a row, the
later one as high or higher on a lower line, or two lows, the later one as low or lower on a higher line; the pivot between them is the lesson's
Confirm level. Prices are daily closes (domain/swings), a weekly line is of finished weeks only. It describes; the record beside it tells what followed."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Callable, Sequence
from datetime import date, datetime

from investment_agent.market.indicators import macd, rsi

from .divergence import WEAKER
from .moving_averages import monday, weeks
from .swings import TURN, swings

BEFORE, AFTER = 3, 1   # weeks around a pivot's own week its peak of the line is looked for in
REACH = 120            # sessions after the later pivot a pair is followed
HOUR_TURN = 0.035      # a turn on hourly candles: as many of them in 100 candles as 10% gives by day (VN100, 30/12/2026)
DAYS_AFTER = 3         # the same on a daily line, as the RSI divergence of the daily chart
KINDS = {"macd-week": ("macd", "week"), "macd-day": ("macd", "day"), "rsi-week": ("rsi", "week"), "rsi-day": ("rsi", "day")}
OTHER = {"high": "low", "low": "high"}


def divergent(a: dict, z: dict, ends: Sequence[int], line: Sequence[float | None], until: int, *, after: int = AFTER, least: float = 0) -> tuple[int, int] | None:
    """The bars of the line's two peaks (highs) or troughs (lows) when the pair is a divergence, on the bars ended by session `until`. least: points
    the line must differ by more than."""
    sign = 1 if a["kind"] == "high" else -1
    if sign * (z["price"] - a["price"]) < 0:
        return None

    def peak(p: dict) -> int | None:
        own = bisect_left(ends, p["at"])
        near = [k for k in range(max(0, own - BEFORE), min(len(ends), own + after + 1)) if line[k] is not None and ends[k] <= until]
        return max(near, key=lambda k: sign * line[k], default=None)
    x, y = peak(a), peak(z)
    return None if x is None or y is None or sign * (line[y] - line[x]) >= -least else (x, y)


def _pairs(closes: Sequence[float], pivots: Sequence[dict], kind: str) -> list[tuple[dict, dict, dict, int | None]]:
    """(earlier, later, the pivot between, the first session that closes past that pivot within REACH)."""
    own, sign, out = [p for p in pivots if p["kind"] == kind], 1 if kind == "high" else -1, []
    for a, z in zip(own, own[1:]):
        between = next(p for p in pivots if p["kind"] == OTHER[kind] and a["at"] < p["at"] < z["at"])
        out.append((a, z, between, next((i for i in range(z["at"] + 1, min(len(closes), z["at"] + REACH + 1)) if sign * (closes[i] - between["price"]) < 0), None)))
    return out


def moments(closes: Sequence[float], ends: Sequence[int], line: Sequence[float | None], pivots: Sequence[dict], *, after: int = AFTER, least: float = 0) -> dict[str, list[int]]:
    """high, low: the session a divergence is known; …_passed: the session its Confirm level is passed, or known when passed before that. Each is
    judged with what was there on that session."""
    out: dict[str, list[int]] = {}
    for kind in ("high", "low"):
        found = _pairs(closes, pivots, kind)
        out[kind] = [z["known"] for a, z, _, _ in found if divergent(a, z, ends, line, z["known"], after=after, least=least)]
        out[f"{kind}_passed"] = [at for a, z, _, i in found if i is not None and divergent(a, z, ends, line, at := max(i, z["known"]), after=after, least=least)]
    return out


def thirds(closes: Sequence[float], ends: Sequence[int], line: Sequence[float | None], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """The lesson's "tam đoạn" (Elliott, Bài 17): three highs, or three lows, each parting from the one before; told on the session its last Confirm
    level is passed, or it is known when passed before that."""
    out: dict[str, list[int]] = {}
    for kind in ("high", "low"):
        found = _pairs(closes, pivots, kind)
        out[kind] = [at for (a, b, *_), (_, z, _, i) in zip(found, found[1:])
                     if i is not None and divergent(a, b, ends, line, b["known"]) and divergent(b, z, ends, line, at := max(i, z["known"]))]
    return out


def reading(rows: Sequence[tuple[date, float]], done: Sequence[tuple[int, date, float]], kind: str) -> dict:
    """The line of one of KINDS: ends (the session each bar ends on), starts (its time on the chart), line, and what a divergence asks of it."""
    source, frame = KINDS[kind]
    bars = done if frame == "week" else [(i, d, c) for i, (d, c) in enumerate(rows)]
    closes = [c for *_, c in bars]
    return {"ends": [i for i, _, _ in bars], "starts": [d for _, d, _ in bars], "line": macd(closes)[0] if source == "macd" else rsi(closes),
            "after": AFTER if frame == "week" else DAYS_AFTER, "least": 0 if source == "macd" else WEAKER}


def stories(rows: Sequence[tuple[date, float]], now: datetime, kinds: Sequence[str] = tuple(KINDS), *, turn: float = TURN,
            key: Callable[[date], str | int] = lambda d: d.isoformat()) -> dict[str, dict[str, dict | None]]:
    """For each kind the divergence of the two newest highs and of the two newest lows, None when there is none, when a close has gone past the later
    one, or after REACH sessions. t, value_t: the times of the kind's own chart (Mondays on the weekly one); on, known, passed: sessions. Hourly rows
    are read as days are, with their own turn and key."""
    closes, done, pivots = [c for _, c in rows], weeks(rows, now) if any(KINDS[k][1] == "week" for k in kinds) else [], swings([c for _, c in rows], turn)["pivots"]
    pairs = {}
    for side, sign in (("high", 1), ("low", -1)):
        newest = _pairs(closes, pivots, side)[-1:]
        pairs[side] = next((p for p in newest if len(rows) - 1 - p[1]["at"] <= REACH and not any(sign * (c - p[1]["price"]) > 0 for c in closes[p[1]["at"]:])), None)
    out: dict[str, dict[str, dict | None]] = {}
    for kind in kinds:
        got, weekly = reading(rows, done, kind), KINDS[kind][1] == "week"
        day = lambda i: rows[i][0].isoformat()  # noqa: E731
        time = lambda i: key(monday(rows[i][0]) if weekly else rows[i][0])  # noqa: E731,B023
        out[kind] = {"high": None, "low": None}
        for side, pair in pairs.items():
            bars = pair and divergent(pair[0], pair[1], got["ends"], got["line"], len(rows) - 1, after=got["after"], least=got["least"])
            if not bars:
                continue
            a, z, between, passed = pair
            out[kind][side] = {"kind": side, "known": day(z["known"]), "passed": None if passed is None else day(passed), "passed_t": None if passed is None else time(passed),
                               "points": [{"t": time(p["at"]), "on": day(p["at"]), "price": p["price"], "value_t": key(got["starts"][k]), "value": round(got["line"][k], 4)} for p, k in zip((a, z), bars)],
                               "confirm": {"t": time(between["at"]), "on": day(between["at"]), "price": f"{between['price']:.2f}"}}
    return out


def story(rows: Sequence[tuple[date, float]], now: datetime, kind: str = "macd-week") -> dict[str, dict | None]:
    return stories(rows, now, (kind,))[kind]
