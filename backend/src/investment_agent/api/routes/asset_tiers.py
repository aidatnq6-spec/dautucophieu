"""Tháp 5 tầng on Hồ sơ & rủi ro (spec 2026-12-26 WI buổi 2): what the books hold, on the lesson's tiers. Reads only."""

from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

from investment_agent.domain.asset_tiers import asset_tiers
from investment_agent.domain.deposit_book import bond_values
from investment_agent.domain.property_book import PropertyBook
from investment_agent.market.fund_nav import fund_profiles
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.deposit_book import book_quotes, read_book
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.property_book import RECORD as PROPERTY_BOOK
from investment_agent.services.records import read_version
from investment_agent.services.theses import position_shares

from ..auth import require_owner
from .common import now, unavailable

router = APIRouter(prefix="/internal")


@router.get("/asset-tiers")
def get_asset_tiers(request: Request):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None:
        return unavailable()
    quotes = book_quotes(data_dir, request.app.state.market)
    try:
        pyramid = budget_view(repo, owner, quotes=quotes)[0].get("pyramid")
        if pyramid is None:
            return {"status": "no_tower"}
        book, _ = read_book(repo, owner)
        stored = read_version(repo, owner, *PROPERTY_BOOK, None)
        shares = position_shares(repo, owner)
    except RepositoryUnavailable:
        return unavailable()
    points = {symbol: quotes["stocks"](symbol) for symbol in sorted(shares)}
    profiles = fund_profiles(data_dir)
    bonds = None if book is None else [
        {"name": b.name, "value": Decimal(row["value"]), "fund": b.fund, "kind": (profiles.get(b.fund) or {}).get("kind") if b.fund else None}
        for row, b in zip(bond_values(book, quotes["funds"], today=now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()), book.bonds)]
    lists = load_watchlist(Path(data_dir) if data_dir is not None else None)
    out = asset_tiers(layers={x["id"]: Decimal(x["amount"]) for x in pyramid["layers"]}, bonds=bonds,
                      stocks=[{"symbol": s, "value": shares[s] * p.price if p is not None else None} for s, p in points.items()],
                      vn30=set(lists.groups["VN30"]) if lists.groups.get("VN30") else None, book=PropertyBook.model_validate(stored.payload) if stored else None)
    return {"status": "ok", **out, "vn30_date": lists.group_dates.get("VN30"), "bonds_whole": bonds is None}
