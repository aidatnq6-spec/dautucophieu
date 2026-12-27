"""The moments DHE Bài 06 speaks of, for Kiểm chứng quy tắc kỹ thuật (spec 2026-12-27-kiem-chung-quy-tac-design.md): the first bounce of a
correction, the two breakout entries, the Kiếm Thrust, and the steepest and flattest tickers in place of the lesson's 45° (an angle on a chart
depends on how the chart is stretched). Every moment uses only what was known on that session."""

from __future__ import annotations

from collections import defaultdict

RISE = 0.20      # the rise before the correction
WAIT = 120       # sessions a breakout is waited for
PACE, FEW = 60, 30  # sessions the pace is measured over; tickers a day needs before a third is named


def breakout_moments(c: list[float], pivots: list[dict], cases: list[str | None], week_cases: list[str | None]) -> dict[str, list[int]]:
    """cases, week_cases: rule_checks.macd_case of each session, and of the last finished week at each session."""
    out = defaultdict(set)
    for k in range(2, len(pivots)):
        start, top, low = pivots[k - 2:k + 1]
        if low["kind"] != "low" or top["price"] / start["price"] - 1 < RISE or low["price"] <= start["price"]:
            continue
        out["first_fall"].add(low["known"])
        if k + 1 == len(pivots) or pivots[k + 1]["price"] >= top["price"]:
            continue
        inner = pivots[k + 1]  # the lower high inside the correction: the line through both highs is the channel's upper side
        slope = (inner["price"] - top["price"]) / (inner["at"] - top["at"])
        broke_line = broke_high = False
        for i in range(inner["known"], min(len(c), inner["known"] + WAIT)):
            if c[i] < start["price"]:
                break
            if not broke_line and c[i] > top["price"] + slope * (i - top["at"]):
                broke_line = True
                out["break_line"].add(i)
                if (cases[i] or "").endswith("up") and (week_cases[i] or "").startswith("pos"):
                    out["thrust"].add(i)
            if not broke_high and c[i] > inner["price"]:
                broke_high = True
                out["break_high"].add(i)
            if broke_line and broke_high:
                break
    return {rule: sorted(v) for rule, v in out.items()}


def pace_moments(stocks: dict[str, dict], number: dict[str, int], *, warm: int, grid: int) -> dict[str, dict[str, list[int]]]:
    """Ticker -> rule -> sessions: on every grid-th session of VN-Index, the third of the tickers that rose fastest and slowest over PACE."""
    days: dict[str, list[tuple[float, str, int]]] = defaultdict(list)
    for s, b in stocks.items():
        for i in range(max(warm, PACE), len(b["close"])):
            if number[b["days"][i]] % grid == 0:
                days[b["days"][i]].append((b["close"][i] / b["close"][i - PACE], s, i))
    out: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for rows in days.values():
        if len(rows) < FEW:
            continue
        rows.sort()
        third = len(rows) // 3
        for rule, part in (("pace_slow", rows[:third]), ("pace_fast", rows[-third:])):
            for _, s, i in part:
                out[s][rule].append(i)
    return out
