"""Sổ rủi ro TARA on Vĩ mô (spec 2026-12-26 quản trị rủi ro danh mục)."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel
from investment_agent.domain.risk_book import MAX_RISKS, RiskInput, saved
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.risk_book import RECORD, read_lights, read_risks, risk_book_view

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class Change(ContractModel):
    """One risk marked (or marked again as it stands), or one taken off by its id."""
    risk: RiskInput | None = None
    remove: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")] | None = None
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


@router.get("/risk-book")
def get_book(request: Request):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    today = now(request).astimezone(VN).date()
    try:
        return risk_book_view(repo, owner, lights=read_lights(data_dir, today), today=today)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/risk-book")
def put_risk(request: Request, body: Change):
    owner, repo, data_dir = require_owner(request), request.app.state.personal_repository, request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    if (body.risk is None) == (body.remove is None):
        return error(422, "invalid_change", "Mỗi lần chỉ lưu hoặc xóa một rủi ro.")
    today = now(request).astimezone(VN).date()
    try:
        risks, _ = read_risks(repo, owner)
        lights = read_lights(data_dir, today)
        if body.remove:
            risks = [r for r in risks if r.id != body.remove]
        else:
            before = next((r for r in risks if r.id == body.risk.id), None)
            if before is None and len(risks) >= MAX_RISKS:
                return error(422, "too_many", f"Sổ giữ tối đa {MAX_RISKS} rủi ro.")
            row = saved(body.risk, before, lights=lights, today=today)
            risks = [row if r.id == row.id else r for r in risks] if before else [*risks, row]
        repo.write(owner, *RECORD, {"risks": [r.model_dump(mode="json") for r in risks]}, expected_version=body.expected_version, request_id=body.request_id)
        return risk_book_view(repo, owner, lights=lights, today=today)
    except WRITE_ERRORS as exc:
        return write_error(exc)
