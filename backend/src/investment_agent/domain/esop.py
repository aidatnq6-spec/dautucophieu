"""Sổ ESOP nhập tay (owner, 13/12/2026; Behind the Numbers buổi 2, Long Phan): shares sold to staff below the market are pay, but VAS leaves
the gap out of the income statement (IFRS 2 books it as an expense). The owner enters each issue from the company's own documents; the
market price is VNDirect's unadjusted close on the day entered, or the owner's own figure. Public company figures, kept in the owner's
store (`settings/esop_<MÃ>`) and never sent anywhere. Nothing is guessed: a missing price or profit is named."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

YEAR = re.compile(r"^20\d{2}$")
MAX_ENTRIES = 40


class EsopError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _decimal(value, code: str, message: str, *, whole: bool = False, positive: bool = False) -> Decimal:
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise EsopError(code, message) from None
    if not d.is_finite() or d < 0 or (positive and d <= 0) or (whole and d != d.to_integral_value()):
        raise EsopError(code, message)
    return d


def validate_entries(rows: list[dict]) -> list[dict]:
    """The owner's issues, checked: fiscal year, issue date, shares, issue price and market price in đồng (market price may be left out,
    for the route to look up), the market price's source and the document the figures came from."""
    if len(rows) > MAX_ENTRIES:
        raise EsopError("too_many", f"Tối đa {MAX_ENTRIES} đợt.")
    out = []
    for r in rows:
        source = " ".join(str(r.get("source") or "").split())
        if not source or len(source) > 400:
            raise EsopError("invalid_source", "Ghi nguồn của đợt (văn bản, trang), tối đa 400 ký tự.")
        year = str(r.get("year") or "")
        if not YEAR.fullmatch(year):
            raise EsopError("invalid_year", "Năm tài chính theo dạng 2024.")
        try:
            day = date.fromisoformat(str(r.get("date") or "")).isoformat()
        except ValueError:
            raise EsopError("invalid_date", "Ngày theo dạng 2024-06-03.") from None
        shares = _decimal(r.get("shares"), "invalid_shares", "Số cổ phiếu là số nguyên dương.", whole=True, positive=True)
        price = _decimal(r.get("price"), "invalid_price", "Giá là số đồng không âm.")
        market = r.get("market_price")
        market = None if market in (None, "") else _decimal(market, "invalid_price", "Giá là số đồng không âm.")
        out.append({"year": year, "date": day, "shares": str(shares), "price": str(price), "market_price": None if market is None else str(market),
                    "market_source": (str(r.get("market_source") or "")[:200] or None) if market is not None else None, "source": source})
    return sorted(out, key=lambda e: (e["year"], e["date"]))


def entry_cost(e: dict) -> Decimal | None:
    """Shares times the gap between the market and the issue price; none without a market price."""
    if e.get("market_price") is None:
        return None
    return Decimal(e["shares"]) * (Decimal(e["market_price"]) - Decimal(e["price"]))


def yearly(entries: list[dict], profits: dict[str, Decimal]) -> list[dict]:
    """Each fiscal year's ESOP cost against its profit after tax (profits: year -> đồng, the stored annual figures)."""
    out = []
    for year in sorted({e["year"] for e in entries}):
        mine = [e for e in entries if e["year"] == year]
        shares = sum((Decimal(e["shares"]) for e in mine), Decimal(0))
        unpriced = [e for e in mine if e.get("market_price") is None]
        profit = profits.get(year)
        if unpriced:
            out.append({"year": year, "shares": str(shares), "cost": None, "profit": None, "after": None, "share": None,
                        "missing": "Chưa có thị giá ngày " + ", ".join(e["date"] for e in unpriced)})
            continue
        cost = sum((entry_cost(e) for e in mine), Decimal(0))
        row = {"year": year, "shares": str(shares), "cost": str(cost), "profit": None, "after": None, "share": None, "missing": None}
        if profit is None:
            row["missing"] = f"Chưa có LNST năm {year} trong kho"
        else:
            row.update(profit=str(profit), after=str(profit - cost),
                       share=str((cost / profit).quantize(Decimal("0.0001"))) if profit > 0 else None)
            if profit <= 0:
                row["missing"] = f"LNST năm {year} không dương, không tính tỷ lệ"
        out.append(row)
    return out
