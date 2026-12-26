"""Lợi nhuận của bạn đến từ đâu (spec 2026-12-26 quy trình danh mục): one year's return split as the lesson splits it, gain on what was traded × turnover ×
leverage. The gain and the portfolio's value are Hiệu suất's; borrowing is only what the owner declares, and an undeclared year is never read as no borrowing."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field

from .models import ContractModel, UnsignedAmount

FAST = Decimal(2)  # the lesson's own mark: an active portfolio turns over 200% to 400% a year
_Q1, _Q4 = Decimal(1), Decimal("0.0001")


class MarginDebt(ContractModel):
    """One year's margin debt as declared, in đồng: the average owed and the interest paid. 0 and 0: did not borrow."""
    average: UnsignedAmount
    interest: UnsignedAmount


class MarginDebts(ContractModel):
    years: dict[int, MarginDebt] = Field(default_factory=dict, max_length=60)


def _s(v: Decimal, q: Decimal = _Q1) -> str:
    v = v.quantize(q, ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def ledger_years(events: list, *, today: date) -> list[int]:
    return list(range(today.year, min(e.effective_at for e in events).year - 1, -1)) if events else []


def year_sources(events: list, series: list[dict], *, year: int, today: date, debt: MarginDebt | None) -> dict:
    """series: performance()["series"]. The year runs from the last priced session before it; in the ledger's first year from its first event, or from the first
    priced session when the ledger opens with shares already held. Orders and flows are those of the same span."""
    before = [p for p in series if p["date"] < f"{year}-01-01"]
    within = [p for p in series if p["date"][:4] == str(year)]
    if not within:
        return {"year": year, "reason": "no_sessions"}
    if before:
        since, start = date.fromisoformat(before[-1]["date"]), Decimal(before[-1]["value"])
    elif any(e.type == "opening_balance" for e in events):
        since, start = date.fromisoformat(within[0]["date"]), Decimal(within[0]["value"])
    else:
        since, start = None, Decimal(0)
    end = date.fromisoformat(within[-1]["date"])
    inside = [e for e in events if (since is None or e.effective_at > since) and e.effective_at <= end]
    amount = lambda kind: sum((Decimal(e.amount) for e in inside if e.type == kind), Decimal(0))  # noqa: E731
    value = lambda kind: sum((e.quantity * Decimal(e.price) for e in inside if e.type == kind), Decimal(0))  # noqa: E731
    first = since or min(e.effective_at for e in events)
    gain = Decimal(within[-1]["value"]) - start - amount("deposit") + amount("withdrawal")
    bought, sold = value("buy"), value("sell")
    traded, average = (bought + sold) / 2, sum(Decimal(p["value"]) for p in within) / len(within)
    if average <= 0:
        return {"year": year, "reason": "no_value"}
    net = gain - (debt.interest if debt else 0)
    turnover, own = traded / average, average - debt.average if debt else None
    problem = "too_large" if own is not None and own <= 0 else None
    if problem:
        own = None
    fast = turnover >= FAST
    partial = not before or year >= today.year
    return {"year": year, "reason": None, "from": first.isoformat(), "to": end.isoformat(), "partial": partial, "gain": _s(gain), "net": _s(net),
            "bought": _s(bought), "sold": _s(sold), "traded": _s(traded), "average": _s(average), "own": _s(own) if own is not None else None,
            "margin": _s(net / traded, _Q4) if traded else None, "turnover": _s(turnover, _Q4), "leverage": _s(average / own, _Q4) if own else None,
            "portfolio_return": _s(net / average, _Q4), "own_return": _s(net / own, _Q4) if own else None, "fast": fast,
            "strategy": None if own is None else ("both" if fast else "leverage") if debt.average else ("turnover" if fast else "margin"),
            "debt": debt.model_dump(mode="json") if debt else None, "debt_problem": problem,
            "trade_days": len({e.effective_at for e in inside if e.type in ("buy", "sell")}),
            "weeks": (end - first).days // 7 + 1, "months": (end.year - first.year) * 12 + end.month - first.month + 1}


def fall(series: list[dict]) -> dict | None:
    """The portfolio's deepest fall from a peak and its fall now, on the level that leaves deposits and withdrawals out."""
    if not series:
        return None
    peak, worst = series[0], (Decimal(0), series[0], series[0])
    for p in series:
        if Decimal(p["portfolio"]) > Decimal(peak["portfolio"]):
            peak = p
        depth = 1 - Decimal(p["portfolio"]) / Decimal(peak["portfolio"])
        if depth > worst[0]:
            worst = (depth, peak, p)
    return {"deepest": _s(worst[0], _Q4), "peak": worst[1]["date"], "trough": worst[2]["date"],
            "now": _s(1 - Decimal(series[-1]["portfolio"]) / Decimal(peak["portfolio"]), _Q4)}
