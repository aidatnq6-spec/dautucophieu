"""Mức rơi của cả sàn on Thị trường (spec 2027-01-01-muc-roi-ca-san-design.md): how far HOSE's tickers are under their own year's high, beside the
lows of VN-Index's past falls, and how many closed near the floor. Pure, public closes only; describes, never recommends."""

from __future__ import annotations

from collections import Counter
from statistics import median

DEEP = 0.15                       # a fall of VN-Index, over once it is this far above its low
YEAR, ENOUGH = 250, 200           # sessions of the high; the closes a ticker must have among them
NEAR_FLOOR, MANY = -0.065, 0.10   # HOSE's band is 7%, less the rounding of the price step; a session with many of them
MIN_TICKERS, RECENT, SINCE = 150, 60, "2018"


def _r(v: float) -> float:
    return round(v, 4) + 0.0  # no minus nought


def index_falls(level: list, deep=DEEP) -> list[tuple[int, int, bool]]:
    """(top, low, over) of each fall of `deep` or more, oldest first, as positions in `level`."""
    out, top, low, falling = [], 0, 0, False
    for i, v in enumerate(level):
        if not falling:
            if v >= level[top]:
                top = i
            elif v <= level[top] * (1 - deep):
                falling, low = True, i
        elif v < level[low]:
            low = i
        elif v >= level[low] * (1 + deep):
            out.append((top, low, True))
            falling, top = False, i
    return [*out, (top, low, False)] if falling else out


def falls_at(i: int, aligned: dict[str, list[float | None]]) -> dict[str, float]:
    """Each ticker's close of session i against its highest of the YEAR sessions ending there; only with ENOUGH closes."""
    out = {}
    for symbol, row in aligned.items():
        if row[i] is not None and len(kept := [c for c in row[max(0, i - YEAR + 1):i + 1] if c is not None]) >= ENOUGH:
            out[symbol] = row[i] / max(kept) - 1
    return out


def market_falls(index: list[tuple[str, float]], closes: dict[str, dict[str, float]], *, min_tickers: int = MIN_TICKERS) -> dict | None:
    """index: (ISO day, close) oldest first; closes: ticker -> {ISO day: adjusted close}, from the day it joined HOSE."""
    days, level = [d for d, _ in index], [v for _, v in index]
    aligned = {s: [c.get(d) for d in days] for s, c in closes.items()}

    def row(i: int) -> dict | None:
        falls = sorted(falls_at(i, aligned).values())
        if len(falls) < min_tickers:
            return None
        part = lambda at: _r(sum(f <= at + 1e-9 for f in falls) / len(falls))  # noqa: E731
        return {"date": days[i], "index": _r(level[i] / max(level[max(0, i - YEAR + 1):i + 1]) - 1), "tickers": len(falls), "median": _r(median(falls)),
                "from30": part(-0.3), "from50": part(-0.5), "from70": part(-0.7)}

    last = len(days) - 1
    now = row(last) if days else None
    if now is None:
        return None
    lows = [{**r, "over": over} for _, low, over in reversed(index_falls(level)) if days[low] >= SINCE and (r := row(low))]

    floor, counted = [0] * len(days), [0] * len(days)
    for prices in aligned.values():
        before = None
        for i, c in enumerate(prices):
            if c is None:
                continue
            if before is not None:
                counted[i] += 1
                floor[i] += c / before - 1 <= NEAR_FLOOR + 1e-9
            before = c
    told = [i for i in range(len(days)) if counted[i] >= min_tickers]
    session = lambda i: {"date": days[i], "floor": floor[i], "counted": counted[i]}  # noqa: E731
    many = Counter(days[i][:4] for i in told if floor[i] >= MANY * counted[i])
    return {"now": now, "lows": lows, "waiting": sum(r[last] is not None for r in aligned.values()) - now["tickers"],
            "floor": {"last": session(told[-1]), "most": session(max((i for i in told if i > last - RECENT), key=lambda i: floor[i] / counted[i], default=told[-1])),
                      "years": [{"year": y, "sessions": many[y]} for y in sorted({days[i][:4] for i in told}, reverse=True)]} if told else None}
