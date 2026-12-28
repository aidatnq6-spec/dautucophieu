"""RSI theo bài (DHE cao cấp, Bài 01, spec 2026-12-28-rsi-theo-bai-design.md): where RSI(14) stands by day, week and month against the lesson's zones
(40 to 80 in a rise, 20 to 60 in a fall) and which close would bring it to a level. Finished bars only; it describes and foretells nothing."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from investment_agent.market.indicators import MIN_RSI_BARS, rsi, rsi_close

from .macd_state import months
from .moving_averages import sma, weeks
from .swings import swings

LEVELS = (20, 40, 60, 80)
BESIDE, WEAKER, REACH = 3, 2, 120   # sessions around a high its RSI peak is looked for in; points it must be under the one before; sessions a pair is followed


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


def divergences(closes: Sequence[float], strength: Sequence[float | None], pivots: Sequence[dict]) -> list[dict]:
    """Two highs in a row (domain/swings), the later one higher in price and at least WEAKER lower in RSI. at, prices, rsi, rsi_at: the pair;
    known: the session the later high was known; low: the low between them, the lesson's Confirm level; broken: the first close under it
    within REACH sessions of the later high, or None."""
    out, highs = [], [p for p in pivots if p["kind"] == "high"]

    def peak(p: dict) -> int | None:
        near = [i for i in range(max(0, p["at"] - BESIDE), min(p["at"] + BESIDE, p["known"]) + 1) if strength[i] is not None]
        return max(near, key=lambda i: strength[i], default=None)
    for a, z in zip(highs, highs[1:]):
        x, y = peak(a), peak(z)
        if z["price"] <= a["price"] or x is None or y is None or strength[y] >= strength[x] - WEAKER:
            continue
        low = next(p for p in pivots if p["kind"] == "low" and a["at"] < p["at"] < z["at"])
        out.append({"at": (a["at"], z["at"]), "prices": (a["price"], z["price"]), "rsi": (strength[x], strength[y]), "rsi_at": (x, y), "known": z["known"],
                    "low": {"at": low["at"], "price": low["price"]},
                    "broken": next((i for i in range(z["at"] + 1, min(len(closes), z["at"] + REACH + 1)) if closes[i] < low["price"]), None)})
    return out


def divergence_now(closes: Sequence[float]) -> dict | None:
    """The divergence of the two newest known highs, while no close has passed the later one and it is at most REACH sessions old."""
    pivots = swings(list(closes))["pivots"]
    last = next((p for p in reversed(pivots) if p["kind"] == "high"), None)
    found = divergences(closes, rsi(list(closes)), pivots)
    if not found or found[-1]["at"][1] != last["at"] or len(closes) - 1 - last["at"] > REACH or max(closes[last["at"]:]) > last["price"]:
        return None
    return found[-1]
