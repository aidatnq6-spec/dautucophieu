"""Bất động sản và khoản vay on Hồ sơ & rủi ro, with the whole picture of what the owner has and owes."""

from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.debt_use import debt_use
from investment_agent.domain.property_book import PropertyBook
from investment_agent.domain.required_return import yearly_growth
from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.financial_level import VN, monthly_flow
from investment_agent.services.property_book import RECORD, property_view

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error

router = APIRouter(prefix="/internal")


class BookRequest(PropertyBook):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _view(request: Request, repo, owner) -> dict:
    view = property_view(repo, owner, market=request.app.state.market, data_dir=request.app.state.data_dir, now=now(request))
    income, _, source = monthly_flow(repo, owner, now(request).astimezone(VN).date())
    return {**view, "debt_use": {**debt_use(PropertyBook.model_validate(view["book"]), view["picture"], income=income), "income_from": source}}


@router.get("/property-book")
def get_book(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.get("/property-book/marks")
def marks(request: Request):
    """Public rates to set a loan's against (Trả nợ sớm hay đầu tư): the 12-month deposit rate, and VN-Index's growth a year over its stored history."""
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    data_dir = Path(request.app.state.data_dir)
    deposits, points = MacroStore(data_dir).read("deposit_12m"), SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")
    index = None
    if len(points) >= 2:
        (a, first), (b, last) = points[0], points[-1]
        index = {"rate": yearly_growth((a.date(), Decimal(str(first))), (b.date(), Decimal(str(last)))), "from": a.date().isoformat(), "to": b.date().isoformat()}
    return {"deposit": {"value": deposits[-1]["value"], "date": deposits[-1]["date"]} if deposits else None, "vnindex": index}


@router.put("/property-book")
def put_book(request: Request, body: BookRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    payload = PropertyBook.model_validate(body.model_dump(exclude={"expected_version", "request_id"})).model_dump(mode="json")
    try:
        repo.write(owner, *RECORD, payload, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
