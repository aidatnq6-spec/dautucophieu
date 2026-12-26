"""Kịch bản VN-Index on Kịch bản phân bổ (spec 2026-12-26 thực hành quản trị danh mục)."""

from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.index_zones import IndexPlan
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.index_zones import PLAN, falls_view, index_view
from investment_agent.services.overview import compose_overview

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error

router = APIRouter(prefix="/internal")


class PlanRequest(IndexPlan):
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


def _view(request: Request, repo, owner) -> dict:
    data_dir, market = request.app.state.data_dir, request.app.state.market
    return index_view(repo, owner, data_dir=data_dir, quotes=book_quotes(data_dir, market), holdings=compose_overview(repo, owner, market, now(request))["holdings"])


@router.get("/index-zones")
def get_zones(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.get("/index-zones/falls")
def get_falls(request: Request):
    require_owner(request)
    return unavailable() if request.app.state.data_dir is None else falls_view(request.app.state.data_dir)


@router.put("/index-zones")
def put_zones(request: Request, body: PlanRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        repo.write(owner, *PLAN, body.model_dump(mode="json", exclude={"expected_version", "request_id"}), expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
