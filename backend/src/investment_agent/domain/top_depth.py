"""Nhịp giảm từ đỉnh (DHE cao cấp, Bài 05, spec 2026-12-28-nhip-giam-tu-dinh-design.md): the newest high a ticker has come 10% down from, and how high the
monthly RSI stood at it. What followed such highs was measured by group; this only names the group. It speaks of depth, never of a day to sell."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence

from investment_agent.market.indicators import rsi

from .swings import swings

SPAN = 250                  # sessions followed after the high was known, and so how long a high is told
EDGES = (60, 70, 80)        # groups of the monthly RSI, on the whole number shown


def group_of(strength: int) -> str:
    return "under60" if strength < 60 else "60" if strength < 70 else "70" if strength < 80 else "80"


def tops(days: Sequence[str], closes: Sequence[float]) -> list[dict]:
    """Every known high with a monthly RSI: the higher of the last two months finished by the day of the high, so nothing later is read."""
    ends = [i for i in range(len(days) - 1) if days[i][:7] != days[i + 1][:7]]
    monthly = rsi([closes[i] for i in ends])
    out = []
    for p in swings(list(closes))["pivots"]:
        if p["kind"] != "high":
            continue
        k = bisect_right(ends, p["at"])
        seen = [v for v in monthly[max(0, k - 2):k] if v is not None]
        if seen:
            strength = int(max(seen) + 0.5)
            out.append({**p, "rsi": strength, "group": group_of(strength)})
    return out


def top_now(rows: Sequence[tuple[str, float]]) -> dict | None:
    """rows: (day, adjusted close), oldest first. The newest known high while no close has passed it and it was known at most SPAN sessions ago;
    None otherwise, and when the monthly RSI at it cannot be told. fell: the lowest close since it was known, against the close it was known at."""
    if not rows:
        return None
    days, closes = [d for d, _ in rows], [c for _, c in rows]
    last = next((p for p in reversed(swings(closes)["pivots"]) if p["kind"] == "high"), None)
    top = next((t for t in reversed(tops(days, closes)) if last and t["at"] == last["at"]), None)
    if top is None or len(rows) - 1 - top["known"] > SPAN or max(closes[top["at"]:]) > top["price"]:
        return None
    since = closes[top["known"]:]
    return {"on": days[top["at"]], "price": top["price"], "known_on": days[top["known"]], "known_price": since[0], "low": min(since), "low_on": days[top["known"] + since.index(min(since))],
            "fell": round(min(since) / since[0] - 1, 4), "ago": len(rows) - 1 - top["known"], "bar": days[-1], "close": closes[-1], "away": round(closes[-1] / top["price"] - 1, 4),
            "rsi": top["rsi"], "group": top["group"]}
