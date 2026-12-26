"""Cấp độ tài chính 1–8 on Hồ sơ & rủi ro (spec 2026-12-26)."""

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.financial_level import GIVES, level_view

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error

router = APIRouter(prefix="/internal")


class GivesRequest(ContractModel):
    gives: bool = Field(strict=True)
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _view(request: Request, repo, owner) -> dict:
    return level_view(repo, owner, data_dir=request.app.state.data_dir, market=request.app.state.market, now=now(request))


@router.get("/financial-level")
def get_financial_level(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/financial-level")
def put_financial_level(request: Request, body: GivesRequest):
    """The owner's own answer for level 8: whether they give to the community."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        repo.write(owner, *GIVES, {"gives": body.gives}, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
