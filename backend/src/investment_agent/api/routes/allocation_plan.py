"""Kịch bản phân bổ (My Portfolio buổi 2): one read for the page, and the owner's three records (lời và lỗ từng lớp, tỷ lệ giải ngân, phiếu quý)."""

import hashlib
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.deploy_scenario import DeployPlan
from investment_agent.domain.mix_outlook import Outlook
from investment_agent.domain.models import ContractModel
from investment_agent.domain.quarter_review import MAX_NOTES, quarter_of
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.allocation_plan import DEPLOY, NOTES, OUTLOOK, allocation_view
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
Version = Annotated[int, Field(strict=True, ge=0)]
RequestId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


class OutlookRequest(Outlook):
    expected_version: Version
    request_id: RequestId


class DeployRequest(DeployPlan):
    expected_version: Version
    request_id: RequestId


class NoteRequest(ContractModel):
    reason: str = Field(min_length=1, max_length=1000)
    expected_version: Version
    request_id: RequestId


def _view(request: Request, repo, owner) -> dict:
    data_dir = request.app.state.data_dir
    return allocation_view(repo, owner, data_dir=data_dir, quotes=book_quotes(data_dir, request.app.state.market), today=now(request).astimezone(VN).date())


def _save(request: Request, body, key, payload):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        made = payload(repo, owner)
        if not isinstance(made, dict):
            return made
        repo.write(owner, *key, made, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)


@router.get("/allocation-plan")
def get_plan(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/allocation-plan/outlook")
def put_outlook(request: Request, body: OutlookRequest):
    return _save(request, body, OUTLOOK, lambda repo, owner: Outlook.model_validate(body.model_dump(exclude={"expected_version", "request_id"})).model_dump(mode="json"))


@router.put("/allocation-plan/deploy")
def put_deploy(request: Request, body: DeployRequest):
    return _save(request, body, DEPLOY, lambda repo, owner: body.model_dump(exclude={"expected_version", "request_id"}))


@router.post("/allocation-plan/quarter")
def post_note(request: Request, body: NoteRequest):
    """Kept as it is this quarter, with why and that day's figures; a second note in the quarter replaces the first."""
    def payload(repo, owner):
        reason = body.reason.strip()
        if not reason:
            return error(422, "reason_needed", "Ghi vì sao bạn giữ tỷ trọng quý này.")
        stored = read_version(repo, owner, *NOTES, None)
        today, view = now(request).astimezone(VN).date(), _view(request, repo, owner)
        quarter, cell = quarter_of(today), view["deploy"]["now"]
        kept = [e for e in (stored.payload.get("entries", []) if stored else []) if e["quarter"] != quarter]
        if len(kept) >= MAX_NOTES:
            return error(422, "too_many", f"Đã lưu tối đa {MAX_NOTES} phiếu.")
        return {"entries": [*kept, {"id": hashlib.sha256(body.request_id.encode()).hexdigest()[:16], "quarter": quarter, "on": today.isoformat(), "reason": reason,
                                    "bond": view["quarter"]["bond"], "cell": cell["cell"] if cell else None,
                                    "off": {r["id"]: format(Decimal(r["share"]) - Decimal(r["target"]), "f") for r in view["quarter"]["rows"] if r["share"] and r["target"]}}]}
    return _save(request, body, NOTES, payload)
