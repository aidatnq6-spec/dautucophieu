"""VN-Index ở đáy 1 năm on Thống kê lịch sử (spec 2027-01-01-day-mot-nam-design.md): what VN-Index did after it first closed at the lowest of a year, beside
any day and beside days it was falling without such a low. An occasion is known on its own day: nothing later is read to name it. Describes, never recommends."""

from __future__ import annotations

from collections import deque
from datetime import date
from statistics import median

YEAR, APART = 250, 60           # sessions (owner, 01/01/2027)
AFTER = (20, 60, 120, 250)
USUAL_STEP, FALLING_STEP = 20, 5
FALLING = (-0.25, -0.12)        # under the year's highest close, and no year low
DEEPER = -0.10
RECENT = "2013-01-01"


def _r(v: float) -> float:
    return round(v, 4) + 0.0  # no minus nought


def _edges(level: list[float]) -> tuple[list[int], list[int]]:
    """For each session, where the lowest and the highest close of the YEAR sessions ending there stand; of equal ones, the newest."""
    out = []
    for better in (lambda a, b: a <= b, lambda a, b: a >= b):
        held, where = deque(), []
        for i, v in enumerate(level):
            while held and better(v, level[held[-1]]):
                held.pop()
            held.append(i)
            if held[0] <= i - YEAR:
                held.popleft()
            where.append(held[0])
        out.append(where)
    return out[0], out[1]


def year_low(index: list[tuple[date, float]]) -> dict | None:
    """index: (day, close) oldest first. None with no full year."""
    days, level = [d.isoformat() for d, _ in index], [float(v) for _, v in index]
    n = len(level)
    if n < YEAR:
        return None
    low_at, high_at = _edges(level)
    full = range(YEAR - 1, n)
    lows = [i for i in full if low_at[i] == i]
    marks = [i for k, i in enumerate(lows) if k == 0 or i - lows[k - 1] > APART]
    off = lambda i: level[i] / level[high_at[i]] - 1  # noqa: E731
    at_low = set(lows)
    groups = {"low": marks, "usual": list(range(YEAR - 1, n, USUAL_STEP)),
              "falling": [i for i in range(YEAR - 1, n, FALLING_STEP) if i not in at_low and FALLING[0] <= off(i) <= FALLING[1]]}

    def told(ix: list[int], span: int) -> dict:
        moves = [level[i + span] / level[i] - 1 for i in ix if i + span < n]
        return {"counted": len(moves), "up": sum(m > 0 for m in moves), "median": _r(median(moves)) if moves else None}

    rows = []
    for i in marks:
        ahead = level[i:i + YEAR + 1]
        k = min(range(len(ahead)), key=ahead.__getitem__)
        rows.append({"date": days[i], "close": level[i], "off_high": _r(off(i)), "further": _r(ahead[k] / level[i] - 1), "further_after": k, "finished": len(ahead) > YEAR,
                     **{f"after{s}": _r(level[i + s] / level[i] - 1) if i + s < n else None for s in (60, 250)}})
    past = [r for r in rows if r["finished"]]
    last, low = n - 1, low_at[n - 1]
    since = [i for i in marks if days[i] >= RECENT]
    return {"from": days[0], "date": days[last], "close": level[last], "low": {"date": days[low], "close": level[low]}, "above_low": _r(level[last] / level[low] - 1),
            "off_high": _r(off(last)), "open": days[marks[-1]] if marks and last - marks[-1] <= APART else None,
            "table": [{"sessions": s, **{g: told(ix, s) for g, ix in groups.items()}} for s in AFTER],
            "finished": len(past), "deeper": sum(r["further"] < DEEPER for r in past), "recent": told(since, 60), "rows": rows[::-1]}
