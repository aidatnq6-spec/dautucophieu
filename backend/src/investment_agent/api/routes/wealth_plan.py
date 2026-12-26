"""Kế hoạch và thực tế under Mục tiêu dòng tiền thụ động (spec 2026-12-26 WI buổi 2): the plan fixed by the owner (`settings/wealth_plan`)."""

from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.wealth_plan import KEPT, PlanTerms, plan_against_actual, plan_ahead
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.records import read_version
from investment_agent.services.year_end import read_snapshots

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
RECORD = ("settings", "wealth_plan")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class PlanRequest(PlanTerms):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _capital(request: Request, repo, owner) -> str | None:
    """Tháp tài sản less the reserve, as the snapshots are counted; None without its layers, since they would have none to be set against."""
    budget = budget_view(repo, owner, quotes=book_quotes(request.app.state.data_dir, request.app.state.market))[0]
    return budget["base"] if budget.get("pyramid") else None


def _view(request: Request, repo, owner) -> dict:
    record = read_version(repo, owner, *RECORD, None)
    plan = record.payload["plan"] if record else None
    today = now(request).astimezone(VN).date()
    return {"version": record.version if record else 0, "plan": plan, "earlier": record.payload["earlier"] if record else [], "capital": _capital(request, repo, owner),
            "rows": plan_against_actual(plan, read_snapshots(repo, owner), today=today), "ahead": plan_ahead(plan, today=today)}


@router.get("/wealth-plan")
def get_wealth_plan(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/wealth-plan")
def put_wealth_plan(request: Request, body: PlanRequest):
    """Fix the plan from today's capital; the one in use before is kept with the earlier ones."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        capital = _capital(request, repo, owner)
        if capital is None:
            return error(422, "no_tower", "Chưa có Tháp tài sản theo từng lớp nên chưa có vốn để chốt kế hoạch.")
        stored = read_version(repo, owner, *RECORD, None)
        earlier = [*stored.payload["earlier"], stored.payload["plan"]][-KEPT:] if stored else []
        terms = PlanTerms.model_validate(body.model_dump(include=set(PlanTerms.model_fields))).model_dump(mode="json")
        plan = {**terms, "capital": capital, "saved_on": now(request).astimezone(VN).date().isoformat()}
        repo.write(owner, *RECORD, {"plan": plan, "earlier": earlier}, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
