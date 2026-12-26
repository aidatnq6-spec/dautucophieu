"""Hai câu hỏi trước khi mua, and the holdings that reached their valuation (spec 2026-12-26 cấu trúc danh mục). Reads only."""

from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.buy_context import at_fair_value, buy_context
from investment_agent.services.overview import compose_overview

from ..auth import require_owner
from .common import error, now, unavailable

router = APIRouter(prefix="/internal")


def _answer(request: Request, make):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    today = now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    try:
        return make(repo, owner, {"data_dir": data_dir, "market": request.app.state.market, "today": today})
    except RepositoryUnavailable:
        return unavailable()


@router.get("/buy-context/stock/{symbol}")
def get_buy_context(request: Request, symbol: str):
    require_owner(request)
    symbol = symbol.strip().upper()
    if not symbol.isalnum() or len(symbol) > 10:
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    return _answer(request, lambda repo, owner, more: buy_context(repo, owner, symbol, **more))


@router.get("/buy-context/reached")
def get_reached(request: Request):
    return _answer(request, lambda repo, owner, more: at_fair_value(repo, owner, compose_overview(repo, owner, request.app.state.market, now(request))["holdings"], **more))
