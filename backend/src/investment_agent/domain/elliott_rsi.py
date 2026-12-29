"""Sóng Elliott, Bài 10 (spec 2026-12-28-song-elliott-design.md): the lesson trusts a new high only when RSI passes its own old high as well, and
holds that RSI is highest in the third wave. Events only, each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from .elliott import five_waves

BESIDE = 5                  # sessions each side of the old high in which its RSI is read: RSI often peaks before the price


def _most(strength: Sequence[float | None], a: int, z: int) -> float | None:
    """The highest RSI of sessions a to z; none when one of them has none."""
    part = strength[max(0, a):z + 1]
    return None if not part or None in part else max(part)


def momentum_moments(closes: Sequence[float], strength: Sequence[float | None], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """ell_rsi_both, ell_rsi_alone: the first close over the newest high, by whether RSI is over that high's own; ell_rsi_fifth: five waves up whose fifth
    has less RSI at its most than the third."""
    both, alone = set(), set()
    highs = [p for p in pivots if p["kind"] == "high"]
    for p, later in zip(highs, [*highs[1:], None]):
        on = next((i for i in range(p["known"], later["known"] if later else len(closes)) if closes[i] > p["price"]), None)
        top = _most(strength, p["at"] - BESIDE, min(p["at"] + BESIDE, p["known"]))
        if on is not None and top is not None and strength[on] is not None:
            (both if strength[on] > top else alone).add(on)
    fifth = []
    for q in five_waves(pivots):
        third, last = (_most(strength, q[k - 1]["at"] + 1, q[k]["at"]) for k in (3, 5))
        if third is not None and last is not None and last < third:
            fifth.append(q[5]["known"])
    return {"ell_rsi_both": sorted(both), "ell_rsi_alone": sorted(alone), "ell_rsi_fifth": fifth}
