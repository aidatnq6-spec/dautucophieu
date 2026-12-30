"""VN100 xếp lớp on Độ rộng thị trường (spec 2026-12-27-do-rong-thi-truong-design.md): the share of VN100's tickers whose EMA6, MA10 and MA30 stand in the
order of a fall, set among every session since 2016, and what VN-Index did 60 sessions after the share came to HIGH. Today's list, so past shares leave
out the tickers that were in it then. Pure, public closes only; describes, never recommends."""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence

from .market_breadth import AFTER, APART, SHOWN, _r, _summary
from .pullback import averages

SINCE = "2016-01-01"
HIGH = 0.75     # owner, 30/12/2026
LEAST = 40      # tickers a session needs


def order_share(index: Sequence[tuple[str, float]], closes: Mapping[str, Mapping[str, float]], *, least: int = LEAST) -> dict | None:
    """index: (ISO day, close) oldest first, ending on the session shown; closes: ticker -> {ISO day: adjusted close}. None when the newest session has
    under `least` tickers. higher: the share of sessions with a larger share than now; marks: the first session at HIGH or over in APART sessions."""
    down, up, counted = ({d: 0 for d, _ in index} for _ in range(3))
    for prices in closes.values():
        days = [d for d in sorted(prices) if d in counted]
        for d, f, m, b in zip(days, *averages([prices[d] for d in days])):
            if b is not None:
                counted[d] += 1
                down[d] += f < m < b
                up[d] += f > m > b
    if not index or counted[index[-1][0]] < max(1, least):
        return None
    level, last = [v for _, v in index], index[-1][0]
    told = [i for i, (d, _) in enumerate(index) if d >= SINCE and counted[d] >= max(1, least)]
    share = {i: down[index[i][0]] / counted[index[i][0]] for i in told}
    marks, seen = [], None
    for i in told:
        if share[i] >= HIGH:
            if seen is None or i - seen > APART:
                marks.append(i)
            seen = i

    def after(at: Sequence[int]) -> dict:
        ahead = [level[i:i + AFTER + 1] for i in at]
        return _summary([{"after": _r(a[-1] / a[0] - 1), "worst": _r(min(a) / a[0] - 1)} if len(a) > AFTER else {"after": None, "worst": None} for a in ahead])
    now = share[told[-1]]
    return {"down": down[last], "up": up[last], "counted": counted[last], "share": _r(now), "since": index[told[0]][0], "median": _r(statistics.median(share.values())),
            "higher": _r(sum(v > now for v in share.values()) / len(share)), "high": HIGH, "marks": [index[i][0] for i in marks], "past": after(marks), "usual": after(told[::APART]),
            "line": [{"date": index[i][0], "share": _r(share[i])} for i in told[-SHOWN:]]}
