"""Các mã trùng nhau và beta danh mục on Danh mục (spec 2026-12-26 cấu trúc danh mục). Reads only."""

from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.overview import compose_overview
from investment_agent.services.portfolio_links import LinkError, links_view, risk_view, what_if

from ..auth import require_owner
from .common import error, now, unavailable

router = APIRouter(prefix="/internal")


def _answer(request: Request, make):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    try:
        return make(repo, owner, data_dir)
    except RepositoryUnavailable:
        return unavailable()
    except LinkError as exc:
        return error(422, "invalid_change", str(exc))


def _holdings(request: Request, repo, owner) -> list[dict]:
    return compose_overview(repo, owner, request.app.state.market, now(request))["holdings"]


@router.get("/portfolio-links")
def get_links(request: Request):
    return _answer(request, lambda repo, owner, data_dir: links_view(_holdings(request, repo, owner), data_dir))


@router.get("/portfolio-links/risk")
def get_risk(request: Request):
    return _answer(request, lambda repo, owner, data_dir: risk_view(repo, owner, data_dir, today=now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()))


@router.get("/portfolio-links/whatif/{out}/{into}/{amount}")
def get_what_if(request: Request, out: str, into: str, amount: str):
    """Path parameters: the web proxy forwards the path only. CASH stands for money outside the stocks."""
    require_owner(request)
    out, into = out.strip().upper(), into.strip().upper()
    if any(not s.isalnum() or len(s) > 10 for s in (out, into)):
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    try:
        money = Decimal(amount)
    except InvalidOperation:
        return error(422, "invalid_amount", "Số tiền không hợp lệ.")
    if not money.is_finite() or money <= 0:
        return error(422, "invalid_amount", "Số tiền phải lớn hơn 0.")
    return _answer(request, lambda repo, owner, data_dir: what_if(_holdings(request, repo, owner), data_dir, out=out, into=into, amount=money))
