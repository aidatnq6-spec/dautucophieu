"""Cổ tức so với tiền gửi on Theo dõi (spec 2026-12-26 cấu trúc danh mục). Reads only."""

from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

from investment_agent.domain.dividend_deposit import dividend_row, ranked
from investment_agent.domain.market_rules import load_market_rules
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.leading import MacroStore
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.theses import position_shares

from ..auth import require_owner
from .common import now, unavailable

router = APIRouter(prefix="/internal")


@router.get("/dividend-deposit")
def get_dividend_deposit(request: Request):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    try:
        held = {s for s, n in position_shares(repo, owner).items() if n}
    except RepositoryUnavailable:
        return unavailable()
    today, market = now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date(), request.app.state.market
    rates = MacroStore(Path(data_dir)).read("deposit_12m")
    deposit = Decimal(rates[-1]["value"]) / 100 if rates else None
    tax, store, rows, unread = Decimal(load_market_rules().dividend_tax_rate), FundamentalsStore(Path(data_dir) / "fundamentals"), [], []
    records = {s: store.read(s) for s in sorted({*load_watchlist(data_dir).symbols, *held})}
    since_year = int(min((d["date"][:4] for r in records.values() if r for d in r.get("dividends") or []), default=str(today.year)))
    for symbol, record in records.items():
        if record is None:
            unread.append(symbol)
            continue
        point = market.price(symbol) if market else None
        rows.append({**dividend_row(symbol, record, price=point.price if point else None, tax=tax, deposit=deposit, today=today, since_year=since_year), "held": symbol in held})
    return {"rows": ranked(rows), "unread": unread, "since": since_year, "tax": str(tax), "deposit": {"rate": str(deposit), "date": rates[-1]["date"]} if rates else None}
