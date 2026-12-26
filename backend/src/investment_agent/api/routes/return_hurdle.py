"""Từng mã so với gửi tiết kiệm on Danh mục & Giao dịch (spec 2026-12-26 WI buổi 3); the owner's premium is `settings/return_hurdle`."""

from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.return_hurdle import HurdleTerms, return_hurdle
from investment_agent.market.leading import MacroStore
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.overview import compose_overview
from investment_agent.services.records import LedgerBook, read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, now, unavailable, write_error

router = APIRouter(prefix="/internal")
RECORD = ("settings", "return_hurdle")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class HurdleRequest(HurdleTerms):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _view(request: Request, repo, owner) -> dict:
    record, data_dir = read_version(repo, owner, *RECORD, None), request.app.state.data_dir
    terms = HurdleTerms.model_validate(record.payload) if record else HurdleTerms()
    events = list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events)
    holdings = compose_overview(repo, owner, request.app.state.market, now(request))["holdings"]
    latest = (MacroStore(data_dir).read("deposit_12m") or [None])[-1] if data_dir is not None else None
    out = return_hurdle(events, values={h["security_id"]: None if h["market_value"] is None else Decimal(h["market_value"]) for h in holdings},
                        rate=Decimal(latest["value"]) if latest else None, premium=terms.premium, today=now(request).astimezone(VN).date())
    return {"version": record.version if record else 0, "premium": terms.model_dump(mode="json")["premium"], "rate": latest["value"] if latest else None,
            "rate_date": latest["date"] if latest else None, **out}


@router.get("/return-hurdle")
def get_return_hurdle(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/return-hurdle")
def put_return_hurdle(request: Request, body: HurdleRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        repo.write(owner, *RECORD, HurdleTerms(premium=body.premium).model_dump(mode="json"), expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
