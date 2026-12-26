"""Rà soát 6 tháng (spec 2026-12-26, from the Wealth Intelligence lesson): the securities account at the end of the last six closed months
against the plan (the rate assumed, the monthly contribution), the gap split into three parts that add up to it:

- market: what the same money would have gained in VN-Index, less what the plan expected (nobody's doing: look at the goal);
- own: what it really gained, less what VN-Index would have (what was picked and how it was managed);
- contribution: money really put in, less the plan's.

A comparison of what happened, never a forecast. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

MONTHS = 6


def _s(v: Decimal) -> str:
    q = v.quantize(Decimal(1), ROUND_HALF_UP)
    return format(q, "f") if q else "0"


def _back(month: str, n: int) -> str:
    k = int(month[:4]) * 12 + int(month[5:7]) - 1 - n
    return f"{k // 12:04d}-{k % 12 + 1:02d}"


def review_window(sessions: list[date], *, first_event: date, today: date) -> dict | None:
    """The last session of the month before the period and of its last month; a ledger younger than that starts at the first month end it
    was there for. None without one whole month, or when a month end has no session stored."""
    lasts: dict[str, date] = {}
    for day in sorted(sessions):
        lasts[f"{day:%Y-%m}"] = day
    end = _back(f"{today:%Y-%m}", 1)
    if end not in lasts:
        return None
    for n in range(MONTHS, 0, -1):
        start = _back(end, n)
        if start in lasts and lasts[start] >= first_event:
            return {"start": lasts[start], "end": lasts[end], "months": [_back(end, k) for k in range(n - 1, -1, -1)]}
    return None


def half_review(*, start: Decimal, end: Decimal, flows: list[tuple[date, Decimal]], index: dict[date, float], start_day: date, end_day: date, rate: Decimal,
                planned: list[Decimal] | None, months: list[str] | None = None) -> dict:
    """flows: money in (+) and out (−) after start_day; rate: percent a year the plan assumes; planned: each month's contribution, None
    without a plan (the money really put in stands for it, and that part is left out). months: the period's, needed only then."""
    days = sorted(index)
    at = lambda day: Decimal(str(index[max(d for d in days if d <= day)]))  # noqa: E731 - a day without a session: the last close before it
    put = sum((v for _, v in flows), Decimal(0))
    in_index = start * at(end_day) / at(start_day) + sum((v * at(end_day) / at(day) for day, v in flows), Decimal(0))
    if planned is None:
        keys = months or sorted({f"{d:%Y-%m}" for d, _ in flows})
        schedule = [sum((v for d, v in flows if f"{d:%Y-%m}" == k), Decimal(0)) for k in keys]
    else:
        schedule = planned
    growth = Decimal(str((1 + float(rate) / 100) ** (1 / 12)))
    target = start
    for amount in schedule:
        target = target * growth + amount
    plan_put = sum(schedule, Decimal(0))
    market = (in_index - start - put) - (target - start - plan_put)
    own = end - in_index
    contribution = put - plan_put
    gap = end - target
    objective, subjective = min(market, Decimal(0)), min(own, Decimal(0)) + min(contribution, Decimal(0))
    verdict = "on_track" if gap.quantize(Decimal(1), ROUND_HALF_UP) >= 0 else "goal" if objective < subjective else "habits"
    return {"start": _s(start), "end": _s(end), "planned_end": _s(target), "gap": _s(gap), "put_in": _s(put), "planned_put_in": _s(plan_put) if planned is not None else None,
            "parts": {"market": _s(market), "own": _s(own), "contribution": _s(contribution) if planned is not None else None}, "verdict": verdict}
