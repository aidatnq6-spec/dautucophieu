"""Sổ dự báo on Nhật ký: the owner's list of forecasts (`settings/forecasts`), each settled by stored public figures when it is read."""

import hashlib
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.forecast_book import MAX_FORECASTS, Forecast
from investment_agent.domain.models import ContractModel
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.forecast_book import RECORD, book_view, points_of
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
REQUEST_ID = r"^[A-Za-z0-9_-]{1,128}$"


class AddRequest(ContractModel):
    forecast: Forecast
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=REQUEST_ID)


class RemoveRequest(ContractModel):
    id: str = Field(pattern=r"^[a-f0-9]{16}$")
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=REQUEST_ID)


def _stored(repo, owner) -> tuple[list[dict], int]:
    record = read_version(repo, owner, *RECORD, None)
    return (list(record.payload.get("entries", [])), record.version) if record else ([], 0)


def _view(request: Request, repo, owner) -> dict:
    entries, version = _stored(repo, owner)
    return {"version": version, **book_view(Path(request.app.state.data_dir), entries)}


def _ready(request: Request):
    return None if request.app.state.data_dir is None else request.app.state.personal_repository


@router.get("/journal/forecasts")
def get_forecasts(request: Request):
    owner, repo = require_owner(request), _ready(request)
    if repo is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.post("/journal/forecasts")
def add_forecast(request: Request, body: AddRequest):
    owner, repo = require_owner(request), _ready(request)
    if repo is None:
        return unavailable()
    today, f = now(request).astimezone(VN).date(), body.forecast
    if f.made_on > today or f.due <= today:
        return error(422, "invalid_dates", "Ngày dự báo không được sau hôm nay, và ngày chấm phải sau hôm nay.")
    if not points_of(Path(request.app.state.data_dir), f.metric):
        return error(422, "no_figures", "Kho chưa có số của chỉ số hoặc mã này nên không chấm được.")
    try:
        entries, _ = _stored(repo, owner)
        entry = {"id": hashlib.sha256(body.request_id.encode()).hexdigest()[:16], "entered_on": today.isoformat(), "forecast": f.model_dump(mode="json")}
        if all(e["id"] != entry["id"] for e in entries):  # the same request sent twice adds one
            if len(entries) >= MAX_FORECASTS:
                return error(422, "too_many", f"Sổ dự báo tối đa {MAX_FORECASTS} dự báo; hãy xóa bớt.")
            repo.write(owner, *RECORD, {"entries": [*entries, entry]}, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)


@router.post("/journal/forecasts/remove")
def remove_forecast(request: Request, body: RemoveRequest):
    owner, repo = require_owner(request), _ready(request)
    if repo is None:
        return unavailable()
    try:
        entries, _ = _stored(repo, owner)
        kept = [e for e in entries if e["id"] != body.id]
        if len(kept) != len(entries):
            repo.write(owner, *RECORD, {"entries": kept}, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
