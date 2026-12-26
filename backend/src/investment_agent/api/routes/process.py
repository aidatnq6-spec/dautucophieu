"""Quy trình danh mục (spec 2026-12-26): one read for the page, and the owner's three records (vay ký quỹ, chiến lược, nhịp của tám bước)."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel
from investment_agent.domain.portfolio_strategy import Strategy
from investment_agent.domain.process_steps import STEPS as STEP_NAMES, StepTerms
from investment_agent.domain.return_sources import MarginDebt, MarginDebts, ledger_years
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.portfolio_process import DEBT, LEDGER, STEPS, STRATEGY, process_view
from investment_agent.services.records import LedgerBook, read_version
from investment_agent.services.strategy_styles import styles_view

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
Version = Annotated[int, Field(strict=True, ge=0)]
RequestId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


class DebtRequest(ContractModel):
    year: int = Field(strict=True, ge=2000, le=2100)
    debt: MarginDebt | None  # None: undeclared again
    expected_version: Version
    request_id: RequestId


class StrategyRequest(Strategy):
    expected_version: Version
    request_id: RequestId


class StepsRequest(ContractModel):
    months: dict[str, int]
    mark: str | None = None  # the step done today; earlier marks stay
    expected_version: Version
    request_id: RequestId


def _today(request: Request):
    return now(request).astimezone(VN).date()


def _view(request: Request, repo, owner) -> dict:
    return process_view(repo, owner, data_dir=request.app.state.data_dir, today=_today(request))


def _save(request: Request, body, key, payload):
    """payload: made from the repository and the owner, or a response to refuse with."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        made = payload(repo, owner)
        if not isinstance(made, dict):
            return made
        repo.write(owner, *key, made, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)


@router.get("/process")
def get_process(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.get("/process/styles")
def get_styles(request: Request):
    """Sáu chiến lược của bài: read apart from the page, which must not wait for it."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return styles_view(repo, owner, data_dir=request.app.state.data_dir, market=request.app.state.market, today=_today(request))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/process/debt")
def put_debt(request: Request, body: DebtRequest):
    def payload(repo, owner):
        events = list(LedgerBook(read_version(repo, owner, *LEDGER, None)).effective().events)
        if body.year not in ledger_years(events, today=_today(request)):
            return error(422, "invalid_year", "Sổ giao dịch không có năm này.")
        stored = read_version(repo, owner, *DEBT, None)
        years = dict(MarginDebts.model_validate(stored.payload).years) if stored else {}
        years.pop(body.year, None)
        if body.debt is not None:
            years[body.year] = body.debt
        return MarginDebts(years=years).model_dump(mode="json")
    return _save(request, body, DEBT, payload)


@router.put("/process/strategy")
def put_strategy(request: Request, body: StrategyRequest):
    return _save(request, body, STRATEGY, lambda repo, owner: Strategy.model_validate(body.model_dump(exclude={"expected_version", "request_id"})).model_dump(mode="json"))


@router.put("/process/steps")
def put_steps(request: Request, body: StepsRequest):
    def payload(repo, owner):
        stored = read_version(repo, owner, *STEPS, None)
        marks = dict(StepTerms.model_validate(stored.payload).marks) if stored else {}
        if body.mark is not None:
            marks[body.mark] = _today(request)
        try:
            return StepTerms(months=body.months, marks=marks).model_dump(mode="json")
        except ValueError:
            return error(422, "invalid_steps", f"Số tháng của mỗi bước từ 1 đến 36; bước {STEP_NAMES['execute'][0].lower()} không có hạn.")
    return _save(request, body, STEPS, payload)
