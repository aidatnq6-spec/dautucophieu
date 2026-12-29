"""Sóng Elliott, Bài 11 (spec 2026-12-28-song-elliott-design.md): the channel along points 2-4 that ends five waves, the channel of a correction with its
middle line and its high B, and the count of the waves in a fall. Events only, each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from .elliott import SMALL, _correction, five_waves
from .swings import swings

WITHIN = 120                # sessions after the last turn a close past a line is still waited for
FINE = 0.04                 # the turns counted as waves of a fall; the lesson gives no size


def base_lost(closes: Sequence[float], q: Sequence[dict]) -> int | None:
    """The first close under the line through points 2 and 4 once the fifth wave's high is known, unless a close over that high comes first."""
    slope = (q[4]["price"] - q[2]["price"]) / (q[4]["at"] - q[2]["at"])
    for i in range(q[5]["known"], min(len(closes), q[5]["at"] + WITHIN + 1)):
        if closes[i] > q[5]["price"]:
            return None
        if closes[i] < q[4]["price"] + slope * (i - q[4]["at"]):
            return i
    return None


def correction_levels(closes: Sequence[float], q: Sequence[dict]) -> dict[str, int]:
    """q: start, high, A, B, C. The first closes over the middle and the upper line of the channel (along the high and B, through A) and over B, once C is
    known and while no close is under it."""
    _, high, a, b, c = q
    slope = (b["price"] - high["price"]) / (b["at"] - high["at"])
    upper = lambda i: b["price"] + slope * (i - b["at"])  # noqa: E731
    half, out = (upper(a["at"]) - a["price"]) / 2, {}
    for i in range(c["known"], min(len(closes), c["at"] + WITHIN + 1)):
        if closes[i] < c["price"] or len(out) == 3:
            break
        for name, level in (("middle", upper(i) - half), ("edge", upper(i)), ("b", b["price"])):
            if closes[i] > level:
                out.setdefault(name, i)
    return out


def _corrections(closes: Sequence[float]) -> list[tuple[str, dict[str, int]]]:
    pivots, out = swings(list(closes), SMALL)["pivots"], []
    for q in zip(pivots, pivots[1:], pivots[2:], pivots[3:], pivots[4:]):
        if q[0]["kind"] == "low" and (name := _correction(*(x["price"] for x in q))):
            out.append((name, correction_levels(closes, q)))
    return out


def _motive_falls(closes: Sequence[float], pivots: Sequence[dict]) -> list[int]:
    """The day the low of a fall is known that has 5, 9, 13… waves of FINE turns."""
    fine = [p["at"] for p in swings(list(closes), FINE)["pivots"]]
    return [z["known"] for a, z in zip(pivots, pivots[1:])
            if z["kind"] == "low" and (waves := 1 + sum(a["at"] < t < z["at"] for t in fine)) > 1 and waves % 4 == 1]


def final_moments(closes: Sequence[float], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """A plain flat has no channel (the lesson), so only its B is read."""
    levels = _corrections(closes)
    return {"ell_base_lost": sorted({i for q in five_waves(pivots) if (i := base_lost(closes, q)) is not None}),
            "ell_corr_mid": sorted({at["middle"] for name, at in levels if name != "ell_flat" and "middle" in at}),
            "ell_corr_b": sorted({at["b"] for _, at in levels if "b" in at}),
            "ell_fall_count": _motive_falls(closes, pivots)}
