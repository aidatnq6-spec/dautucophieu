"""Cổ phiếu của bạn theo pha kinh tế on Hồ sơ & rủi ro (spec 2026-12-26 WI buổi 3). Reads only."""

from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.domain.investment_clock import clock, year_returns
from investment_agent.domain.phase_stocks import phase_stocks
from investment_agent.market.beta import BetaStore
from investment_agent.market.sector_closes import read_sector_closes
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.overview import compose_overview

from ..auth import require_owner
from .common import now, unavailable
from .macro import _read_shocks

router = APIRouter(prefix="/internal")


@router.get("/phase-stocks")
def get_phase_stocks(request: Request):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    try:
        holdings = compose_overview(repo, owner, request.app.state.market, now(request))["holdings"]
    except RepositoryUnavailable:
        return unavailable()
    closes, sectors = read_sector_closes(Path(data_dir))
    view = clock(_read_shocks(Path(data_dir)), {s: year_returns(c) for s, c in closes.items()}, sectors)
    betas = {s: b["beta"] for s, b in BetaStore(data_dir).read()["values"].items()}
    return phase_stocks(view, values={h["security_id"]: None if h["market_value"] is None else Decimal(h["market_value"]) for h in holdings}, sectors=sectors, betas=betas)
