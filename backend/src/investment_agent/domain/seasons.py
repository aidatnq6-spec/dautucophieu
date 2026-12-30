"""Mùa vụ của một mã (Elliott, Bài 21; spec 2026-12-28-song-elliott-design.md): how a ticker's price went in each calendar month, year by year, beside
VN-Index over the same days. For checking a claim such as "it rises every March"; measured on VN100, a ticker's past best months told next to nothing about
the later ones."""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median

SPAN = 3   # months of the longer window told beside each month


def _ends(closes: Sequence[tuple[str, float]], running: str) -> dict[int, tuple[str, float]]:
    """Month number (year x 12 + month - 1) -> its last session and close, without the running month."""
    out = {}
    for day, close in closes:
        if day[:7] < running:
            out[int(day[:4]) * 12 + int(day[5:7]) - 1] = (day, close)
    return out


def seasons(closes: Sequence[tuple[str, float]], index: dict[str, float], running: str) -> dict | None:
    """closes: adjusted, oldest first; index: VN-Index by day; running: the month not over yet, YYYY-MM. For each month 1 to 12: years counted, how many
    rose, the middle change, how many beat VN-Index of those with both index closes, and years and rises of the three months from it. A month without a
    close in the one before is not counted. None without a single month."""
    ends = _ends(closes, running)

    def change(first: int, last: int) -> tuple[int, float, float | None] | None:
        if any(k not in ends for k in range(first - 1, last + 1)):
            return None
        (d0, c0), (d1, c1) = ends[first - 1], ends[last]
        beat = c1 / c0 - index[d1] / index[d0] if d0 in index and d1 in index else None
        return first // 12, c1 / c0 - 1, beat
    rows = []
    for month in range(12):
        starts = [k for k in sorted(ends) if k % 12 == month]
        one, three = [c for k in starts if (c := change(k, k))], [c for k in starts if (c := change(k, k + SPAN - 1))]
        beats = [b for _, _, b in one if b is not None]
        rows.append({"month": month + 1, "years": len(one), "up": sum(c > 0 for _, c, _ in one), "middle": median(c for _, c, _ in one) if one else None,
                     "compared": len(beats), "beat": sum(b > 0 for b in beats), "span_years": len(three), "span_up": sum(c > 0 for _, c, _ in three)})
    counted = [ends[k][0][:7] for k in sorted(ends) if k - 1 in ends]
    return {"since": counted[0], "to": counted[-1], "months": rows} if counted else None
