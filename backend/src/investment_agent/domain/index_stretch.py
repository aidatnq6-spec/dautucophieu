"""Stochastic tháng của VN-Index (DHE cao cấp, Bài 03, spec 2026-12-28-nhip-chinh-design.md): every spell of months with a Stochastic of 85 or more,
which the lesson calls out of room, and what VN-Index did in it and after it began. Closes only: the store has no highs and lows before 2016."""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from datetime import date

from .lesson_intensity import HOT, SMOOTH, SPAN, stochastic

NEAR, YEAR = 3, 12   # months ahead


def index_stretch(closes: Sequence[tuple[date, float]]) -> dict | None:
    """closes: (day, close), oldest first. The newest month is left out until another has begun. hot, usual: the NEAR months after a hot month and
    after any month with a Stochastic."""
    level = [float(v) for _, v in closes]
    ends = [i for i in range(len(closes) - 1) if closes[i][0].month != closes[i + 1][0].month]
    if len(ends) < SPAN + SMOOTH - 1:
        return None
    starts = [0, *(i + 1 for i in ends[:-1])]
    month = [level[i] for i in ends]
    place = stochastic([max(level[a:z + 1]) for a, z in zip(starts, ends)], [min(level[a:z + 1]) for a, z in zip(starts, ends)], month)
    name = lambda k: closes[ends[k]][0].strftime("%Y-%m")  # noqa: E731
    ahead = lambda k, m: round(month[k + m] / month[k] - 1, 4) if k + m < len(month) else None  # noqa: E731
    runs: list[list[int]] = []
    for k, v in enumerate(place):
        if v is not None and v >= HOT:
            if runs and runs[-1][1] == k - 1:
                runs[-1][1] = k
            else:
                runs.append([k, k])
    spells = [{"from": name(a), "to": name(z), "open": z == len(month) - 1, "months": z - a + 1, "change": round(month[z] / month[a] - 1, 4), "after3": ahead(a, NEAR), "after12": ahead(a, YEAR)} for a, z in runs]

    def side(keep) -> dict:
        got = [x for k, v in enumerate(place) if v is not None and keep(v) and (x := ahead(k, NEAR)) is not None]
        return {"n": len(got), "median": round(statistics.median(got), 4) if got else None, "rose": round(sum(x > 0 for x in got) / len(got), 4) if got else None}
    return {"since": name(next(k for k, v in enumerate(place) if v is not None)), "month": name(len(month) - 1), "now": round(place[-1], 1), "line": HOT, "spells": spells, "count": len(spells),
            "longest": max((s["months"] for s in spells), default=None), "hot": side(lambda v: v >= HOT), "usual": side(lambda v: True)}
