"""Vòng lặp khép kín on Năm tài chính (spec 2026-12-26 WI buổi 3): the owner's share of income to invest and what each withdrawal was for (`settings/closed_loop`)."""

from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.closed_loop import LoopTerms, closed_loop
from investment_agent.repositories.personal import RepositoryUnavailable, prefetch
from investment_agent.services.accumulation import RECORD as ACCUMULATION, read_data
from investment_agent.services.cashflow import RECORD as CASHFLOW
from investment_agent.services.records import LedgerBook, read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error

router = APIRouter(prefix="/internal")
RECORD, LEDGER = ("settings", "closed_loop"), ("ledger_events", "main")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class LoopRequest(LoopTerms):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _events(repo, owner) -> list:
    return list(LedgerBook(read_version(repo, owner, *LEDGER, None)).effective().events)


def _view(request: Request, repo, owner) -> dict:
    prefetch(getattr(repo, "authoritative", repo), owner, [LEDGER, CASHFLOW, ACCUMULATION, RECORD])
    record, cash, events = read_version(repo, owner, *RECORD, None), read_version(repo, owner, *CASHFLOW, None), _events(repo, owner)
    terms = LoopTerms.model_validate(record.payload) if record else LoopTerms()
    out = closed_loop(terms, cashflow=(cash.payload.get("months") or {}) if cash else {},
                      deposits=[(e.effective_at, Decimal(e.amount)) for e in events if e.type == "deposit"],
                      withdrawals=[{"id": e.event_id, "on": e.effective_at, "amount": Decimal(e.amount)} for e in events if e.type == "withdrawal"],
                      bought=[(b.on, Decimal(b.amount)) for b in read_data(repo, owner)[0].buys],
                      first_month=f"{min(e.effective_at for e in events):%Y-%m}" if events else None, today=now(request).astimezone(VN).date())
    return {"version": record.version if record else 0, "share": terms.model_dump(mode="json")["share"], **out}


@router.get("/closed-loop")
def get_closed_loop(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/closed-loop")
def put_closed_loop(request: Request, body: LoopRequest):
    """A reason for a withdrawal no longer in the ledger is dropped."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        known = {e.event_id for e in _events(repo, owner) if e.type == "withdrawal"}
        payload = LoopTerms(share=body.share, reasons={k: v for k, v in body.reasons.items() if k in known}).model_dump(mode="json")
        repo.write(owner, *RECORD, payload, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
