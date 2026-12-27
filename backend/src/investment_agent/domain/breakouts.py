"""Phá đỉnh, thủng đáy (DHE Bài 04, spec 2026-12-27): when a ticker first passes an old high or low, and whether the close or only the wick did.

The highs and lows are those of domain.swings, each used only after it was known and for REACH sessions."""

from __future__ import annotations

REACH = 250


def first_breaks(closes: list[float], highs: list[float | None], lows: list[float | None], pivots: list[dict], reach: int = REACH) -> list[dict]:
    """For each high and low: the first session that closed past it, and the first one before that whose wick alone passed it. highs, lows: None
    where the day's range is not stored."""
    out = []
    for p in pivots:
        up = p["kind"] == "high"
        past = lambda v: v is not None and (v > p["price"] if up else v < p["price"])  # noqa: E731,B023
        touched = closed = None
        for i in range(p["known"] + 1, min(len(closes), p["known"] + 1 + reach)):
            if past(closes[i]):
                closed = i
                break
            if touched is None and past((highs if up else lows)[i]):
                touched = i
        out.append({"kind": p["kind"], "at": p["at"], "price": p["price"], "closed": closed, "touched": touched})
    return out
