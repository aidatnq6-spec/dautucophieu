"""Đỉnh, đáy theo Dow (DHE Bài 02, spec 2026-12-27): the highs and lows of a close series and the trend they make.

A high is known only from the first close `turn` under it, a low from the first close `turn` above it; "known" is that session, so nothing
is read before it could be. The trend at a session: "up" when the last high and the last low are both above the ones before, "down" when
both are under, "mixed" otherwise. A close already past the last high or low counts at once: a rise ends with the close under the last low.
Describes; measured on VN100 and VN-Index it did not tell what comes next (rule_checks)."""

from __future__ import annotations

TURN = 0.10  # owner, 27/12/2026


def swings(closes: list[float], turn: float = TURN) -> dict:
    pivots: list[dict] = []
    state: list[str | None] = []
    highs: list[float] = []
    lows: list[float] = []
    if not closes:
        return {"state": [], "pivots": []}
    way, top, low = 0, 0, 0  # way: 1 rising from a known low, -1 falling from a known high, 0 no turn yet; top, low: running extremes
    for i, c in enumerate(closes):
        if way >= 0 and c > closes[top]:
            top = i
        if way <= 0 and c < closes[low]:
            low = i
        if way >= 0 and c <= closes[top] * (1 - turn):
            pivots.append({"kind": "high", "at": top, "price": closes[top], "known": i})
            highs.append(closes[top])
            way, low = -1, i
        elif way <= 0 and c >= closes[low] * (1 + turn):
            pivots.append({"kind": "low", "at": low, "price": closes[low], "known": i})
            lows.append(closes[low])
            way, top = 1, i
        state.append(_trend(highs, lows, c))
    return {"state": state, "pivots": pivots}


def _trend(highs: list[float], lows: list[float], close: float) -> str | None:
    if len(highs) < 2 or len(lows) < 2:
        return None
    h1, h2 = (highs[-1], close) if close > highs[-1] else (highs[-2], highs[-1])
    l1, l2 = (lows[-1], close) if close < lows[-1] else (lows[-2], lows[-1])
    return "up" if h2 > h1 and l2 > l1 else "down" if h2 < h1 and l2 < l1 else "mixed"
