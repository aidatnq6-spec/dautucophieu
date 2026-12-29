"""Sóng Elliott, Bài 09 (spec 2026-12-28-song-elliott-design.md): the lesson holds that a correction needs structure, depth and time, and that a
triangle ends where it trades least. Events only, each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from .elliott import SMALL, _correction, leg_volume
from .swings import swings

ENOUGH = 1 / 3              # of the rise, the lesson's own; it gives no number for time, so that is set against the rise's


def _wanting(q: Sequence[dict]) -> bool:
    """A flat or zigzag in a rise that gave back under ENOUGH of it in fewer sessions than it took."""
    start, top, a, _, c = q
    given = (top["price"] - min(a["price"], c["price"])) / (top["price"] - start["price"])
    return _correction(*(x["price"] for x in q)) is not None and given < ENOUGH and c["at"] - top["at"] < top["at"] - start["at"]


def _least_at_e(volume: Sequence[float], q: Sequence[dict]) -> bool:
    """A rise, then a narrowing triangle A to E that keeps its start, with less volume a session in E than in any wave before."""
    start, _, a, b, c, d, e = (x["price"] for x in q)
    if not (start < a < c < e and d < b):
        return False
    legs = [leg_volume(volume, x, z) for x, z in zip(q[1:], q[2:])]
    return 0 < legs[-1] < min(legs[:-1])


def balance_moments(closes: Sequence[float], volume: Sequence[float]) -> dict[str, list[int]]:
    pivots = swings(list(closes), SMALL)["pivots"]
    lows = [k for k, p in enumerate(pivots) if p["kind"] == "low"]
    return {"ell_shallow": [pivots[k + 4]["known"] for k in lows if k + 4 < len(pivots) and _wanting(pivots[k:k + 5])],
            "ell_tri_least": [pivots[k + 6]["known"] for k in lows if k + 6 < len(pivots) and _least_at_e(volume, pivots[k:k + 7])]}
