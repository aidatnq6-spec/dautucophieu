"""Sóng Elliott, Bài 13 (spec 2026-12-28-song-elliott-design.md): a fifth wave that stops short of the third, a first fall of five waves, which the lesson
takes for wave A alone, and two corrections in a row of one pattern, which it takes for the third wave of a third. Events only, each known on its day; they
are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from .elliott import SMALL, _correction, _starts, broken_rules
from .elliott_channels import FINE
from .swings import swings


def _cut_fifths(pivots: Sequence[dict]) -> list[int]:
    """The day the fifth high is known that is not over the third, in five waves from a new low that keep the three rules."""
    out = []
    for k in _starts(pivots):
        q = pivots[k:k + 6]
        p = [x["price"] for x in q]
        if len(q) == 6 and p[3] > p[1] and p[5] <= p[3] and not broken_rules(p):
            out.append(q[5]["known"])
    return out


def _first_fives(closes: Sequence[float], pivots: Sequence[dict]) -> list[int]:
    """The day the low is known of a fall in five waves of FINE turns that keeps the low its rise began at."""
    fine = [p["at"] for p in swings(list(closes), FINE)["pivots"]]
    return [low["known"] for a, high, low in zip(pivots, pivots[1:], pivots[2:])
            if low["kind"] == "low" and low["price"] > a["price"] and sum(high["at"] < t < low["at"] for t in fine) == 4]


def _pattern(p: Sequence[float]) -> str | None:
    """The kinds of a flat count as one."""
    name = _correction(*p)
    return name and ("zigzag" if name == "ell_zigzag" else "flat")


def _same_shapes(pivots: Sequence[dict]) -> list[int]:
    """The day the second correction is known: it follows the first as wave 4 does wave 2, after a rise from its low to a higher high."""
    out = []
    for k in range(len(pivots) - 8):
        q = pivots[k:k + 9]
        p = [x["price"] for x in q]
        if q[0]["kind"] == "low" and p[5] > p[1] and (first := _pattern(p[:5])) and first == _pattern(p[4:]):
            out.append(q[8]["known"])
    return out


def shape_moments(closes: Sequence[float], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """pivots: the turns of 10%, for the first fall; the other two read the smaller turns corrections are counted with."""
    small = swings(list(closes), SMALL)["pivots"]
    found = {"ell_cut5": _cut_fifths(small), "ell_first_five": _first_fives(closes, pivots), "ell_same_shape": _same_shapes(small)}
    return {k: sorted(set(v)) for k, v in found.items()}
