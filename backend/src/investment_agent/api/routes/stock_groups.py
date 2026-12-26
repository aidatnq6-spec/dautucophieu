"""Sáu nhóm cổ phiếu on Theo dõi (spec 2026-12-26 quy trình danh mục, bổ sung buổi 3). Reads only."""

from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.domain.stock_groups import GROUPS, group_shares, stock_groups
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.sector_closes import read_sectors
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.overview import compose_overview

from ..auth import require_owner
from .common import now, unavailable

router = APIRouter(prefix="/internal")


@router.get("/stock-groups")
def get_stock_groups(request: Request):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    try:
        holdings = compose_overview(repo, owner, request.app.state.market, now(request))["holdings"]
    except RepositoryUnavailable:
        return unavailable()
    values = {h["security_id"]: None if h["market_value"] is None else Decimal(h["market_value"]) for h in holdings}
    sectors = read_sectors(Path(data_dir))
    store, placed = FundamentalsStore(Path(data_dir) / "fundamentals"), {}
    for symbol in sorted({*load_watchlist(data_dir).symbols, *values}):
        record = store.read(symbol) or {}
        placed[symbol] = stock_groups(record.get("annual") or {}, sector=sectors.get(symbol), quarters=record.get("quarters"))
    rows = [{"id": g, "stocks": [{"symbol": s, "held": s in values, "year": p["year"], "why": x["why"]} for s, p in placed.items() for x in p["groups"] if x["id"] == g]} for g in GROUPS]
    return {"rows": rows, "none": [s for s, p in placed.items() if p["year"] and not p["groups"]], "unread": [s for s, p in placed.items() if not p["year"]],
            "partial": [s for s, p in placed.items() if p["year"] and p["missing"]], "held": group_shares(placed, values) if values else None}
