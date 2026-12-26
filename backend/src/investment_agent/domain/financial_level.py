"""Cấp độ tài chính 1–8 (spec 2026-12-26, from the Wealth Intelligence lesson): the highest level whose conditions, and those of every level
from 2 below it, are met. Debt with assets above it does not hold levels 5 and up back (owner, 26/12/2026): it is said beside the level. A
figure the app does not have leaves its condition unknown and stops the climb; nothing is guessed. A comparison, never advice."""

from decimal import ROUND_HALF_UP, Decimal

RESERVE_MONTHS, SAFE_MONTHS = 6, 12
MILESTONES = (10, 5, 1)  # years of spending the lesson names for level 5


def _vnd(v: Decimal | None) -> str | None:
    return format(v.quantize(Decimal(1), ROUND_HALF_UP), "f") if v is not None else None


def _at_least(level: int, value: Decimal | None, need: Decimal | None, *, value_reason: str | None, need_reason: str | None = None) -> dict:
    if value is None or need is None:
        return {"level": level, "state": "unknown", "value": _vnd(value), "need": _vnd(need), "gap": None, "reason": value_reason if value is None else need_reason}
    met = value >= need
    return {"level": level, "state": "met" if met else "short", "value": _vnd(value), "need": _vnd(need), "gap": None if met else _vnd(need - value), "reason": None}


def _flow(income: Decimal | None, spending: Decimal | None, reason: str | None) -> dict:
    if income is None or spending is None:
        return {"level": 2, "state": "unknown", "value": None, "need": None, "gap": None, "reason": reason}
    left = income - spending
    return {"level": 2, "state": "met" if left > 0 else "short", "value": _vnd(left), "need": None, "gap": None if left > 0 else _vnd(-left), "reason": None}


def _no_debt(net_worth: Decimal | None, debt: Decimal | None, reason: str | None) -> dict:
    row = {"level": 4, "value": _vnd(net_worth), "need": None, "gap": None, "reason": None}
    if net_worth is None or debt is None:
        return {**row, "state": "unknown", "reason": reason}
    if net_worth <= 0:
        return {**row, "state": "short", "gap": _vnd(-net_worth), "reason": "net_worth"}
    return {**row, "state": "met"} if debt == 0 else {**row, "state": "debt", "gap": _vnd(debt)}


def financial_level(*, income: Decimal | None, spending: Decimal | None, quick: Decimal | None, net_worth: Decimal | None, debt: Decimal | None,
                    financial: Decimal | None, passive: Decimal | None, independent: Decimal | None, freedom: Decimal | None, gives: bool,
                    reasons: dict[str, str]) -> dict:
    """income, spending, passive, independent, freedom: đồng a month; quick: cash and what matures within three months; reasons: why a figure
    is None, by "cashflow", "quick", "property" (net worth, debt, financial assets) and "passive"."""
    why = reasons.get
    months = lambda n: spending * n if spending is not None else None  # noqa: E731
    rows = [_flow(income, spending, why("cashflow")),
            _at_least(3, quick, months(RESERVE_MONTHS), value_reason=why("quick"), need_reason=why("cashflow")),
            _no_debt(net_worth, debt, why("property")),
            _at_least(5, financial, months(SAFE_MONTHS), value_reason=why("property"), need_reason=why("cashflow")),
            _at_least(6, passive, independent if independent is not None else spending, value_reason=why("passive"), need_reason=why("cashflow")),
            _at_least(7, passive, freedom, value_reason=why("passive"), need_reason="freedom_not_set"),
            {"level": 8, "state": "met" if gives else "short", "value": None, "need": None, "gap": None, "reason": None if gives else "not_ticked"}]
    level, following, status = None, None, "ok"
    if rows[0]["state"] == "met":
        for row in rows:
            if row["state"] == "met":
                level = row["level"]
            elif row["state"] != "debt":
                following = row["level"]
                break
    else:
        following = 2
        if rows[0]["state"] == "unknown" or net_worth is None:
            status = "unknown"
        elif net_worth <= 0:
            level = 1
        else:
            status = "outside"  # spending more than comes in while owning more than is owed: the lesson does not place it
    years = financial / (spending * 12) if financial is not None and spending else None
    return {"level": level, "status": status, "next": following, "in_debt": bool(debt) if debt is not None else None, "conditions": rows,
            "years_covered": format(years.quantize(Decimal("0.1"), ROUND_HALF_UP), "f") if years is not None else None,
            "milestone": next((m for m in MILESTONES if years >= m), None) if years is not None else None,
            "independent_from": "own" if independent is not None else "spending"}


def level_change(months: dict, *, level: int | None, month: str) -> dict | None:
    """Against the last month stored before this one; None when either has no level."""
    before = max((k for k in months if k < month), default=None)
    if before is None or level is None or months[before].get("level") is None:
        return None
    was = months[before]["level"]
    return {"month": before, "level": was, "change": "same" if was == level else "up" if level > was else "down"}
