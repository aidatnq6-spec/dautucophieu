"""Gia tốc đầu tư and Rà soát 6 tháng on Năm tài chính (spec 2026-12-26)."""

from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services import plan_review

from ..auth import require_owner
from .common import now, unavailable

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


@router.get("/invest-rate")
def get_invest_rate(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return plan_review.invest_rate_view(repo, owner, today=now(request).astimezone(VN).date())
    except RepositoryUnavailable:
        return unavailable()


@router.get("/half-review")
def get_half_review(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return plan_review.half_review_view(repo, owner, data_dir=request.app.state.data_dir, today=now(request).astimezone(VN).date())
    except RepositoryUnavailable:
        return unavailable()
