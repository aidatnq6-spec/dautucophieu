"""The reversal and continuation patterns of the advanced course's Bài 05 (spec 2026-12-28-nhip-giam-tu-dinh-design.md), from the known highs and lows of
domain.swings and closes alone. Each session is the first at which the pattern could be told; the two sides of a pattern exclude one another."""

from __future__ import annotations

from collections.abc import Callable, Sequence

SAME = 0.03                 # two highs, or two lows, this near are one level
WAIT = 120                  # sessions a pattern may take to be settled after its last point is known


def _first(closes: Sequence[float], pivot: dict, up: Callable[[int], float], down: Callable[[int], float]) -> tuple[str, int] | None:
    for i in range(pivot["known"], min(len(closes), pivot["known"] + WAIT)):
        if closes[i] > up(i):
            return "up", i
        if closes[i] < down(i):
            return "down", i
    return None


def doubles(closes: Sequence[float], pivots: Sequence[dict]) -> list[dict]:
    """Two highs (kind "high") or two lows next to each other on one level, and the first close past the level or past the turn between them."""
    out = []
    for a, mid, b in zip(pivots, pivots[1:], pivots[2:]):
        if abs(b["price"] / a["price"] - 1) > SAME:
            continue
        high = a["kind"] == "high"
        level = (max if high else min)(a["price"], b["price"])
        top, base = (level, mid["price"]) if high else (mid["price"], level)
        if found := _first(closes, b, lambda i: top, lambda i: base):  # noqa: B023
            out.append({"kind": a["kind"], "way": found[0], "on": found[1], "level": level, "first": a["at"], "second": b["at"]})
    return out
