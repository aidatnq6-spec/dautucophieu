"""Mã đã rơi sâu thì sau đó ra sao on Thống kê lịch sử (spec 2027-01-01-ma-roi-sau-design.md): HOSE's tickers by how far they were under their own year's
high when VN-Index was deep too, and what each did in the 250 sessions after. Two ways of buying, as they disagree on the gain. Pure, public closes only;
a ticker is put in its group with closes up to the day of buying alone. Describes, never recommends."""

from __future__ import annotations

from statistics import median

from .market_falls import MIN_TICKERS, YEAR, falls_at

DEEP, BACK = 0.15, 0.05         # VN-Index under its year's high: a fall begins; the next one only after it came back this near
STEP, HOLD = 20, 250            # sessions between two buys when spread; sessions held
GAIN, LOSS = 0.5, -0.3
GROUPS = (("under30", -0.3), ("from30", -0.5), ("from50", None))  # name, the fall it stops short of


def _r(v: float) -> float:
    return round(v, 4) + 0.0  # no minus nought


def _off_high(level: list[float], i: int) -> float:
    return level[i] / max(level[max(0, i - YEAR + 1):i + 1]) - 1


def _group(fall: float) -> str:
    return next(name for name, end in GROUPS if end is None or fall > end + 1e-9)


def buy_days(level: list[float]) -> tuple[list[int], list[int]]:
    """Positions bought at: once a fall, and every STEP sessions while VN-Index stays DEEP. The first year has no full high, so none there."""
    once, spread, armed = [], [], True
    for i in range(YEAR - 1, len(level)):
        off = _off_high(level, i)
        if off <= -DEEP + 1e-9:
            if armed:
                once.append(i)
                armed = False
            if not spread or i - spread[-1] >= STEP:
                spread.append(i)
        elif off > -BACK:
            armed = True
    return once, spread


def _told(buys: list[tuple[str, float, float]]) -> list[dict]:
    """buys: (group, result after HOLD sessions, worst close on the way)."""
    out = []
    for name, _ in GROUPS:
        mine = [(end, worst) for g, end, worst in buys if g == name]
        n = len(mine)
        out.append({"group": name, "buys": n, "median": _r(median(e for e, _ in mine)) if n else None,
                    "up50": _r(sum(e >= GAIN - 1e-9 for e, _ in mine) / n) if n else None, "loss30": _r(sum(w <= LOSS + 1e-9 for _, w in mine) / n) if n else None})
    return out


def deep_stocks(index: list[tuple[str, float]], closes: dict[str, dict[str, float]], *, min_tickers: int = MIN_TICKERS) -> dict | None:
    """index: (ISO day, close) oldest first; closes: ticker -> {ISO day: adjusted close}, from the day it joined HOSE."""
    days, level = [d for d, _ in index], [v for _, v in index]
    if len(days) < YEAR:
        return None
    aligned = {s: [c.get(d) for d in days] for s, c in closes.items()}
    once, spread = buy_days(level)
    kept: dict[int, list] = {}
    for i in {*once, *spread}:
        if i + HOLD >= len(days) or len(falls := falls_at(i, aligned)) < min_tickers:
            continue
        kept[i] = []
        for symbol, fall in falls.items():
            bought = aligned[symbol][i]
            after = [c for c in aligned[symbol][i + 1:i + HOLD + 1] if c is not None]
            if after:  # a ticker not traded on the last day counts at its newest close
                kept[i].append((_group(fall), after[-1] / bought - 1, min(after) / bought - 1))
    way = lambda ix: {"days": sum(i in kept for i in ix), "groups": _told([b for i in ix for b in kept.get(i, [])])}  # noqa: E731
    first, second = way(once), way(spread)
    risks = [[g["loss30"] for g in w["groups"]] for w in (first, second)]
    return {"from": days[0], "date": days[-1], "index": _r(_off_high(level, len(level) - 1)), "once": first, "spread": second,
            "deeper_loses_more": None if any(r is None for w in risks for r in w) else all(a < b < c for a, b, c in risks),
            "falls": [{"date": days[i], "index": _r(_off_high(level, i)), "groups": _told(kept[i])} for i in reversed(once) if i in kept],
            "waiting": [days[i] for i in once if i + HOLD >= len(days)]}


def ticker_fall(index: list[tuple[str, float]], closes: dict[str, float], groups: list[dict]) -> dict | None:
    """One ticker's fall on the newest session; groups: those of buying once. The share that lost more only while VN-Index is DEEP, as nothing else was measured."""
    if not index:
        return None
    level, last = [v for _, v in index], len(index) - 1
    fall = falls_at(last, {"": [closes.get(d) for d, _ in index]}).get("")
    if fall is None:
        return None
    off, name = _off_high(level, last), _group(fall)
    told = next((g for g in groups if g["group"] == name), None) if off <= -DEEP + 1e-9 else None
    return {"date": index[last][0], "fall": _r(fall), "group": name, "index": _r(off), "loss30": told["loss30"] if told else None, "buys": told["buys"] if told else None}
