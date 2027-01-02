"""Nhóm dầu khí khi dầu biến động mạnh (spec 2027-01-02-nhac-chien-su-design.md, bước 4): what HOSE's oil tickers did, against the middle of the floor,
while Brent moved 10% in five days and over the month after. Pure and repeatable: chance is judged by moving the whole set of shock days
along the calendar, every possible step, so no random draw. A past relation; it forecasts nothing."""

from bisect import bisect_left, bisect_right
from datetime import date
from statistics import mean, median

SHOCK, SHOCK_DAYS, SHOCK_GAP_DAYS = 0.10, 5, 60
SPANS = {"week": 6, "month": 25}  # HOSE sessions from the last close before oil began to move
MIN_SHOCKS, MIN_SECTOR, MIN_FLOOR = 8, 3, 50
CHANCE = 0.05
SECTOR = "Dầu khí"
TICKERS = ("GAS", "PVD", "PVT", "PLX", "BSR")

Series = list[float | None]


def shock_windows(oil: list[tuple[date, float]], sign: int) -> list[tuple[date, date]]:
    """(the day oil began from, the day it had moved SHOCK) of each shock in one direction."""
    out: list[tuple[date, date]] = []
    for (start, a), (end, b) in zip(oil, oil[SHOCK_DAYS:]):
        if a > 0 and (b / a - 1) * sign >= SHOCK and (not out or (end - out[-1][1]).days >= SHOCK_GAP_DAYS):
            out.append((start, end))
    return out


def _forward(rows: list[list[str]], place: dict[str, int], sessions: int, span: int) -> Series:
    closes: Series = [None] * sessions
    for day, close in rows:
        if (i := place.get(day[:10])) is not None and float(close) > 0:
            closes[i] = float(close)
    return [b / a - 1 if a and b else None for a, b in zip(closes, closes[span:])]


def _middle(series: list[Series], least: int) -> Series:
    out: Series = []
    for values in zip(*series):
        known = [v for v in values if v is not None]
        out.append(median(known) if len(known) >= least else None)
    return out


def _measure(series: Series, floor: Series, at: list[int], first: int | None = None) -> tuple[dict, list[float | None]] | None:
    """The mean excess over the floor at the shocks, less its mean of every day, and for each way of moving the shock days (0: not moved) the
    share of moves at least as far from the usual. first: where the calendar starts, else the series' own first day. None under MIN_SHOCKS."""
    gap = [a - b if a is not None and b is not None else None for a, b in zip(series, floor)]
    seen = [gap[i] for i in at if i < len(gap) and gap[i] is not None]
    if len(seen) < MIN_SHOCKS:
        return None
    first = next(i for i, v in enumerate(gap) if v is not None) if first is None else first
    pool = gap[first:]
    usual, places, size = mean(v for v in pool if v is not None), [i - first for i in at if first <= i < len(gap)], len(pool)
    far: list[float | None] = []
    for step in range(size):
        values = [v for p in places if (v := pool[(p + step) % size]) is not None]
        far.append(abs(sum(values) / len(values) - usual) if len(values) >= MIN_SHOCKS else None)
    order = sorted(v for v in far if v is not None)
    shares = [None if v is None else (len(order) - bisect_left(order, v - 1e-12)) / len(order) for v in far]
    return {"n": len(seen), "excess": f"{mean(seen) - usual:.4f}", "above": sum(v > 0 for v in seen), "clear": shares[0] is not None and shares[0] < CHANCE}, shares


def _others(shares: list[list[float | None]]) -> dict:
    """How many measures of the other sectors are clear, and the share of moves of the shock days that give at least as many: the measures
    hang together (sectors, spans), so their number is not set against 5% of them."""
    if not shares:
        return {"tests": 0, "beyond": 0, "as_many": None}
    counts = [sum(s is not None and s < CHANCE for s in step) for step in zip(*shares)]
    return {"tests": len(shares), "beyond": counts[0], "as_many": f"{sum(c >= counts[0] for c in counts) / len(counts):.3f}"}


def oil_shocks(oil: list[tuple[date, float]], closes: dict[str, list[list[str]]], sectors: dict[str, str], sessions: list[date]) -> dict:
    """sessions: HOSE's trading days, oldest first. Each direction: the oil sector and TICKERS; then the other sectors together, both
    directions and spans, against chance."""
    place = {d.isoformat(): i for i, d in enumerate(sessions)}
    groups: dict[str, list[str]] = {}
    for s in closes:
        if s in sectors:
            groups.setdefault(sectors[s], []).append(s)
    at = {}
    for way, sign in (("up", 1), ("down", -1)):
        at[way] = [bisect_right(sessions, start) - 1 for start, _ in shock_windows(oil, sign) if start >= sessions[0]]
    found: dict = {way: {span: {} for span in SPANS} for way in at}
    others: list[list[float | None]] = []
    usable = dict.fromkeys(at, 0)
    for span, length in SPANS.items():
        ahead = {s: _forward(rows, place, len(sessions), length) for s, rows in closes.items() if s in sectors}
        floor = _middle(list(ahead.values()), MIN_FLOOR)
        subjects = {f"sector:{n}": _middle([ahead[s] for s in members], MIN_SECTOR) for n, members in groups.items()}
        subjects |= {s: ahead[s] for s in TICKERS if s in ahead}
        for way, places in at.items():
            if span == "week":
                usable[way] = sum(i < len(floor) and floor[i] is not None for i in places)
            start = next((i for i, v in enumerate(floor) if v is not None), 0)
            for name, series in subjects.items():
                other = name.startswith("sector:") and name != f"sector:{SECTOR}"
                if measured := _measure(series, floor, places, start if other else None):
                    found[way][span][name] = measured[0]
                    if other:
                        others.append(measured[1])
    rows = (("sector", f"sector:{SECTOR}"), *((s, s) for s in TICKERS))
    return {**{way: {"shocks": usable[way], "rows": [{"id": key, **{span: found[way][span].get(name) for span in SPANS}} for key, name in rows]} for way in at},
            "others": _others(others)}
