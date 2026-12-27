"""Độ rộng thị trường on Thị trường (DHE Bài 01, spec 2026-12-27): how many of HOSE's tickers go the way VN-Index goes.

The advance–decline line, the share of tickers above their 50-session average, the moves of the banks, VN30 and the rest over 20 and 60
sessions, and one label: VN-Index up RISE or more over 20 sessions while more than half of the tickers fell. The label comes with every past
time it was met and what VN-Index did over the next 60 sessions, beside the usual. Pure, public closes only; describes, never recommends.
A ticker without a close on both days of a comparison is not counted in it."""

from __future__ import annotations

import statistics
from collections.abc import Iterable

SPANS = (20, 60)
RISE = 0.03          # owner, 27/12/2026
SPAN, AFTER, APART, AVERAGE = 20, 60, 20, 50
MIN_TICKERS, MIN_GROUP, SHOWN = 150, 5, 250
LOPSIDED, YEAR, DEEP = 4, 250, -0.15  # DHE Bài 08: rising over falling tickers; sessions of the high; how far under it VN-Index is low


def _r(v: float) -> float:
    return round(v, 4) + 0.0  # no minus nought


def _summary(rows: list[dict]) -> dict:
    done = [r for r in rows if r["after"] is not None]
    if not done:
        return {"counted": 0, "up": 0, "median": None, "median_worst": None}
    return {"counted": len(done), "up": sum(r["after"] > 0 for r in done), "median": _r(statistics.median(r["after"] for r in done)),
            "median_worst": _r(statistics.median(r["worst"] for r in done))}


def lopsided(index: list[tuple[str, float]], up: list[int], down: list[int], *, min_tickers: int = MIN_TICKERS) -> dict:
    """Sessions on which LOPSIDED times as many tickers rose as fell, or fell as rose, and VN-Index 60 sessions later. low: the close before the
    session was DEEP or more under the highest of the YEAR before. Marks and the usual are at least APART sessions apart."""
    days, level = [d for d, _ in index], [v for _, v in index]
    n = len(level)
    told = [up[i] + down[i] >= min_tickers for i in range(n)]
    way = ["up" if told[i] and up[i] >= LOPSIDED * down[i] else "down" if told[i] and down[i] >= LOPSIDED * up[i] else None for i in range(n)]
    low = [i >= YEAR and level[i - 1] / max(level[i - YEAR:i]) - 1 <= DEEP for i in range(n)]

    def after(marks: list[int]) -> dict:
        rows = []
        for i in marks:
            ahead = level[i:i + AFTER + 1]
            done = len(ahead) > AFTER
            rows.append({"after": _r(ahead[-1] / level[i] - 1) if done else None, "worst": _r(min(ahead) / level[i] - 1) if done else None})
        return _summary(rows)

    def apart(ok) -> list[int]:
        marks: list[int] = []
        for i in range(YEAR, n):
            if told[i] and ok(i) and (not marks or i - marks[-1] >= APART):
                marks.append(i)
        return marks
    row = lambda i: {"date": days[i], "up": up[i], "down": down[i], "way": way[i], "low": low[i], "index": _r(level[i] / level[i - 1] - 1)}  # noqa: E731
    return {"last": row(n - 1), "recent": [row(i) for i in range(max(1, n - AFTER), n) if way[i]],
            "since": next((days[i] for i in range(YEAR, n) if told[i]), None),
            "groups": {"up_low": after(apart(lambda i: way[i] == "up" and low[i])), "low": after(apart(lambda i: low[i])),
                       "up": after(apart(lambda i: way[i] == "up")), "down": after(apart(lambda i: way[i] == "down")), "usual": after(apart(lambda i: True))}}


def market_breadth(index: list[tuple[str, float]], closes: dict[str, dict[str, float]], *, banks: Iterable[str], vn30: Iterable[str],
                   min_tickers: int = MIN_TICKERS, min_group: int = MIN_GROUP) -> dict | None:
    """index: (ISO day, close) oldest first, ending on the session shown; closes: ticker -> {ISO day: adjusted close}."""
    n = len(index)
    if n <= max(SPANS):
        return None
    days, level = [d for d, _ in index], [v for _, v in index]
    up, down, above, averaged, up20, down20, both20 = ([0] * n for _ in range(7))
    aligned: dict[str, list[float | None]] = {}
    for symbol, prices in closes.items():
        row = aligned[symbol] = [prices.get(d) for d in days]
        kept: list[float] = []
        total, before = 0.0, None
        for i, c in enumerate(row):
            if c is None:
                continue
            if before is not None:
                up[i] += c > before
                down[i] += c < before
            before = c
            kept.append(c)
            total += c
            if len(kept) > AVERAGE:
                total -= kept[-AVERAGE - 1]
            if len(kept) >= AVERAGE:
                averaged[i] += 1
                above[i] += c > total / AVERAGE + 1e-9
            if i >= SPAN and (then := row[i - SPAN]) is not None:
                both20[i] += 1
                up20[i] += c > then
                down20[i] += c < then

    banks, vn30, last = set(banks), set(vn30), n - 1
    members = {"banks": [s for s in aligned if s in banks], "vn30": [s for s in aligned if s in vn30],
               "rest": [s for s in aligned if s not in banks and s not in vn30]}

    def changes(symbols: Iterable[str], span: int) -> list[float]:
        return [b / a - 1 for s in symbols if (a := aligned[s][last - span]) is not None and (b := aligned[s][last]) is not None]

    moves = []
    for span in SPANS:
        every = changes(aligned, span)
        groups = {name: {"tickers": len(c), "median": _r(statistics.median(c)) if len(c) >= min_group else None}
                  for name, symbols in members.items() for c in [changes(symbols, span)]}
        moves.append({"sessions": span, "index": _r(level[last] / level[last - span] - 1), "up": sum(c > 0 for c in every),
                      "down": sum(c < 0 for c in every), "groups": groups})

    first = max(0, n - SHOWN)
    line, running = [], 0
    for i in range(first, n):
        running += up[i] - down[i] if i > first else 0
        line.append({"date": days[i], "index": level[i], "ad": running})

    start = next((i for i in range(SPAN, n) if averaged[i] >= min_tickers), None)

    def rose(i: int) -> bool:
        return level[i] / level[i - SPAN] - 1 >= RISE

    def mostly_fell(i: int) -> bool:
        return down20[i] * 2 > both20[i]

    def follow(i: int) -> dict:
        ahead = level[i:i + AFTER + 1]
        done = len(ahead) > AFTER
        return {"date": days[i], "rise": _r(level[i] / level[i - SPAN] - 1), "up": up20[i], "down": down20[i],
                "after": _r(ahead[-1] / level[i] - 1) if done else None, "worst": _r(min(ahead) / level[i] - 1) if done else None}

    state = history = None
    if start is not None:
        state = "no_rise" if not rose(last) else "weak_rise" if mostly_fell(last) else "broad_rise"
        marks: list[int] = []
        for i in range(start, n):
            if rose(i) and mostly_fell(i) and (not marks or i - marks[-1] >= APART):
                marks.append(i)
        episodes = [follow(i) for i in marks]
        history = {"from": days[start], "episodes": episodes, "weak": _summary(episodes),
                   "usual": _summary([follow(i) for i in range(start, n, APART)])}
    return {"end": days[last], "above_ma50": {"above": above[last], "counted": averaged[last]}, "moves": moves, "line": line,
            "state": state, "history": history, "lopsided": lopsided(index, up, down, min_tickers=min_tickers)}
