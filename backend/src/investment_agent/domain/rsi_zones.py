"""RSI theo bài (DHE cao cấp, Bài 01, spec 2026-12-28-rsi-theo-bai-design.md): where RSI(14) stands by day, week and month against the lesson's zones
(40 to 80 in a rise, 20 to 60 in a fall) and which close would bring it to a level. Finished bars only; it describes and foretells nothing."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from investment_agent.market.indicators import MIN_RSI_BARS, rsi, rsi_close

from .divergence import REACH, divergences
from .macd_state import months
from .moving_averages import sma, weeks
from .swings import swings

LEVELS = (20, 40, 60, 80)


def zone(value: float) -> str:
    """"both" is the part the two zones share; "up" and "down" belong to one of them; the ends lie at or past 80 and 20."""
    return "under20" if value <= 20 else "down" if value < 40 else "both" if value < 60 else "up" if value < 80 else "over80"


def trend_of(closes: Sequence[float]) -> str | None:
    """"up" while the 50-day average is over the 200-day one, "down" while under: the trend the lesson's zones were measured with."""
    fast, slow = (sma(closes, n)[-1] if closes else None for n in (50, 200))
    return None if slow is None or fast == slow else "up" if fast > slow else "down"


def frames(rows: Sequence[tuple[date, float]], now: datetime) -> dict[str, dict | None]:
    """rows: finished sessions, oldest first. price: the close of the bar after the finished ones, so of the week or month still running; away: from
    the newest close."""
    bars = {"day": list(rows), "week": [(start, c) for _, start, c in weeks(rows, now)], "month": [(start, c) for _, start, c in months(rows, now)]}
    out: dict[str, dict | None] = {}
    for name, done in bars.items():
        closes = [c for _, c in done]
        if len(closes) < MIN_RSI_BARS:
            out[name] = None
            continue
        value = round(rsi(closes)[-1], 1)
        levels = [(level, rsi_close(closes, level)) for level in LEVELS]
        out[name] = {"rsi": value, "zone": zone(value), "bar": done[-1][0].isoformat(),
                     "levels": [{"level": level, "price": price and round(price, 2), "away": price and round(price / rows[-1][1] - 1, 4)} for level, price in levels]}
    return out


def divergence_now(closes: Sequence[float]) -> dict | None:
    """The divergence of the two newest known highs, while no close has passed the later one and it is at most REACH sessions old."""
    pivots = swings(list(closes))["pivots"]
    last = next((p for p in reversed(pivots) if p["kind"] == "high"), None)
    found = divergences(closes, rsi(list(closes)), pivots)
    if not found or found[-1]["at"][1] != last["at"] or len(closes) - 1 - last["at"] > REACH or max(closes[last["at"]:]) > last["price"]:
        return None
    return found[-1]
