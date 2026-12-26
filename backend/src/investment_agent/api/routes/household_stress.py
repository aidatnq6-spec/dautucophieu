"""Thử sức chịu đựng cả nhà on Hồ sơ & rủi ro (spec 2026-12-26 WI buổi 2). POST carries the shock and saves nothing."""

from fastapi import APIRouter, Request

from investment_agent.domain.household_stress import Shock
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.household_stress import household_view

from ..auth import require_owner
from .common import now, unavailable

router = APIRouter(prefix="/internal")


def _view(request: Request, shock: Shock | None):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return household_view(repo, owner, shock=shock, data_dir=request.app.state.data_dir, market=request.app.state.market, now=now(request))
    except RepositoryUnavailable:
        return unavailable()


@router.get("/household-stress")
def get_household_stress(request: Request):
    return _view(request, None)


@router.post("/household-stress")
def post_household_stress(request: Request, body: Shock):
    return _view(request, body)
