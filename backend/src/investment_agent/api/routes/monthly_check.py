"""Lượt xem hằng tháng (spec 2026-12-26 lượt xem hằng tháng)."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.monthly_check import Action, acted
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.monthly_check import RECORD, month_view, read_rounds, run_checks

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")


class ActionRequest(Action):
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


@router.get("/monthly-check")
def get_month(request: Request):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    try:
        return month_view(repo, owner, run_checks(repo, owner, data_dir=data_dir, market=request.app.state.market, now=now(request)), now=now(request))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/monthly-check")
def put_month(request: Request, body: ActionRequest):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    try:
        checks, (rounds, _) = run_checks(repo, owner, data_dir=data_dir, market=request.app.state.market, now=now(request)), read_rounds(repo, owner)
        try:
            rounds = acted(rounds, body, checks, today=now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date())
        except ValueError:
            return error(422, "changed", "Mục này vừa đổi; tải lại trang rồi xem lại.")
        repo.write(owner, *RECORD, {"rounds": [r.model_dump(mode="json") for r in rounds]}, expected_version=body.expected_version, request_id=body.request_id)
        return month_view(repo, owner, checks, now=now(request))
    except WRITE_ERRORS as exc:
        return write_error(exc)
