"""Cổ tức so với tiền gửi (My Portfolio buổi 4, nhóm phòng thủ): what each stock paid in cash over the last twelve months on today's price, after the dividend tax, beside a
year's deposit. A dividend already paid promises no next one and the price can fall, which a deposit does not; the page says so."""

from collections.abc import Iterable
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

LOOK = 5  # whole years before this one, or fewer when the stored list is shorter


def _s(v: Decimal, places: str = "0.0001") -> str:
    return format(v.quantize(Decimal(places), ROUND_HALF_UP), "f")


def dividend_row(symbol: str, record: dict, *, price: Decimal | None, tax: Decimal, deposit: Decimal | None, today: date, since_year: int) -> dict:
    """record: the stored fundamentals; since_year: the first year the stored lists cover. A bonus issue after a payment thins what one of today's shares got, so that payment is spread over the shares it became; an issue of
    unknown ratio leaves the yield unsaid."""
    paid = [(d["date"], Decimal(d["cash"])) for d in record.get("dividends") or [] if Decimal(d["cash"]) > 0]
    since = (today - timedelta(days=365)).isoformat()
    cash, reason = Decimal(0), None
    for day, amount in paid:
        if not since < day <= today.isoformat():
            continue
        for i in record.get("share_issues") or []:
            if i.get("kind") == "bonus" and day < i["date"] <= today.isoformat():
                if i.get("ratio") is None:
                    reason = "unknown_issue"
                else:
                    amount /= 1 + Decimal(str(i["ratio"]))
        cash += amount
    span = range(max(since_year, today.year - LOOK), today.year)
    years = [y for y in span if any(d[:4] == str(y) for d, _ in paid)]
    reason = "no_price" if not price else reason
    net = cash * (1 - tax) / price if not reason else None
    return {"symbol": symbol, "reason": reason, "cash": _s(cash, "1"), "yield": _s(cash / price) if not reason else None, "net": _s(net) if net is not None else None,
            "over": _s(net - deposit) if net is not None and deposit is not None else None, "years": len(years), "of": len(span)}


def ranked(rows: Iterable[dict]) -> list[dict]:
    return sorted(rows, key=lambda r: (r["net"] is None, -Decimal(r["net"] or 0), r["symbol"]))
