"""Trục thời gian các mục tiêu lớn on Hồ sơ & rủi ro (owner, 20/12/2026): the stored plan and what it is set against; the page does the sums."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.goal_timeline import GoalPlan
from investment_agent.domain.profile import ConfirmedProfile
from investment_agent.domain.property_book import PropertyBook
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.cashflow import RECORD as CASHFLOW, closed_months
from investment_agent.services.property_book import RECORD as PROPERTY_BOOK
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error

router = APIRouter(prefix="/internal")
RECORD = ("settings", "goal_timeline")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class PlanRequest(GoalPlan):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def average_savings(stored: dict | None, today: date) -> dict | None:
    """Income less spending, averaged over the last closed months; None without any. Below zero is shown as it is."""
    keys = closed_months(stored or {}, today)
    if not keys:
        return None
    total = sum((Decimal(stored["months"][k]["income"]) - Decimal(stored["months"][k]["spending"]) for k in keys), Decimal(0))
    return {"amount": format((total / len(keys)).quantize(Decimal(1), ROUND_HALF_UP), "f"), "months": keys}


def _profile_goals(repo, owner) -> list[dict]:
    record = read_version(repo, owner, "profile_versions", "main", None)
    goals = ConfirmedProfile.model_validate(record.payload).profile.goals if record else ()
    return [{"id": f"hs-{i + 1}", "name": f"Mục tiêu {i + 1} trong hồ sơ", "due": g.due_date.isoformat(), "amount": format(g.amount, "f"),
             "funded": format(sum((f.amount for f in g.funding), Decimal(0)), "f")} for i, g in enumerate(goals)]


def _view(request: Request, repo, owner) -> dict:
    today = now(request).astimezone(VN).date()
    stored, book = read_version(repo, owner, *RECORD, None), read_version(repo, owner, *PROPERTY_BOOK, None)
    plan = GoalPlan.model_validate(stored.payload) if stored else GoalPlan()
    loans = PropertyBook.model_validate(book.payload).loans if book else ()
    cashflow = read_version(repo, owner, *CASHFLOW, None)
    return {"version": stored.version if stored else 0, "today": today.isoformat(), "plan": plan.model_dump(mode="json"), "profile_goals": _profile_goals(repo, owner),
            "average": average_savings(cashflow.payload if cashflow else None, today), "loans": [x.model_dump(mode="json") for x in loans]}


@router.get("/goal-timeline")
def get_plan(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/goal-timeline")
def put_plan(request: Request, body: PlanRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    payload = GoalPlan.model_validate(body.model_dump(exclude={"expected_version", "request_id"})).model_dump(mode="json")
    try:
        repo.write(owner, *RECORD, payload, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
