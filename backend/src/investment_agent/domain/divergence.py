"""Phân kỳ RSI (DHE cao cấp, Bài 01, spec 2026-12-28-rsi-theo-bai-design.md): a higher price high on a weaker RSI, and the low that confirms it."""

from __future__ import annotations

from collections.abc import Sequence

BESIDE, WEAKER, REACH = 3, 2, 120   # sessions around a high its RSI peak is looked for in; points it must be under the one before; sessions a pair is followed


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
