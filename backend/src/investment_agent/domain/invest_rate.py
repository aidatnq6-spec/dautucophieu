"""Gia tốc đầu tư (spec 2026-12-26, from the Wealth Intelligence lesson): the share of a year's income actually put into investing, which the
lesson asks to raise by at least one point a year. Both sides count the same closed months: those whose income is entered, from the month the
ledger began. A month left out is named, never filled in. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

TARGET = Decimal("0.01")
Q4 = Decimal("0.0001")


def _s(v: Decimal, q: Decimal = Decimal(1)) -> str:
    return format(v.quantize(q, ROUND_HALF_UP), "f")


def invest_rate(cashflow: dict, flows: list[tuple[date, Decimal]], *, first_month: str | None, today: date) -> dict:
    """cashflow: month → {income}; flows: dated money put in (+) or taken out (−); first_month: the ledger's first month."""
    if not cashflow:
        return {"years": [], "reason": "no_cashflow"}
    if first_month is None:
        return {"years": [], "reason": "no_ledger"}
    now = f"{today:%Y-%m}"
    counted = [m for m in sorted(cashflow) if first_month <= m < now]
    put: dict[str, Decimal] = {}
    for when, amount in flows:
        put[f"{when:%Y-%m}"] = put.get(f"{when:%Y-%m}", Decimal(0)) + amount
    years, rates = [], {}
    for year in sorted({int(m[:4]) for m in counted}):
        got = [m for m in counted if m.startswith(f"{year}-")]
        closed = [k for m in range(1, 13) if first_month <= (k := f"{year}-{m:02d}") < now]
        income = sum((Decimal(cashflow[m]["income"]) for m in got), Decimal(0))
        amount = sum((put.get(m, Decimal(0)) for m in got), Decimal(0))
        rate = amount / income if income > 0 else None
        before = rates.get(year - 1)
        change = rate - before if rate is not None and before is not None else None
        rates[year] = rate
        years.append({"year": year, "months": len(got), "missing": [m for m in closed if m not in cashflow], "income": _s(income), "put_in": _s(amount),
                      "rate": _s(rate, Q4) if rate is not None else None, "change": _s(change, Q4) if change is not None else None,
                      "met": change >= TARGET if change is not None else None, "running": year == today.year})
    return {"years": years, "reason": None if years else "no_months"}
