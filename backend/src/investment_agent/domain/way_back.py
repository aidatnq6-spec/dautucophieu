"""Bao lâu về lại đỉnh cũ (Elliott, Bài 24; spec 2026-12-28-song-elliott-design.md): the running fall from the highest close, and the falls as deep that the
series had before. What was measured of such falls on VN100 stands with the words on the page. Describes; it foretells no day."""

from __future__ import annotations

from collections.abc import Sequence

FLOORS = (0.4, 0.3, 0.2, 0.1)
EPS = 1e-9


def way_back(closes: Sequence[float]) -> dict | None:
    """None while the last close is under 10% off the highest one. top: that high's session; off: how far under it the last close is; floor: the deepest of
    10, 20, 30, 40% it has reached now; past: the earlier falls from a highest close that went `floor` deep, the high and the session back at it. An earlier
    fall is over by definition: one that never came back would still be the running one."""
    tops, top, low = [], 0, 0
    for i, c in enumerate(closes):
        if c >= closes[top]:
            tops.append((top, i, 1 - closes[low] / closes[top]))
            top = low = i
        elif c < closes[low]:
            low = i
    if not closes:
        return None
    off = 1 - closes[-1] / closes[top]
    floor = next((f for f in FLOORS if off >= f - EPS), None)
    if floor is None:
        return None
    return {"top": top, "off": off, "floor": floor, "sessions": len(closes) - 1 - top, "past": [{"top": a, "back": b} for a, b, deep in tops if deep >= floor - EPS]}
