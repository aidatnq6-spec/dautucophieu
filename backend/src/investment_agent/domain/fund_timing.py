"""Bạn lãi bao nhiêu so với chính quỹ bạn mua (spec 2026-12-26 WI buổi 4, Peter Lynch's trap): a fund can rise while its buyers lose, when most of their
money went in near the top. The owner's purchases in Kế hoạch tích sản against the same fund's NAV over the same days. The fund's price at the first
purchase is what was paid per unit, never a guessed NAV. Personal data; never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from math import exp

from .accumulation import Buy, Plan
from .deposit_book import NAV_STALE_DAYS


def money_growth(flows: list[tuple[int, float]], value: float, days: int) -> float:
    """The growth over the whole time of money put in on these days (counted from the first) that ends at value: one constant rate for all of it."""
    low, high = -60.0, 60.0  # logarithm of the growth over the whole time
    for _ in range(200):
        mid = (low + high) / 2
        if sum(amount * exp(mid * (days - day) / days) for day, amount in flows) < value:
            low = mid
        else:
            high = mid
    return exp((low + high) / 2) - 1


def _ratio(value) -> str:
    return format(Decimal(str(value)).quantize(Decimal("0.0001"), ROUND_HALF_UP) + 0, "f")


def fund_timing(plans: tuple[Plan, ...], buys: tuple[Buy, ...], navs: dict[str, dict], *, today: date) -> dict:
    """navs: {code: {nav, date}}. Rows by fund code; a purchase on or after the latest NAV's day is left out and counted, as no NAV has followed it."""
    codes = {p.id: p.fund for p in plans if p.asset == "fund"}
    rows = []
    for code in sorted({codes[b.plan] for b in buys if codes.get(b.plan)}):
        mine = sorted((b for b in buys if codes.get(b.plan) == code), key=lambda b: b.on)
        quote = navs.get(code)
        base = {"code": code, "first": mine[0].on.isoformat(), "buys": len(mine), "later": 0, "cost": None, "value": None, "gain": None, "ratio": None, "nav": quote["nav"] if quote else None,
                "nav_on": quote["date"] if quote else None, "stale": False, "paid_first": None, "average": None, "fund": None, "own": None, "gap": None}
        if quote is None:
            rows.append({**base, "status": "no_nav"})
            continue
        nav_on, nav = date.fromisoformat(quote["date"]), Decimal(quote["nav"])
        counted = [b for b in mine if b.on < nav_on]
        base |= {"later": len(mine) - len(counted), "stale": (today - nav_on).days > NAV_STALE_DAYS}
        if not counted:
            rows.append({**base, "status": "too_new"})
            continue
        cost, units = sum(b.amount for b in counted), sum(b.quantity for b in counted)
        opening = [b for b in counted if b.on == counted[0].on]
        paid_first = sum(b.amount for b in opening) / sum(b.quantity for b in opening)
        value, days = units * nav, (nav_on - counted[0].on).days
        fund = nav / paid_first - 1
        row = {**base, "cost": format(cost, "f"), "value": format(value.quantize(Decimal(1), ROUND_HALF_UP), "f"), "gain": format((value - cost).quantize(Decimal(1), ROUND_HALF_UP), "f"),
               "ratio": _ratio(value / cost - 1), "paid_first": format(paid_first.quantize(Decimal("0.01"), ROUND_HALF_UP), "f"), "average": format((cost / units).quantize(Decimal("0.01"), ROUND_HALF_UP), "f"),
               "fund": _ratio(fund)}
        if len(opening) == len(counted):
            rows.append({**row, "status": "one_day"})
            continue
        own = money_growth([((b.on - counted[0].on).days, float(b.amount)) for b in counted], float(value), days)
        rows.append({**row, "own": _ratio(own), "gap": _ratio(Decimal(_ratio(own)) - Decimal(_ratio(fund))), "status": "trap" if value < cost and fund > 0 else "ok"})
    return {"rows": rows, "no_code": sum(1 for p in plans if p.asset == "fund" and p.fund is None and any(b.plan == p.id for b in buys))}
