"""Kế hoạch và thực tế (spec 2026-12-26, Wealth Intelligence buổi 2): the growth the owner fixed as their plan, against Tháp tài sản's monthly
snapshots less the reserve. The same sums as Đường tăng trưởng tài sản (growth-path.tsx). A month without a snapshot stays blank. The gap holds
money put in and taken out, so it is not a return. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field, field_validator

from .deposit_book import _whole
from .models import ContractModel, UnsignedAmount

KEPT = 10
AHEAD = 12
_Q4 = Decimal("0.0001")


def _percent():
    return Field(ge=0, le=100, allow_inf_nan=False)


class PlanTerms(ContractModel):
    monthly: UnsignedAmount  # put in at each month's end, đồng
    raise_yearly: Decimal = _percent()  # percent the contribution steps up by each year, from the second
    rate: Decimal = _percent()  # percent a year

    _whole_amount = field_validator("monthly")(_whole)


def _s(v: Decimal) -> str:
    return format(v.quantize(Decimal(1), ROUND_HALF_UP), "f")


def _index(month: str) -> int:
    return int(month[:4]) * 12 + int(month[5:7]) - 1


def _key(index: int) -> str:
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def planned_value(plan: dict, months: int) -> Decimal:
    value, growth, step = Decimal(plan["capital"]), 1 + Decimal(plan["rate"]) / 1200, 1 + Decimal(plan["raise_yearly"]) / 100
    for m in range(months):
        value = value * growth + Decimal(plan["monthly"]) * step ** (m // 12)
    return value


def actual_value(snapshot: dict) -> Decimal:
    return max(Decimal(snapshot["total"]) - Decimal(snapshot["layers"].get("reserve", "0")), Decimal(0))


def plan_against_actual(plan: dict | None, snapshots: dict, *, today: date) -> list[dict]:
    """A row for each month from the first snapshot (or the plan's) to this one. state: before the plan, its start, closed (compared), running
    (this month: the plan's figure is for its end), missing (no snapshot)."""
    start = _index(plan["saved_on"][:7]) if plan else None
    months = [_index(m) for m in snapshots] + ([start] if plan else [])
    if not months:
        return []
    now = today.year * 12 + today.month - 1
    out = []
    for i in range(min(months), (now if plan else max(months)) + 1):
        snapshot = snapshots.get(_key(i))
        actual = actual_value(snapshot) if snapshot else None
        plans = planned_value(plan, i - start) if plan and i >= start else None
        state = "before" if plans is None else "start" if i == start else "missing" if actual is None else "running" if i == now else "closed"
        gap = actual - plans if state == "closed" else None
        out.append({"month": _key(i), "plan": _s(plans) if plans is not None else None, "actual": _s(actual) if actual is not None else None,
                    "taken_on": snapshot["taken_on"] if snapshot else None, "gap": _s(gap) if gap is not None else None,
                    "ratio": format((gap / plans).quantize(_Q4, ROUND_HALF_UP), "f") if gap is not None and plans > 0 else None, "state": state})
    return out


def plan_ahead(plan: dict | None, *, today: date) -> list[dict]:
    """The plan's figure at the end of each of the next months."""
    if plan is None:
        return []
    start, now = _index(plan["saved_on"][:7]), today.year * 12 + today.month - 1
    return [{"month": _key(now + k), "plan": _s(planned_value(plan, now + k - start))} for k in range(1, AHEAD + 1)]
