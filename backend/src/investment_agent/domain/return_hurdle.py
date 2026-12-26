"""Từng mã so với gửi tiết kiệm (spec 2026-12-26 WI buổi 3): what each ticker held now really made in its current holding period, dividends included, against
the same money put on the same days in a 12-month deposit, and against that rate plus the premium the owner asks for the risk. Today's deposit rate stands
for the whole period. Under a year, or bought before the ledger began, no verdict. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field

from .holding_periods import holding_periods
from .ledger import replay
from .models import ContractModel

YEAR = 365
VERDICTS = ("above", "between", "below")


class HurdleTerms(ContractModel):
    premium: Decimal | None = Field(default=None, ge=0, le=50, max_digits=4, decimal_places=2, allow_inf_nan=False)  # points a year over the deposit rate


def _s(v: Decimal) -> str:
    q = v.quantize(Decimal(1), ROUND_HALF_UP)
    return format(q, "f") if q else "0"


def _grown(flows: list[tuple[date, Decimal]], percent: Decimal, today: date) -> Decimal:
    """What the deposit would hold today: money put in (+) and taken back (−) growing at a yearly rate from its own day."""
    return sum((a * Decimal(repr((1 + float(percent) / 100) ** ((today - d).days / YEAR))) for d, a in flows), Decimal(0))


def _dividends(events: list, symbol: str, since: date) -> tuple[list[tuple[date, Decimal]], Decimal]:
    """Cash received from the ticker since the period began (dividends after tax, cash for odd shares), and what is declared but not paid yet."""
    owed, stock, got = {}, set(), []
    for e in events:
        if e.type == "cash_dividend_entitlement" and e.security_id == symbol and e.effective_at >= since:
            owed[e.action_id] = Decimal(e.expected_gross) - Decimal(e.expected_tax)
        elif e.type == "stock_dividend_entitlement" and e.security_id == symbol and e.effective_at >= since:
            stock.add(e.action_id)
        elif e.type == "cash_dividend_payment" and e.action_id in owed:
            owed.pop(e.action_id)
            got.append((e.effective_at, Decimal(e.received_net)))
        elif e.type == "stock_dividend_credit" and e.action_id in stock:
            got.append((e.effective_at, Decimal(e.cash_in_lieu)))
    return got, sum(owed.values(), Decimal(0))


def return_hurdle(events: list, *, values: dict[str, Decimal | None], rate: Decimal | None, premium: Decimal | None, today: date) -> dict:
    """values: market value of each ticker held now; rate: the 12-month deposit rate, percent a year."""
    events = sorted((e for e in events if e.effective_at <= today), key=lambda e: (e.effective_at, e.sequence, e.event_id))
    blocked = {h.security_id for h in replay(events).positions if h.blocked_by} if events else set()
    opened = {p.security_id: Decimal(p.total_cost) for e in events if e.type == "opening_balance" for p in e.positions}
    rows = []
    for p in holding_periods(events):
        if p["end"] is not None:
            continue
        symbol, since = p["symbol"], date.fromisoformat(p["start"])
        bought = [(date.fromisoformat(b["on"]), Decimal(b["outlay"])) for b in p["buys"]] + ([(since, opened[symbol])] if p["opening"] else [])
        put_in, value, days = sum((a for _, a in bought), Decimal(0)), values.get(symbol), (today - since).days
        row = {"symbol": symbol, "since": p["start"], "days": days, "put_in": _s(put_in), "gain": None, "ratio": None, "deposit": None, "needed": None, "over": None}
        if symbol in blocked or value is None:
            rows.append((None, {**row, "status": "blocked" if symbol in blocked else "no_price"}))
            continue
        cash, owed = _dividends(events, symbol, since)
        flows = bought + [(date.fromisoformat(s["on"]), -Decimal(s["proceeds"])) for s in p["sells"]] + [(d, -a) for d, a in cash]
        net = sum((a for _, a in flows), Decimal(0))
        have = value + owed
        gain = have - net
        row |= {"gain": _s(gain), "ratio": str((gain / put_in).quantize(Decimal("0.0001"), ROUND_HALF_UP)) if put_in > 0 else None}
        if rate is None:
            rows.append((None, {**row, "status": "no_rate"}))
            continue
        # to the đồng, as shown, so the verdict never contradicts the figures beside it
        whole = lambda v: v.quantize(Decimal(1), ROUND_HALF_UP)  # noqa: E731
        deposit = whole(_grown(flows, rate, today) - net)
        needed = whole(_grown(flows, rate + premium, today) - net) if premium is not None else None
        hurdle = deposit if needed is None else needed
        status = "opening" if p["opening"] else "early" if days < YEAR else "above" if whole(gain) >= hurdle else "between" if whole(gain) >= deposit else "below"
        over = whole(gain) - hurdle
        rows.append((over if status in VERDICTS else None, {**row, "deposit": _s(deposit), "needed": _s(needed) if needed is not None else None, "over": _s(over), "status": status}))
    rows.sort(key=lambda r: (r[0] is None, r[0] or 0, r[1]["symbol"]))
    out = [r for _, r in rows]
    return {"rows": out, "counts": {k: sum(r["status"] == k for r in out) for k in VERDICTS}}
