"""Các mã trùng nhau và beta danh mục on Danh mục (spec 2026-12-26 cấu trúc danh mục). Reads only."""

from decimal import Decimal, InvalidOperation
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field, model_validator

from investment_agent.domain.models import ContractModel, UnsignedAmount
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.overview import compose_overview
from investment_agent.services.portfolio_links import LEVELS, LinkError, links_view, read_levels, risk_cards, risk_view, turns_view, what_if

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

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


@router.get("/portfolio-links/cards")
def get_cards(request: Request):
    return _answer(request, lambda repo, owner, data_dir: risk_cards(repo, owner, _holdings(request, repo, owner)))


@router.get("/portfolio-links/turns")
def get_turns(request: Request):
    return _answer(request, lambda repo, owner, data_dir: turns_view(repo, owner, data_dir, today=now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()))


class Levels(ContractModel):
    """Two prices in đồng and what the owner means to do there; both empty takes the stock off the list."""
    symbol: Annotated[str, Field(pattern=r"^[A-Z0-9]{1,10}$")]
    up: UnsignedAmount | None
    up_action: str = Field(default="", max_length=300)
    down: UnsignedAmount | None
    down_action: str = Field(default="", max_length=300)
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]

    @model_validator(mode="after")
    def _apart(self):
        if any(v is not None and v <= 0 for v in (self.up, self.down)) or (self.up and self.down and self.up <= self.down):
            raise ValueError("the upper price is over the lower one")
        return self


@router.put("/portfolio-links/cards")
def put_levels(request: Request, body: Levels):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        levels, _ = read_levels(repo, owner)
        row = body.model_dump(mode="json", exclude={"symbol", "expected_version", "request_id"})
        levels = {**{s: v for s, v in levels.items() if s != body.symbol}, **({body.symbol: row} if body.up or body.down else {})}
        repo.write(owner, *LEVELS, {"levels": levels}, expected_version=body.expected_version, request_id=body.request_id)
        return risk_cards(repo, owner, _holdings(request, repo, owner))
    except WRITE_ERRORS as exc:
        return write_error(exc)
