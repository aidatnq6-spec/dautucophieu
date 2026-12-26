"""Thử sức chịu đựng cả nhà (spec 2026-12-26, Wealth Intelligence buổi 2): one shock the owner types, on everything they own and owe at once —
net worth, the layers of Tháp tài sản, loan payments, and how long the money at hand covers a monthly shortfall. A blank is no change; what
the shock does not reach is named. Nothing is saved. A what-if, never a forecast. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field

from .asset_pyramid import asset_pyramid
from .models import ContractModel
from .property_book import _promo_months, loan_payment, payments_by_month

HORIZON, PEAK_MONTHS = 120, 12
_Q4 = Decimal("0.0001")


def _pct():
    return Field(default=None, ge=-100, le=1000, allow_inf_nan=False)


class Shock(ContractModel):
    """Percent changes; rate_add: points added to the loans' yearly rates. loans_apart: the spending figure is before the loans' payments."""
    market: Decimal | None = _pct()
    gold: Decimal | None = _pct()
    crypto: Decimal | None = _pct()
    property: Decimal | None = _pct()
    income: Decimal | None = _pct()
    rate_add: Decimal | None = Field(default=None, ge=0, le=30, allow_inf_nan=False)
    loans_apart: bool = False


def _s(v: Decimal) -> str:
    q = v.quantize(Decimal(1), ROUND_HALF_UP)
    return format(q, "f") if q else "0"


def stocks_change(rows: list[dict], market: Decimal | None) -> tuple[Decimal, list[dict]]:
    """(the holdings' change, those left as they are for want of a price or a beta). rows: symbol, value, beta."""
    if not market:
        return Decimal(0), []
    total, left = Decimal(0), []
    for r in rows:
        if r["value"] is None or r["beta"] is None:
            left.append({"symbol": r["symbol"], "reason": "no_price" if r["value"] is None else "no_beta"})
            continue
        total += r["value"] * max(Decimal(r["beta"]) * market / 100, Decimal(-1))
    return total, left


def shocked_loans(loans, add: Decimal | None, today: date) -> tuple:
    """A loan still in its promotion keeps that rate: the rise is on the one after it."""
    out = []
    for x in loans:
        if add and x.rate is not None and x.months_left is not None:
            if _promo_months(x, today):
                x = x.model_copy(update={"after_rate": (x.after_rate if x.after_rate is not None else x.rate) + add})
            else:
                x = x.model_copy(update={"rate": x.rate + add})
        out.append(x)
    return tuple(out)


def coverage(quick: Decimal, months: list[Decimal]) -> dict:
    """Whole months the money at hand pays each month's shortfall; a month with money left adds nothing back."""
    left = quick
    for i, net in enumerate(months):
        left += min(net, Decimal(0))
        if left < 0:
            return {"state": "runs_out", "months": i}
    return {"state": "lasts" if any(net < 0 for net in months) else "no_need", "months": None}


def _flow(income: Decimal, spending: Decimal, quick: Decimal | None, paid: list[Decimal], inside: list[Decimal]) -> dict:
    """paid: the loans' payments by month; inside: the part of them the spending figure already holds."""
    at = lambda rows, i: rows[i] if i < len(rows) else Decimal(0)  # noqa: E731
    net = [income - spending - at(paid, i) + at(inside, i) for i in range(HORIZON)]
    return {"income": _s(income), "payment": _s(at(paid, 0)), "peak": _s(max(paid[:PEAK_MONTHS], default=Decimal(0))), "left": _s(net[0]),
            "cover": coverage(quick, net) if quick is not None else None}


def household_stress(*, shock: Shock, today: date, amounts: dict[str, Decimal] | None, deductions: Decimal, stock_ratio: Decimal, stock_rows: list[dict],
                     net_worth: Decimal | None, property_total: Decimal, loans, quick: Decimal | None, income: Decimal | None, spending: Decimal | None) -> dict:
    """amounts: Tháp tài sản's layers; net_worth: None when the whole picture is not complete; quick: cash and what matures within three months;
    income, spending: đồng a month. A part whose figures are missing is None, and the others still show."""
    part = lambda pct, held: held * pct / 100 if pct else Decimal(0)  # noqa: E731
    moved, left_out = stocks_change(stock_rows, shock.market)
    held = amounts or {}
    change = {"stocks": moved, "gold": part(shock.gold, held.get("gold", Decimal(0))), "crypto": part(shock.crypto, held.get("crypto", Decimal(0)))}
    layers = None
    if amounts is not None:
        after = {k: v + change.get(k, Decimal(0)) for k, v in amounts.items()}
        was, now = (asset_pyramid(a, deductions=deductions, stock_ratio=stock_ratio)["layers"] for a in (amounts, after))
        layers = [{"id": a["id"], "before": _s(Decimal(a["amount"])), "after": _s(Decimal(b["amount"])), "share_before": a["share"], "share_after": b["share"],
                   "target_min": a["target_min"], "target_max": a["target_max"], "status_before": a["status"], "status_after": b["status"], "gap_after": b["gap"]}
                  for a, b in zip(was, now)]
    worth = None
    if net_worth is not None:
        delta = sum(change.values(), Decimal(0)) + part(shock.property, property_total)
        worth = {"before": _s(net_worth), "after": _s(net_worth + delta), "change": _s(delta),
                 "ratio": format((delta / net_worth).quantize(_Q4, ROUND_HALF_UP), "f") if net_worth > 0 else None}
    flow = None
    if income is not None and spending is not None:
        paid, raised = payments_by_month(loans, today), payments_by_month(shocked_loans(loans, shock.rate_add, today), today)
        inside = [] if shock.loans_apart else paid
        flow = {"before": _flow(income, spending, quick, paid, inside), "after": _flow(income + part(shock.income, income), spending, quick, raised, inside),
                "spending": _s(spending), "quick": _s(quick) if quick is not None else None}
    return {"net_worth": worth, "layers": layers, "flow": flow, "left_out": left_out, "untouched": ["deposit", "bond"],
            "loans_unread": [x.name for x in loans if loan_payment(x) is None]}
