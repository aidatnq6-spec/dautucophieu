"""Nợ vay ròng and Tiền khách trả trước on a watched non-financial ticker's page, read from its stored public statements; the sector's
borrowing adds up the watched tickers of the same sector. Nothing personal is read."""

import re
from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.domain.balance_watch import borrowing_flag, carry, cover_thinning, gross_loss, interest_stress, year_end_provision, inventory_pace, inventory_provision_flow, inventory_view, lending_view, liquidity_rows, provision_flow, net_debt_rows, property_cash, raise_prepay, receivables_view, sector_debt
from investment_agent.market.financial_ratios import kind_of
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.loan_notes import loan_view
from investment_agent.market.sectors import load_sectors
from investment_agent.market.statements import StatementStore
from investment_agent.market.watchlist import load_watchlist

from ..auth import require_owner
from .common import error, unavailable

router = APIRouter(prefix="/internal")
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")
PROPERTY = "Bất động sản"


@router.get("/stock/{symbol}/balance")
def balance(symbol: str, request: Request):
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    symbol, data_dir = symbol.upper(), Path(data_dir)
    if not _SYMBOL.fullmatch(symbol):
        return error(400, "invalid_symbol", "Mã cổ phiếu không hợp lệ.")
    watched = load_watchlist(data_dir).symbols
    if symbol not in watched:
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    sectors = load_sectors(data_dir)[0]
    sector = sectors.get(symbol)
    if kind_of(sector) is not None:
        return error(404, "not_applicable", "Ngân hàng, chứng khoán và bảo hiểm không đọc nợ vay theo cách này.")
    store = StatementStore(data_dir / "statements")
    record = store.read(symbol)
    quarters = (record or {}).get("quarters", {})
    if not quarters:
        return error(404, "no_statements", "Chưa có báo cáo tài chính của mã này.")
    peers = {s: (store.read(s) or {}).get("quarters", {}) for s in watched if sector and sectors.get(s) == sector}
    peers = {s: qs for s, qs in peers.items() if qs}
    return {"symbol": symbol, "sector": sector, "debt": {"rows": net_debt_rows(quarters), "flag": borrowing_flag(quarters)},
            "sector_debt": {**sector_debt(peers), "members": len(peers)} if sector else None,
            "property": property_cash(quarters) if sector == PROPERTY else None,
            "liquidity": liquidity_rows(quarters), "interest_stress": interest_stress(quarters), "carry": carry(quarters),
            "receivables": receivables_view(quarters, {s: qs for s, qs in peers.items() if s != symbol}),
            "raise_prepay": raise_prepay(quarters, (FundamentalsStore(data_dir / "fundamentals").read(symbol) or {}).get("share_issues")),
            "loan_notes": loan_view(data_dir, symbol),  # Cho vay theo thuyết minh (29/12/2026)
            "lending": lending_view(quarters), "provision_flow": provision_flow(quarters), "inventory": inventory_view(quarters),
            "inventory_provision_flow": inventory_provision_flow(quarters), "gross_loss": gross_loss(quarters, property=sector == PROPERTY),
            "cover_thinning": cover_thinning(quarters, property=sector == PROPERTY),
            "year_end_provision": year_end_provision(quarters, (record or {}).get("years", {}), years_modified=(record or {}).get("years_modified"),
                                                     quarters_created=(record or {}).get("quarters_created"), property=sector == PROPERTY),
            "price_check": _price_check(data_dir, symbol, quarters, sector),
            "inventory_pace": inventory_pace(quarters, {s: qs for s, qs in peers.items() if s != symbol}, property=sector == PROPERTY), "revisions": _revisions(data_dir, symbol)}


def _price_check(data_dir: Path, symbol: str, quarters: dict, sector: str | None) -> dict | None:
    """Giá đầu ra giảm nhưng dự phòng không đổi (owner, 23/11/2026); None when the ticker's value chain ties no goods price."""
    from investment_agent.domain.balance_watch import price_check
    from investment_agent.market.value_chains import inventory_price_series
    try:  # a value-chains.json that does not validate leaves the price reading out, never the page (review 23/11/2026 (4))
        found = inventory_price_series(data_dir, symbol)
    except Exception:  # noqa: BLE001 - any failure to read the hand-edited config
        return None
    if found is None:
        return None
    indicator, label, points, sources = found
    return price_check(quarters, points, indicator=indicator, label=label, property=sector == PROPERTY, sources=sources)


def _revisions(data_dir: Path, symbol: str) -> list[dict]:
    """Số đã công bố bị sửa (22/11/2026), newest first, each with its line's name."""
    from investment_agent.market.statement_revisions import LINES, read_revisions
    rows = read_revisions(data_dir, symbol)
    return [{**r, "label": LINES[r["line"]]} for r in sorted(rows, key=lambda r: (r["seen_on"], r["period"]), reverse=True)]
