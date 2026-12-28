"""Phá đỉnh, thủng đáy của các mã theo dõi (DHE Bài 04, spec 2026-12-27): which tickers closed past an old high or low in the last sessions,
or passed it with the wick alone. Closes come from the long store, whose past follows dividends and splits; a day's high, low and volume from
the price store, the high and low as a share of that day's close, so an old scale there does no harm. Read only; nothing is filled in."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.domain.breakouts import first_breaks
from investment_agent.domain.lesson_patterns import doubles
from investment_agent.domain.swings import swings

from .indicators import rsi
from .price_history import PriceHistoryStore

RECENT, USUAL = 20, 20  # sessions looked at; sessions the volume is set beside


def range_marks(closes: list[tuple[str, float]], at: int, i: int) -> dict:
    """The lesson's two marks after a close over an old high (DHE Bài 05): the high plus 0,5 and 1 times the fall that followed it."""
    top, base = closes[at][1], min(c for _, c in closes[at:i])
    marks = []
    for times in (0.5, 1.0):
        price = top + times * (top - base)
        marks.append({"times": times, "price": round(price, 2), "reached": next((d for d, c in closes[i:] if c >= price), None)})
    return {"base": base, "base_lost": any(c < base for _, c in closes[i:]), "marks": marks}


def ticker_breaks(closes: list[tuple[str, float]], bars: list[tuple], recent: int = RECENT) -> list[dict]:
    """closes: (day, adjusted close); bars: (day, high, low, close, volume). Newest first; the farthest level when one session passes several.
    rsi: RSI(14) by day at the close of the break, as a whole number. double: the days of the two lows on one level that session closed under."""
    level = [c for _, c in closes]
    strength = rsi(level)
    by_day = {b[0].isoformat(): b for b in bars}

    def side(at):
        return [None if (b := by_day.get(d)) is None or not b[3] else c * float(b[at] / b[3]) for d, c in closes]
    found: dict[tuple, dict] = {}
    pivots = swings(level)["pivots"]
    twice = {d["on"]: [closes[d["first"]][0], closes[d["second"]][0]] for d in doubles(level, pivots) if (d["kind"], d["way"]) == ("low", "down")}
    for p in first_breaks(level, side(1), side(2), pivots):
        up = p["kind"] == "high"
        i, how = (p["closed"], "close") if p["closed"] is not None else (p["touched"], "wick")
        if i is None or i < len(closes) - recent:
            continue
        old = found.get((i, up, how))
        if old is None or (p["price"] > old["level"] if up else p["price"] < old["level"]):
            found[(i, up, how)] = {"kind": p["kind"], "how": how, "on": closes[i][0], "level": p["price"], "level_on": closes[p["at"]][0], "ago": len(closes) - 1 - i,
                                   "rsi": None if strength[i] is None else int(strength[i] + 0.5), "double": twice.get(i) if not up and how == "close" else None,
                                   "range": range_marks(closes, p["at"], i) if up and how == "close" else None}
    days = [b[0].isoformat() for b in bars]
    for row in found.values():
        k = days.index(row["on"]) if row["on"] in days else -1
        usual = sum(b[4] for b in bars[k - USUAL:k]) / USUAL if k >= USUAL else 0
        row |= {"volume_ratio": round(bars[k][4] / usual, 1) if usual else None, "close": level[-1], "away": round(level[-1] / row["level"] - 1, 4),
                "holds": level[-1] > row["level"] if row["kind"] == "high" else level[-1] < row["level"]}
    return sorted(found.values(), key=lambda r: (r["on"], r["how"] == "close"), reverse=True)


def breaks_board(data_dir: Path, symbols: list[str], bars: Callable[[str], list]) -> dict:
    """rows: every break of the last RECENT sessions, newest first; missing: tickers without a close of the newest session on file."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    current = [s for s in symbols if read[s] and read[s][-1][0] == newest]
    rows = [{"symbol": s, **row} for s in current for row in ticker_breaks(read[s], bars(s))]
    return {"date": newest and date.fromisoformat(newest).isoformat(), "recent": RECENT, "checked": len(current), "missing": [s for s in symbols if s not in current],
            "rows": sorted(rows, key=lambda r: (r["on"], r["how"] == "close"), reverse=True)}
