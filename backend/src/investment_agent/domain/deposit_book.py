"""Sổ tài sản: the owner's term deposits, cash accounts outside the securities account, bonds and funds, gold and crypto, row by row; the months their money comes back, and how much
can be withdrawn now against the protected reserve. A deposit not yet due, locked or not, is never cash now; one past its date is overdue
(rolled over or closed is unknown, so it is not guessed). Blank fields stay unknown, never 0. Personal data; never sent to a model."""

import calendar
from collections import Counter
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, ROUND_UP, Decimal
from typing import Literal

from pydantic import Field, field_validator, model_validator

from .models import ContractModel, UnsignedAmount

DUE_SOON_DAYS, MATURING_DAYS = 30, 90
NAV_STALE_DAYS, GOLD_STALE_DAYS = 14, 3
MAX_HOLDING_ROWS = 30


def _whole(value: Decimal | None) -> Decimal | None:
    if value is not None and value != value.to_integral_value():
        raise ValueError("amount must be whole đồng")
    return value


class CashAccount(ContractModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    name: str = Field(min_length=1, max_length=60, pattern=r"\S")
    amount: UnsignedAmount
    liquid: bool

    _amount_whole = field_validator("amount")(_whole)


class Deposit(ContractModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    bank: str = Field(min_length=1, max_length=40, pattern=r"\S")
    matures: date
    principal: UnsignedAmount
    rate: Decimal | None = Field(default=None, ge=0, le=30, allow_inf_nan=False)  # percent per year as written on the sổ
    interest: UnsignedAmount | None = None  # expected at maturity as written on the sổ
    payout: Literal["end", "upfront"]  # upfront: already received when the sổ was opened
    locked: bool  # phong tỏa đến hạn: cannot be withdrawn early

    _amounts_whole = field_validator("principal", "interest")(_whole)

    @field_validator("principal")
    @classmethod
    def _positive(cls, value: Decimal) -> Decimal:
        if value <= 0:
            raise ValueError("principal must be positive")
        return value


class Holding(ContractModel):
    """A line of gold or crypto: what the owner holds, at the value they enter."""
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    name: str = Field(min_length=1, max_length=80, pattern=r"\S")
    amount: UnsignedAmount

    _amount_whole = field_validator("amount")(_whole)


class Bond(Holding):
    """A bond or fund certificate; amount: what it cost (vốn đã mua); rate: the yearly yield the owner expects, for Dòng tiền thụ động
    (blank = their bond rate). fund and units, both or neither: a fund certificate valued at units × the latest public NAV."""
    rate: Decimal | None = Field(default=None, ge=0, le=30, allow_inf_nan=False)
    fund: str | None = Field(default=None, pattern=r"^[A-Z0-9][A-Z0-9-]{1,15}$")  # as Fmarket lists it, e.g. VFF, VCBF-FIF
    units: Decimal | None = Field(default=None, gt=0, max_digits=16, decimal_places=2, allow_inf_nan=False)

    @model_validator(mode="after")
    def _fund_with_units(self):
        if (self.fund is None) != (self.units is None):
            raise ValueError("a fund code needs its units, and units need a fund code")
        return self


class GoldRow(Holding):
    """A line of gold; amount: what it cost (vốn đã mua). kind and chi, both or neither: valued at chi × the public buying price per
    chỉ for that kind (market.gold_price)."""
    kind: str | None = Field(default=None, min_length=1, max_length=80)
    chi: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)

    @model_validator(mode="after")
    def _kind_with_chi(self):
        if (self.kind is None) != (self.chi is None):
            raise ValueError("a gold kind needs its chi, and chi need a kind")
        return self


class DepositBook(ContractModel):
    accounts: tuple[CashAccount, ...] = Field(default=(), max_length=30)
    deposits: tuple[Deposit, ...] = Field(default=(), max_length=100)
    bonds: tuple[Bond, ...] = Field(default=(), max_length=30)
    gold: tuple[GoldRow, ...] = Field(default=(), max_length=30)
    crypto: tuple[Holding, ...] = Field(default=(), max_length=30)
    count_ledger_cash: bool = True  # False: the owner's cash is the accounts here only; the ledger's cash is shown, not counted
    reserve: UnsignedAmount | None = None  # quỹ dự phòng và khoản chi 12 tháng for Tháp tài sản; None = the confirmed profile's figure

    _reserve_whole = field_validator("reserve")(_whole)

    @model_validator(mode="after")
    def _unique_ids(self):
        rows = (*self.accounts, *self.deposits, *self.bonds, *self.gold, *self.crypto)
        if any(n > 1 for n in Counter(x.id for x in rows).values()):
            raise ValueError("row ids must be unique")
        return self


def _s(value: Decimal) -> str:
    return format(value, "f")


def maturity_calendar(book: DepositBook, *, today: date) -> dict:
    """Months from today with the count, principal and the interest that arrives at maturity (end payout with interest entered; upfront
    interest was already received). Ids due within 30 days and ids past maturity, both soonest first."""
    months: dict[str, dict] = {}
    ahead = sorted((d for d in book.deposits if d.matures >= today), key=lambda d: d.matures)
    for d in ahead:
        m = months.setdefault(d.matures.strftime("%Y-%m"), {"count": 0, "principal": Decimal(0), "interest": Decimal(0), "missing_interest": 0})
        m["count"] += 1
        m["principal"] += d.principal
        if d.payout == "end":
            if d.interest is None:
                m["missing_interest"] += 1
            else:
                m["interest"] += d.interest
    return {"months": [{"month": k, "count": v["count"], "principal": _s(v["principal"]), "interest": _s(v["interest"]),
                        "missing_interest": v["missing_interest"]} for k, v in months.items()],
            "due_soon": [d.id for d in ahead if d.matures <= today + timedelta(days=DUE_SOON_DAYS)],
            "overdue": [d.id for d in sorted(book.deposits, key=lambda d: d.matures) if d.matures < today]}


def liquidity(book: DepositBook, *, ledger_cash: Decimal, reserve: Decimal, today: date) -> dict:
    """Cash now (ledger cash unless the owner keeps cash to the book, + accounts marked liquid) against the reserve; everything else
    is named apart, and not counted."""
    def total(rows) -> Decimal:
        return sum(rows, Decimal(0))
    liquid = total(a.amount for a in book.accounts if a.liquid)
    now = (ledger_cash if book.count_ledger_cash else Decimal(0)) + liquid
    ahead = [d for d in book.deposits if d.matures >= today]
    short = reserve - now
    return {"now": _s(now), "ledger_cash": _s(ledger_cash), "ledger_cash_counted": book.count_ledger_cash, "accounts_liquid": _s(liquid),
            "not_now": {"accounts": _s(total(a.amount for a in book.accounts if not a.liquid)),
                        "locked": _s(total(d.principal for d in ahead if d.locked)),
                        "unlocked": _s(total(d.principal for d in ahead if not d.locked)),
                        "overdue": _s(total(d.principal for d in book.deposits if d.matures < today))},
            "reserve": _s(reserve), "status": "short" if short > 0 else "enough", "short": _s(short) if short > 0 else None,
            "maturing_90d": _s(total(d.principal for d in ahead if d.matures <= today + timedelta(days=MATURING_DAYS)))}


def _months_on(day: date, months: int) -> date:
    k = day.year * 12 + day.month - 1 + months
    y, m = divmod(k, 12)
    return date(y, m + 1, min(day.day, calendar.monthrange(y, m + 1)[1]))


LADDER = ("now", "within_3m", "3_12m", "over_12m", "overdue", "not_liquid")


def maturity_ladder(book: DepositBook, *, ledger_cash: Decimal, today: date) -> dict:
    """Tiền theo kỳ hạn còn lại: cash now (as in liquidity), deposits by the time left to maturity — within three months (to the same
    day three months on), three to twelve months, over twelve — deposits past their date, and accounts that cannot be withdrawn; with
    each one's share, count and locked principal. The book keeps no opening date, so this is time left, not the original term.
    cash_equivalent: cash now and deposits within three months, as a company's statements count tiền và tương đương tiền."""
    three, twelve = _months_on(today, 3), _months_on(today, 12)
    rows = {k: {"amount": Decimal(0), "count": 0, "locked": Decimal(0)} for k in LADDER}
    rows["now"]["amount"] = (ledger_cash if book.count_ledger_cash else Decimal(0)) + sum((a.amount for a in book.accounts if a.liquid), Decimal(0))
    rows["not_liquid"]["amount"] = sum((a.amount for a in book.accounts if not a.liquid), Decimal(0))
    for d in book.deposits:
        key = "overdue" if d.matures < today else "within_3m" if d.matures <= three else "3_12m" if d.matures <= twelve else "over_12m"
        rows[key]["amount"] += d.principal
        rows[key]["count"] += 1
        rows[key]["locked"] += d.principal if d.locked else Decimal(0)
    total = sum((r["amount"] for r in rows.values()), Decimal(0))
    return {"rows": [{"bucket": k, "amount": _s(r["amount"]), "count": r["count"], "locked": _s(r["locked"]),
                      "share": str((r["amount"] / total).quantize(Decimal("0.0001"), ROUND_HALF_UP)) if total > 0 else None}
                     for k, r in rows.items()],
            "total": _s(total), "cash_equivalent": _s(rows["now"]["amount"] + rows["within_3m"]["amount"]),
            "within_3m_until": three.isoformat(), "within_12m_until": twelve.isoformat()}


def _bond_value(bond: Bond, navs: dict[str, dict]) -> Decimal:
    """units × NAV rounded to the đồng when the fund has a NAV; otherwise what it cost (never a guessed NAV)."""
    nav = navs.get(bond.fund) if bond.fund is not None else None
    return (bond.units * Decimal(nav["nav"])).quantize(Decimal(1), ROUND_HALF_UP) if nav else bond.amount


def bond_values(book: DepositBook, navs: dict[str, dict], *, today: date) -> list[dict]:
    """Per bond row: cost, value and where the value comes from — "nav" (with the fund's NAV, its date, whether it is older than
    14 days, and the change from cost), "no_nav" (a fund code without a stored NAV: valued at cost) or "amount" (no fund code)."""
    out = []
    for b in book.bonds:
        row = {"id": b.id, "cost": _s(b.amount), "value": _s(b.amount), "source": "amount"}
        if b.fund is not None:
            nav = navs.get(b.fund)
            if nav is None:
                row |= {"source": "no_nav", "fund": b.fund}
            else:
                value = _bond_value(b, navs)
                row |= {"value": _s(value), "source": "nav", "fund": b.fund, "nav": nav["nav"], "nav_date": nav["date"],
                        "stale": (today - date.fromisoformat(nav["date"])).days > NAV_STALE_DAYS, "change": _s(value - b.amount)}
        out.append(row)
    return out


def _gold_value(row: GoldRow, gold: dict) -> Decimal:
    """chi × the buying price per chỉ, rounded to the đồng, when the price table lists the kind; otherwise what it cost (never a
    guessed price)."""
    price = (gold.get("kinds") or {}).get(row.kind) if row.kind is not None else None
    return (row.chi * Decimal(price["buy"])).quantize(Decimal(1), ROUND_HALF_UP) if price else row.amount


def gold_values(book: DepositBook, gold: dict, *, today: date) -> list[dict]:
    """Per gold row: cost, value and where it comes from — "price" (the buying price per chỉ, the time the table gave it, whether it
    is more than 3 days old, and the change from cost), "no_price" (a kind the table no longer lists: at cost) or "amount" (no kind)."""
    out = []
    for g in book.gold:
        row = {"id": g.id, "cost": _s(g.amount), "value": _s(g.amount), "source": "amount"}
        if g.kind is not None:
            price = (gold.get("kinds") or {}).get(g.kind)
            if price is None:
                row |= {"source": "no_price", "kind": g.kind}
            else:
                value = _gold_value(g, gold)
                as_of = price.get("as_of") or gold["as_of"]  # another shop's kind has its own time
                row |= {"value": _s(value), "source": "price", "kind": g.kind,
                        "buy_per_chi": price["buy"], "as_of": as_of,
                        "break_even": _s((g.amount / g.chi).quantize(Decimal(1), ROUND_UP)),  # the buying price per chỉ that gives the cost back
                        "stale": (today - date.fromisoformat(as_of[:10])).days > GOLD_STALE_DAYS, "change": _s(value - g.amount)}
        out.append(row)
    return out


def totals(book: DepositBook, quotes: dict) -> dict[str, Decimal]:
    """Per list, for Tháp tài sản: principal of every deposit (overdue ones are still in the bank), each bond at its value (units ×
    NAV for a fund with one), each gold row at its value (chi × the buying price for its kind), and the amount of every other row.
    quotes: {"funds": fund NAVs, "gold": gold prices}, either may be missing."""
    def total(rows) -> Decimal:
        return sum((r.amount for r in rows), Decimal(0))
    navs, gold = quotes.get("funds") or {}, quotes.get("gold") or {}
    return {"deposits": sum((d.principal for d in book.deposits), Decimal(0)), "accounts": total(book.accounts),
            "bonds": sum((_bond_value(b, navs) for b in book.bonds), Decimal(0)),
            "gold": sum((_gold_value(g, gold) for g in book.gold), Decimal(0)), "crypto": total(book.crypto)}


def deposit_income(book: DepositBook, *, market_rate: Decimal) -> dict:
    """Monthly interest, unrounded: principal × the sổ's own rate / 12, or the market 12-month rate for a sổ without one (counted)."""
    monthly = sum((d.principal * (d.rate if d.rate is not None else market_rate) / 100 / 12 for d in book.deposits), Decimal(0))
    return {"monthly": monthly, "market_rate_count": sum(1 for d in book.deposits if d.rate is None)}


def bond_income(book: DepositBook, *, default_rate: Decimal, navs: dict[str, dict]) -> dict:
    """Monthly yield, unrounded: value × the row's own rate / 12, or the owner's bond rate for a row without one (counted)."""
    monthly = sum((_bond_value(b, navs) * (b.rate if b.rate is not None else default_rate) / 100 / 12 for b in book.bonds), Decimal(0))
    return {"monthly": monthly, "default_rate_count": sum(1 for b in book.bonds if b.rate is None)}
