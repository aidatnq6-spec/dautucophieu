"""Nhịp chỉnh (DHE cao cấp, Bài 03, spec 2026-12-28-nhip-chinh-design.md): in a rise, EMA6 over MA10 over MA30, how deep the red Heiken Ashi candles
have gone: to EMA6 or MA10, or to MA30, the lesson's base line. Heiken Ashi only names a session's colour; every price told is a real one."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from statistics import quantiles

from investment_agent.market.indicators import rsi

from .moving_averages import sma

FAST, MIDDLE, BASE = 6, 10, 30
SEEN = 20   # sessions a finished dip stays worth telling, the shorter horizon it was measured at
TOLD, ENOUGH = 5, 8   # finished dips named with their RSI; finished dips needed before their usual range is told


def ema(values: Sequence[float], n: int) -> list[float]:
    out: list[float] = []
    for v in values:
        out.append(v if not out else out[-1] + 2 / (n + 1) * (v - out[-1]))
    return out


def heiken(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> tuple[list[float], list[float]]:
    """(open, close) of each Heiken Ashi candle; green when the close is over the open."""
    ends = [(o + h + lo + c) / 4 for o, h, lo, c in zip(opens, high, low, close)]
    starts: list[float] = []
    for i in range(len(ends)):
        starts.append((starts[-1] + ends[i - 1]) / 2 if i else (opens[0] + close[0]) / 2)
    return starts, ends


def averages(close: Sequence[float]) -> tuple[list[float | None], list[float | None], list[float | None]]:
    """EMA6, told once it has forgotten its first close, MA10 and MA30."""
    return [v if i >= 3 * FAST - 1 else None for i, v in enumerate(ema(close, FAST))], sma(close, MIDDLE), sma(close, BASE)


def layers(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> list[str | None]:
    """"up" where a green candle stands wholly over EMA6 > MA10 > MA30, "down" where a red one stands wholly under them the other way."""
    (starts, ends), (fast, middle, base) = heiken(opens, high, low, close), averages(close)
    return [None if b is None else "up" if z > a and min(a, z) > f > m > b else "down" if z < a and max(a, z) < f < m < b else None
            for a, z, f, m, b in zip(starts, ends, fast, middle, base)]


def dips(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> list[dict]:
    """Each dip: from (its first red candle, right after a green one with the averages in the order of a rise), end (the first green one after,
    None while red), depth ("base": a low at or under MA30; "near": at or under EMA6 or MA10; None: neither), base_at (its first touch of MA30)."""
    (starts, ends), (fast, middle, base) = heiken(opens, high, low, close), averages(close)
    green = [z > a for a, z in zip(starts, ends)]
    out, run = [], None
    for k in range(BASE, len(close)):
        if run is not None and green[k]:
            run["end"], run = k, None
        elif run is None and not green[k] and green[k - 1] and fast[k - 1] > middle[k - 1] > base[k - 1]:
            run = {"from": k, "end": None, "depth": None, "base_at": None}
            out.append(run)
        if run is not None:
            if low[k] <= base[k] and run["base_at"] is None:
                run |= {"depth": "base", "base_at": k}
            elif run["depth"] is None and low[k] <= max(fast[k], middle[k]):
                run["depth"] = "near"
    return out


def rsi_lows(found: Sequence[dict], strength: Sequence[float | None], days: Sequence[date]) -> dict:
    """The lowest RSI of each dip (Elliott, Bài 22): of the running one so far, of the newest finished ones, and the range the middle half of all the
    finished ones lies in, None while they are few. It tells how deep the ticker's own dips went, nothing of what follows."""
    low = lambda d: min(strength[d["from"]:len(strength) if d["end"] is None else d["end"] + 1])  # noqa: E731
    done, running = [d for d in found if d["end"] is not None], next((d for d in found if d["end"] is None), None)
    parts = quantiles([low(d) for d in done], n=4, method="inclusive") if len(done) >= ENOUGH else None
    return {"running": running and round(low(running), 1), "count": len(done), "usual": parts and [round(parts[0], 1), round(parts[2], 1)],
            "past": [{"from": days[d["from"]].isoformat(), "end": days[d["end"]].isoformat(), "low": round(low(d), 1)} for d in done[:-TOLD - 1:-1]]}


def bounces(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> list[dict]:
    """The dips of a fall, EMA6 under MA10 under MA30: the green candles after a red one, how high their wicks reached, and the first red one after. It is
    dips() of the prices turned over (Elliott, Bài 16)."""
    turned = lambda line: [-v for v in line]  # noqa: E731
    return dips(turned(opens), turned(low), turned(high), turned(close))


def fall_now(fast: Sequence[float | None], middle: Sequence[float | None], base: Sequence[float | None]) -> tuple[int, bool] | None:
    """The bar the running fall began at, its first full order down since the averages last stood in the order of a rise, and whether that rise was read.
    None once they stand in the order of a rise again, or with no full order down since."""
    start = None
    for k in range(len(base) - 1, BASE - 2, -1):
        if fast[k] > middle[k] > base[k]:
            return None if start is None else (start, True)
        if fast[k] < middle[k] < base[k]:
            start = k
    return None if start is None else (start, False)


def now_of(rows: Sequence[tuple[date, float, float, float, float]]) -> dict | None:
    """rows: (day, open, high, low, close) of finished sessions, oldest first. order: "up", "down" or None (mixed); dip, bounce: the newest one, running
    or ended within SEEN sessions, a bounce only of the running fall; fall: its first day and its sessions so far, whole False when it may be older than
    the rows; lows: rsi_lows of the dips. None with fewer than BASE sessions."""
    if len(rows) < BASE:
        return None
    opens, high, low, close = ([r[k] for r in rows] for k in range(1, 5))
    (starts, ends), (fast, middle, base) = heiken(opens, high, low, close), averages(close)
    last, (f, m, b) = len(rows) - 1, (line[-1] for line in (fast, middle, base))
    day = lambda i: None if i is None else rows[i][0].isoformat()  # noqa: E731

    def newest(told: list[dict]) -> dict | None:
        d = next((d for d in told[-1:] if d["end"] is None or last - d["end"] < SEEN), None)
        return d and {"from": day(d["from"]), "end": day(d["end"]), "depth": d["depth"], "base_at": day(d["base_at"]), "sessions": None if d["end"] is None else last - d["end"]}
    found = dips(opens, high, low, close)
    fall, bounce = fall_now(fast, middle, base), newest(bounces(opens, high, low, close))
    return {"order": "up" if f > m > b else "down" if f < m < b else None, "green": ends[-1] > starts[-1], "close": close[-1], "fast": round(f, 2), "middle": round(m, 2), "base": round(b, 2),
            "dip": newest(found), "lows": rsi_lows(found, rsi(close), [r[0] for r in rows]), "bounce": bounce if fall and bounce and bounce["from"] >= day(fall[0]) else None,
            "fall": fall and {"from": day(fall[0]), "sessions": last - fall[0] + 1, "whole": fall[1]}}
