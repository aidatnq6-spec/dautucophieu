"""Thử tái cơ cấu, Ngưỡng giảm của cả danh mục and Ngồi yên khi thị trường đi ngang (spec 2026-12-26 quản trị rủi ro danh mục)."""

from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field, model_validator

from investment_agent.domain.fall_watch import FallLimit
from investment_agent.domain.models import ContractModel
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.overview import compose_overview
from investment_agent.services.portfolio_guard import FALL, fall_view, plan_view, sideways_view
from investment_agent.services.portfolio_links import LinkError

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")


def _today(request: Request):
    return now(request).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()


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


class PlanRequest(ContractModel):
    """Percent of the whole account for each stock; what is left is cash. Worked out and not kept."""
    targets: Annotated[dict[Annotated[str, Field(pattern=r"^[A-Z0-9]{3,10}$")], Annotated[Decimal, Field(ge=0, le=100)]], Field(max_length=30)]

    @model_validator(mode="after")
    def _whole(self):
        if sum(self.targets.values(), Decimal(0)) > 100:
            raise ValueError("over the whole account")
        return self


@router.post("/portfolio-links/plan")
def post_plan(request: Request, body: PlanRequest):
    def make(repo, owner, data_dir):
        overview = compose_overview(repo, owner, request.app.state.market, now(request))
        return plan_view(repo, owner, data_dir, holdings=overview["holdings"], cash=Decimal(overview["ledger"]["cash"]), targets=body.targets)
    return _answer(request, make)


@router.get("/portfolio-links/fall")
def get_fall(request: Request):
    return _answer(request, lambda repo, owner, data_dir: fall_view(repo, owner, data_dir, today=_today(request)))


class LimitRequest(FallLimit):
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


@router.put("/portfolio-links/fall")
def put_limit(request: Request, body: LimitRequest):
    def make(repo, owner, data_dir):
        try:
            repo.write(owner, *FALL, {"limit": format(body.limit, "f")}, expected_version=body.expected_version, request_id=body.request_id)
        except WRITE_ERRORS as exc:
            return write_error(exc)
        return fall_view(repo, owner, data_dir, today=_today(request))
    return _answer(request, make)


@router.get("/process/sideways")
def get_sideways(request: Request):
    return _answer(request, lambda repo, owner, data_dir: sideways_view(repo, owner, data_dir, today=_today(request)))
