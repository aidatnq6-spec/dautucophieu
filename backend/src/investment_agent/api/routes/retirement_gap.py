"""Khoảng thiếu khi nghỉ hưu on Dòng tiền & mục tiêu (spec 2026-12-26 WI buổi 4): the owner's entries are `settings/retirement`; rate and inflation
follow Mục tiêu dòng tiền thụ động, else the 12-month deposit rate and Vietnam's latest CPI on the year."""

from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.retirement_gap import RetirementPlan, retirement_gap
from investment_agent.market.leading import MacroStore
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.contributions import PLAN as CONTRIBUTION_PLAN
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.passive_income import RECORD as GOAL
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error
from .wealth_check import RECORD as WEALTH_CHECK

router = APIRouter(prefix="/internal")
RECORD = ("settings", "retirement")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class RetirementRequest(RetirementPlan):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _assumed(data_dir, goal: dict, field: str, key: str) -> dict:
    """{value, date}: the owner's own figure (no date), else the latest stored one, else None."""
    if goal.get(field) is not None:
        return {"value": goal[field], "date": None}
    latest = (MacroStore(Path(data_dir)).read(key) or [None])[-1] if data_dir is not None else None
    return {"value": latest["value"] if latest else None, "date": latest["date"] if latest else None}


def _view(request: Request, repo, owner) -> dict:
    data_dir = request.app.state.data_dir
    record, goal, wealth, monthly = (read_version(repo, owner, *r, None) for r in (RECORD, GOAL, WEALTH_CHECK, CONTRIBUTION_PLAN))
    rate = _assumed(data_dir, goal.payload if goal else {}, "rate", "deposit_12m")
    inflation = _assumed(data_dir, goal.payload if goal else {}, "inflation", "vn_cpi_yoy")
    default = wealth.payload["expenses"] if wealth else None
    out = {"version": record.version if record else 0, "plan": None, "default_spending": default, "rate": rate, "inflation": inflation, "contribution": monthly.payload["amount"] if monthly else "0",
           "missing": [], "result": None}
    if record is None:
        return out
    plan = RetirementPlan.model_validate(record.payload)
    spending = plan.spending if plan.spending is not None else Decimal(default) if default else None
    missing = [name for name, value in (("spending", spending), ("rate", rate["value"]), ("inflation", inflation["value"])) if not value]
    out |= {"plan": plan.model_dump(mode="json"), "missing": missing}
    if missing:
        return out
    budget, _ = budget_view(repo, owner, quotes=book_quotes(data_dir, request.app.state.market))
    return {**out, "result": retirement_gap(plan, spending=spending, rate=Decimal(rate["value"]), inflation=Decimal(inflation["value"]),
                                            capital=Decimal(budget["base"]) if budget.get("status") == "ok" else None, contribution=Decimal(out["contribution"]),
                                            today=now(request).astimezone(VN).date())}


@router.get("/passive-income/retirement")
def get_retirement(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/passive-income/retirement")
def put_retirement(request: Request, body: RetirementRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        plan = RetirementPlan(**body.model_dump(exclude={"expected_version", "request_id"}))
        repo.write(owner, *RECORD, plan.model_dump(mode="json"), expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
