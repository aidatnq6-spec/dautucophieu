"""Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md): the highest high and the lowest low of the last 20
finished weeks, wicks included, the line half way between them, and how wide that is against the two years before. A picture, never a signal."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

SPAN = 20                  # weeks
DAYS = 250                 # as PAST for the daily channel of 20 sessions (29/12/2026): about a year
PAST = 103                 # the widths a width is ranked against: with its own week, two years
NARROW, WIDE = 0.20, 0.50  # share of those that were narrower


def edges(high: Sequence[float], low: Sequence[float]) -> list[tuple[float, float] | None]:
    """(upper, lower) of the SPAN weeks up to and with each week."""
    return [None if k < SPAN - 1 else (max(high[k - SPAN + 1:k + 1]), min(low[k - SPAN + 1:k + 1])) for k in range(len(high))]


def narrower(lines: Sequence[tuple[float, float] | None], k: int, of: int = PAST) -> float | None:
    """The share of the `of` weeks before week k whose channel was narrower than its own; None when there are not that many."""
    past = lines[max(0, k - of):k]
    if len(past) < of or lines[k] is None or None in past:
        return None
    width = lambda e: e[0] / e[1] - 1  # noqa: E731
    return sum(width(e) < width(lines[k]) for e in past) / of


def size(share: float | None) -> str | None:
    return None if share is None else "narrow" if share <= NARROW else "wide" if share >= WIDE else "usual"


def channel_now(candles: Sequence[tuple[int, date, float, float, float]], past: int = PAST) -> dict | None:
    """The three lines and the channel of the newest finished week. candles: hinge.week_candles(). out: that week closed past the channel of the 20
    weeks before it, whose own size is out_size. Finished sessions in the same shape, with past=DAYS, give the daily channel."""
    lines, last = edges([c[2] for c in candles], [c[3] for c in candles]), len(candles) - 1
    if last < SPAN - 1:
        return None
    (up, down), before, close = lines[last], lines[last - 1], candles[last][4]
    out = None if before is None else "up" if close > before[0] else "down" if close < before[1] else None
    share = narrower(lines, last, past)
    drawn = [(c[1].isoformat(), e) for c, e in zip(candles, lines) if e is not None]
    return {"upper": round(up, 4), "middle": round((up + down) / 2, 4), "lower": round(down, 4), "width": round(up / down - 1, 4), "narrower": None if share is None else round(share, 4), "size": size(share),
            "out": out, "out_size": size(narrower(lines, last - 1, past)) if out else None,
            "lines": {name: [{"t": t, "p": round(of(*e), 4)} for t, e in drawn] for name, of in
                      (("upper", lambda u, d: u), ("middle", lambda u, d: (u + d) / 2), ("lower", lambda u, d: d))}}
