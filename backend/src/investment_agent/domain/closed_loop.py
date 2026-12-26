"""Vòng lặp khép kín (spec 2026-12-26 WI buổi 3): the share of income the owner means to invest, month by month, and what each withdrawal from the
securities account was for. Money moved to another asset is still invested; money spent or used to pay a debt has left. A withdrawal without a
reason is named, never guessed. Same months as Gia tốc đầu tư. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field

from .models import ContractModel

REASONS = ("asset", "accumulation", "spend", "debt")
LEFT = ("spend", "debt")


class LoopTerms(ContractModel):
    share: Decimal | None = Field(default=None, gt=0, le=100, max_digits=5, decimal_places=2, allow_inf_nan=False)  # percent of income
    reasons: dict[str, Literal["asset", "accumulation", "spend", "debt"]] = Field(default_factory=dict, max_length=2000)  # withdrawal's event id -> what for


def _s(v: Decimal) -> str:
    q = v.quantize(Decimal(1), ROUND_HALF_UP)
    return format(q, "f") if q else "0"


def _month(row: dict, month: str, *, share: Decimal | None, put: Decimal, untagged: Decimal) -> dict:
    income = Decimal(row["income"])
    due = income * share / 100 if share is not None else None
    if due is None:
        status = None
    elif income <= 0:
        status = "no_income"
    elif put >= due:
        status = "met"
    else:  # an untagged withdrawal is taken off for now; if it only moved to another asset the month may be met after all
        status = "unknown" if put + untagged >= due else "short"
    return {"month": month, "income": _s(income), "due": _s(due) if due is not None else None, "put_in": _s(put), "gap": _s(put - due) if due is not None else None,
            "status": status, "untagged": _s(untagged)}


def closed_loop(terms: LoopTerms, *, cashflow: dict, deposits: list[tuple[date, Decimal]], withdrawals: list[dict], bought: list[tuple[date, Decimal]],
                first_month: str | None, today: date) -> dict:
    """cashflow: month → {income}; withdrawals: {id, on, amount}; bought: purchases of Kế hoạch tích sản; first_month: the ledger's first month."""
    why = lambda w: terms.reasons.get(w["id"])  # noqa: E731
    key, now = lambda d: f"{d:%Y-%m}", f"{today:%Y-%m}"  # noqa: E731
    put: dict[str, Decimal] = {}
    untagged: dict[str, Decimal] = {}
    for when, amount in [*deposits, *bought, *((w["on"], -w["amount"]) for w in withdrawals if why(w) != "asset")]:
        put[key(when)] = put.get(key(when), Decimal(0)) + amount
    for w in withdrawals:
        if why(w) is None:
            untagged[key(w["on"])] = untagged.get(key(w["on"]), Decimal(0)) + w["amount"]
    counted = [m for m in sorted(cashflow) if first_month is not None and first_month <= m < now]
    reason = "no_cashflow" if not cashflow else "no_ledger" if first_month is None else "no_months" if not counted else None
    months = [_month(cashflow[m], m, share=terms.share, put=put.get(m, Decimal(0)), untagged=untagged.get(m, Decimal(0))) for m in reversed(counted)]
    missing = []
    if counted:
        y, n = map(int, counted[0].split("-"))
        while (m := f"{y:04d}-{n:02d}") < now:
            if m not in cashflow:
                missing.append(m)
            y, n = (y + 1, 1) if n == 12 else (y, n + 1)
    years = []
    for year in sorted({w["on"].year for w in withdrawals}, reverse=True):
        rows = [w for w in withdrawals if w["on"].year == year]
        total = lambda kinds: sum((w["amount"] for w in rows if why(w) in kinds), Decimal(0))  # noqa: E731, B023
        years.append({"year": year, "taken": _s(sum((w["amount"] for w in rows), Decimal(0))), "left": _s(total(LEFT)), "untagged": _s(total((None,))),
                      "by": {k: _s(total((k,))) for k in REASONS}})
    return {"reason": reason, "months": months, "missing": missing, "years": years,
            "withdrawals": [{"id": w["id"], "on": w["on"].isoformat(), "amount": _s(w["amount"]), "reason": why(w)}
                            for w in sorted(withdrawals, key=lambda w: (w["on"], w["id"]), reverse=True)]}
