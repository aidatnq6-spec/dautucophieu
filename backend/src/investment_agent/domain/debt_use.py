"""Nợ tiêu dùng và nợ đầu tư (spec 2026-12-26, Wealth Intelligence buổi 2): what the debt paid for, against those very assets, and the loans'
payments against income. Consumer assets: the home lived in, cars and goods. A loan whose purpose the owner has not said is named, and no
ratio is given on part of the debt. Personal data; never sent to a model."""

from decimal import ROUND_HALF_UP, Decimal

from .property_book import PropertyBook

PURPOSES = ("live", "consume", "invest")
ZERO = Decimal(0)


def _ratio(a: Decimal, b: Decimal) -> str | None:
    return format((a / b).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f") if b > 0 else None


def debt_use(book: PropertyBook, picture: dict, *, income: Decimal | None) -> dict:
    """picture: domain.property_book.picture of the same book; income: đồng a month, None when not known."""
    s = lambda v: format(v, "f")  # noqa: E731
    owed = [x for x in book.loans if x.balance]
    debt = {p: sum((x.balance for x in owed if x.purpose == p), ZERO) for p in PURPOSES}
    unset = [x.name for x in owed if x.purpose is None]
    no_balance = [x.name for x in book.loans if x.balance is None]
    placed = not unset and not no_balance
    goods = sum((c.value for c in book.consumables if c.value is not None), ZERO)
    goods_missing = [c.name for c in book.consumables if c.value is None]
    homes = [p for p in book.properties if p.purpose == "live"]
    valued = not goods_missing and all(p.value is not None for p in homes)
    consumer = goods + sum((p.value for p in homes if p.value is not None), ZERO)
    invest = Decimal(picture["invest_total"]) if picture["invest_total"] is not None else None
    payment = Decimal(picture["payments"])
    ratio = _ratio(payment, income) if income is not None and not picture["payments_missing"] else None
    return {"debt": {**{k: s(v) for k, v in debt.items()}, "unset": s(sum((x.balance for x in owed if x.purpose is None), ZERO))}, "unset": unset, "no_balance": no_balance,
            "consumables": s(goods), "consumables_missing": goods_missing, "consumer_assets": s(consumer) if valued else None,
            "consumer_ratio": _ratio(debt["live"] + debt["consume"], consumer) if placed and valued else None,
            "invest_assets": s(invest) if invest is not None else None, "invest_ratio": _ratio(debt["invest"], invest) if placed and invest is not None else None,
            "net_worth_with": s(Decimal(picture["net_worth"]) + goods) if picture["net_worth"] is not None and not goods_missing else None,
            "payment": s(payment), "income": s(income.quantize(Decimal(1), ROUND_HALF_UP)) if income is not None else None, "payment_ratio": ratio,
            "over": Decimal(ratio) * 100 > book.debt_ceiling if ratio is not None else None, "debt_ceiling": s(book.debt_ceiling)}
