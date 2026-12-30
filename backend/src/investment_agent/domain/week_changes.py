"""Đọc biểu đồ cuối tuần (Elliott, Bài 24; spec 2026-12-28-song-elliott-design.md): what the newest finished week changed against the week before, by closes:
the order of the weekly averages, the weekly MACD, an old high or low closed past, a fall from the highest close that got a level deeper, the way back to it."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from investment_agent.market.indicators import macd

from .breakouts import first_breaks
from .moving_averages import week_states, weeks
from .rule_checks import macd_case
from .swings import swings
from .way_back import EPS, FLOORS


def _deep(closes: Sequence[float], top: int, end: int) -> float:
    """The deepest of 10, 20, 30, 40% that a close had been under the high at `top`, up to session `end`; 0 for none."""
    off = 1 - min(closes[top:end + 1]) / closes[top]
    return next((f for f in FLOORS if off >= f - EPS), 0.0)


def week_changes(rows: Sequence[tuple[date, float]], now: datetime) -> dict | None:
    """rows: (day, close), oldest first. None with fewer than two finished weeks. layers, macd: [the week before, this week], None when too few weeks."""
    done = weeks(rows, now)
    if len(done) < 2:
        return None
    before, end = done[-2][0], done[-1][0]
    closes, day = [c for _, c in rows[:end + 1]], lambda i: rows[i][0].isoformat()
    weekly = [c for *_, c in done]
    layers = week_states(weekly)[-2:]
    cases = [macd_case(a, s) for a, s in zip(*macd(weekly))][-2:]
    none = [None] * len(closes)
    new = [p for p in first_breaks(closes, none, none, swings(closes)["pivots"]) if p["closed"] is not None and p["closed"] > before]
    level = lambda p: p and {"level": p["price"], "level_on": day(p["at"]), "on": day(p["closed"])}  # noqa: E731
    high = level(max((p for p in new if p["kind"] == "high"), key=lambda p: p["price"], default=None))
    low = level(min((p for p in new if p["kind"] == "low"), key=lambda p: p["price"], default=None))
    last_high = lambda i: max(range(i + 1), key=lambda k: (closes[k], k))  # noqa: E731
    old, top = last_high(before), last_high(end)
    back = next((i for i in range(before + 1, end + 1) if closes[i] >= closes[old]), None) if _deep(closes, old, before) else None
    floor = _deep(closes, top, end)
    fell = floor > (_deep(closes, top, before) if top <= before else 0.0)
    moved = lambda pair: None not in pair and pair[0] != pair[1]  # noqa: E731
    out = {"week": done[-1][1].isoformat(), "close": closes[-1], "change": closes[-1] / closes[before] - 1, "layers": layers, "macd": cases, "high": high, "low": low,
           "fell": {"floor": floor, "top": closes[top], "top_on": day(top)} if fell else None,
           "back": {"top": closes[old], "top_on": day(old), "on": day(back)} if back is not None else None}
    return out | {"changed": moved(layers) or moved(cases) or any(out[k] for k in ("high", "low", "fell", "back"))}
