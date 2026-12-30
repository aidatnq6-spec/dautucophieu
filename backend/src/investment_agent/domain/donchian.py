"""Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, spec 2026-12-28-phan-ky-macd-tuan-design.md): the highest high and the lowest low of the last 20
finished weeks, wicks included, the line half way between them, and how wide that is against the two years before. A picture, never a signal."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

SPAN = 20                  # weeks
DAYS = 250                 # as PAST for the daily channel of 20 sessions (29/12/2026): about a year
PAST = 103                 # the widths a width is ranked against: with its own week, two years
NARROW, WIDE = 0.20, 0.50  # share of those that were narrower
LEVEL = 10                 # Elliott, Bài 14: sessions an edge has not moved to be the lesson's flat edge, which gives no number
BIG = 1.5                  # as above for its strong candle: the body against the mean body of the SPAN sessions before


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


def first_outs(lines: Sequence[tuple[float, float] | None], closes: Sequence[float]) -> list[tuple[int, str]]:
    """The closes past the channel of the SPAN bars before them, when none went past it that way in the SPAN bars before."""
    out, last = [], {"up": -SPAN - 1, "down": -SPAN - 1}
    for k in range(1, len(closes)):
        if lines[k - 1] is None:
            continue
        way = "up" if closes[k] > lines[k - 1][0] else "down" if closes[k] < lines[k - 1][1] else None
        if way:
            if k - last[way] > SPAN:
                out.append((k, way))
            last[way] = k
    return out


def level_for(lines: Sequence[tuple[float, float] | None], k: int, way: str) -> int:
    """How many bars up to and with k the upper (up) or lower edge has been where it is at k."""
    side, n = 0 if way == "up" else 1, 1
    while k - n >= 0 and lines[k - n] is not None and lines[k - n][side] == lines[k][side]:
        n += 1
    return n


def levels(bars: Sequence[tuple[date, float, float, float]]) -> dict[str, int] | None:
    """level_for() of both edges of the newest session or week. bars: date, high, low, close."""
    lines = edges([d[1] for d in bars], [d[2] for d in bars])
    return {"upper": level_for(lines, len(lines) - 1, "up"), "lower": level_for(lines, len(lines) - 1, "down")} if lines and lines[-1] else None


def big_body(opens: Sequence[float], closes: Sequence[float], k: int, way: str) -> bool | None:
    """None without SPAN candles before it. A candle against the way is not a big one."""
    if k < SPAN:
        return None
    body = lambda i: (closes[i] - opens[i]) / closes[i]  # noqa: E731
    usual = sum(abs(body(i)) for i in range(k - SPAN, k)) / SPAN
    return body(k) * (1 if way == "up" else -1) >= BIG * usual > 0


def break_now(days: Sequence[tuple[date, float, float, float, float]]) -> dict | None:
    """The newest first close past the channel in the last SPAN finished sessions, or weeks. days: date, open, high, low, close. edge: the one passed, level: how
    long it had not moved; back: the first close on its other side since, inside: whether the last close is there too."""
    lines, closes = edges([d[2] for d in days], [d[3] for d in days]), [d[4] for d in days]
    last, found = len(days) - 1, first_outs(lines, closes)
    if not found or last - found[-1][0] >= SPAN:
        return None
    k, way = found[-1]
    edge = lines[k - 1][0 if way == "up" else 1]
    lost = [closes[i] < edge if way == "up" else closes[i] > edge for i in range(k + 1, last + 1)]
    big = big_body([d[1] for d in days], closes, k, way)
    return {"way": way, "on": days[k][0].isoformat(), "ago": last - k, "edge": round(edge, 4), "level": level_for(lines, k - 1, way), "body": None if big is None else "big" if big else "small",
            "back": days[k + 1 + lost.index(True)][0].isoformat() if True in lost else None, "inside": bool(lost and lost[-1])}


def middle_now(days: Sequence[tuple[date, float, float, float, float]]) -> dict | None:
    """The newest close across the middle line of the SPAN sessions before it, within SPAN sessions and while neither edge of that day's channel has been
    touched since (Chuyên đề Donchian). days: date, open, high, low, close."""
    lines, last = edges([d[2] for d in days], [d[3] for d in days]), len(days) - 1
    half = lambda e: (e[0] + e[1]) / 2  # noqa: E731
    for k in range(last, max(SPAN, last - SPAN), -1):
        (upper, lower), over = lines[k - 1], days[k][4] - half(lines[k - 1])
        before = days[k - 1][4] - half(lines[k - 2])
        if over < 0 <= before or over > 0 >= before:
            if any(d[2] >= upper or d[3] <= lower for d in days[k + 1:]):
                return None
            return {"way": "up" if over > 0 else "down", "on": days[k][0].isoformat(), "ago": last - k, "middle": round(half(lines[k - 1]), 4), "upper": round(upper, 4), "lower": round(lower, 4)}
    return None
