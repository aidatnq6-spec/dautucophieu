"""Tháp tài sản theo chu kỳ on Hồ sơ & rủi ro: the owner's mix for each phase of rates, against the layers held now. Reads Tháp tài sản, never feeds it."""

import hashlib
from datetime import date
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.allocation_reasons import MAX_ENTRIES, MAX_REASON, changes, needs_reason
from investment_agent.domain.cycle_targets import CycleTargets, compare_mix
from investment_agent.domain.models import ContractModel
from investment_agent.domain.rate_cycle import US, VIETNAM, rate_cycle
from investment_agent.market.leading import MacroStore
from investment_agent.repositories.personal import RepositoryUnavailable, VersionConflict
from investment_agent.services.allocation_reasons import RECORD as REASONS, figures_now, read_reasons, reasons_view
from investment_agent.services.deposit_book import book_quotes
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
RECORD = ("settings", "cycle_targets")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class ReviewRequest(ContractModel):
    id: str = Field(pattern=r"^[a-f0-9]{16}$")
    holds: bool = Field(strict=True)
    note: str = Field(default="", max_length=MAX_REASON)
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


class TargetsRequest(CycleTargets):
    reason: str = Field(default="", max_length=MAX_REASON)
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _today(request: Request) -> date:
    return now(request).astimezone(VN).date()


def _cycle(request: Request) -> dict:
    store = MacroStore(request.app.state.data_dir)
    return rate_cycle({i: [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(i)] for i in (*VIETNAM, *US)}, today=_today(request))


def _view(request: Request, repo, owner) -> dict:
    data_dir, cycle = request.app.state.data_dir, _cycle(request)
    entries, reasons_version = read_reasons(repo, owner)
    stored = read_version(repo, owner, *RECORD, None)
    targets = CycleTargets.model_validate(stored.payload) if stored else CycleTargets()
    budget, _ = budget_view(repo, owner, quotes=book_quotes(data_dir, request.app.state.market))
    pyramid = budget.get("pyramid")
    mix = getattr(targets, cycle["phase"]) if cycle["phase"] else None
    reason = "no_phase" if not cycle["phase"] else (budget["status"] if budget["status"] != "ok" else "no_layers") if pyramid is None else "no_target" if mix is None else None
    return {"version": stored.version if stored else 0, "targets": targets.model_dump(mode="json"), "phase": cycle["phase"], "basis": cycle["basis"], "reason": reason,
            "reasons": reasons_view(entries, data_dir=Path(data_dir), today=_today(request)), "reasons_version": reasons_version,
            "rows": compare_mix(pyramid["layers"], base=Decimal(pyramid["base"]), mix=mix) if reason is None else []}


@router.get("/cycle-targets")
def get_targets(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        return _view(request, repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/cycle-targets")
def put_targets(request: Request, body: TargetsRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    payload = CycleTargets.model_validate(body.model_dump(exclude={"expected_version", "request_id", "reason"})).model_dump(mode="json")
    try:
        stored, (entries, reasons_version) = read_version(repo, owner, *RECORD, None), read_reasons(repo, owner)
        entry_id = hashlib.sha256(body.request_id.encode()).hexdigest()[:16]
        if any(e["id"] == entry_id for e in entries):  # the same request sent twice
            return _view(request, repo, owner)
        if body.expected_version != (stored.version if stored else 0):
            raise VersionConflict("stale")
        changed, reason = changes(stored.payload if stored else {}, payload), body.reason.strip()
        if needs_reason(changed) and not reason:
            return error(422, "reason_needed", "Bạn đang đổi tỷ trọng đã đặt: hãy ghi lý do vĩ mô.")
        if changed and reason:
            if len(entries) >= MAX_ENTRIES:
                return error(422, "too_many", f"Đã lưu tối đa {MAX_ENTRIES} lý do.")
            cycle, (figures, missing) = _cycle(request), figures_now(Path(request.app.state.data_dir))
            entry = {"id": entry_id, "on": _today(request).isoformat(), "reason": reason, "changes": changed, "phase": cycle["phase"], "basis": cycle["basis"],
                     "figures": figures, "missing": missing, "reviews": []}
            repo.write_many(owner, [(*RECORD, payload, body.expected_version), (*REASONS, {"entries": [*entries, entry]}, reasons_version)], request_id=body.request_id)
            return _view(request, repo, owner)
        repo.write(owner, *RECORD, payload, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)


@router.post("/cycle-targets/review")
def review_reason(request: Request, body: ReviewRequest):
    """The owner's answer after six months: does the reason still hold?"""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        entries, _ = read_reasons(repo, owner)
        if all(e["id"] != body.id for e in entries):
            return error(404, "not_found", "Không tìm thấy lý do này.")
        answer = {"on": _today(request).isoformat(), "holds": body.holds, "note": body.note.strip()}
        # one answer a day: the same request sent again, or a second thought, replaces it
        kept = [{**e, "reviews": [*(r for r in e["reviews"] if r["on"] != answer["on"]), answer]} if e["id"] == body.id else e for e in entries]
        repo.write(owner, *REASONS, {"entries": kept}, expected_version=body.expected_version, request_id=body.request_id)
        return _view(request, repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
