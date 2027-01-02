"""Telegram settings and owner-initiated sending. The bot token lives in the server
environment only: it is never accepted, stored or returned here."""

from uuid import uuid4
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel
from investment_agent.jobs.publication import get_report
from investment_agent.notifications.outbox import NotificationSettings, deliver
from investment_agent.notifications.render import render_report, split_message
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services import telegram_pairing, telegram_questions
from investment_agent.services.records import NOTIFICATIONS, notification_settings

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, read_version, unavailable, write_error

router = APIRouter(prefix="/internal/notifications")
COLLECTION, RECORD = NOTIFICATIONS
current_settings = notification_settings


class SettingsRequest(ContractModel):
    settings: NotificationSettings
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


class ReportRequest(ContractModel):
    report_id: str = Field(pattern=r"^[a-f0-9]{32}$")


class SendRequest(ReportRequest):
    confirm: bool


class ResolveRequest(ReportRequest):
    part: int = Field(strict=True, ge=0)
    outcome: Literal["received", "not_received"]


class QuestionRequest(ContractModel):
    id: str = Field(pattern=r"^[a-f0-9]{12}$")


class TeachRequest(QuestionRequest):
    kind: str = Field(pattern=f"^({'|'.join(telegram_questions.LABELS)})$")


def _deps(request):
    owner = require_owner(request)
    return owner, request.app.state.personal_repository, request.app.state


@router.get("/settings")
def get_settings(request: Request):
    owner, repo, state = _deps(request)
    if repo is None:
        return unavailable()
    try:
        settings, version = current_settings(repo, owner)
    except RepositoryUnavailable:
        return unavailable()
    return {"version": version, "settings": settings.model_dump(mode="json"), "bot_token_configured": state.telegram is not None}


@router.put("/settings")
def put_settings(request: Request, body: SettingsRequest):
    owner, repo, _ = _deps(request)
    if repo is None:
        return unavailable()
    try:
        record = repo.write(owner, COLLECTION, RECORD, body.settings.model_dump(mode="json"), expected_version=body.expected_version,
                            request_id=body.request_id)
    except WRITE_ERRORS as exc:
        return write_error(exc)
    return {"version": record.version, "settings": record.payload}


def _chat(request: Request) -> dict:
    return {**telegram_pairing.status(request.app.state.data_dir, now=now(request)), "bot_token_configured": request.app.state.telegram is not None}


@router.get("/chat")
def chat_status(request: Request):
    """Hỏi đáp qua Telegram: whether an account is paired and the listener runs; never which account."""
    require_owner(request)
    return unavailable() if request.app.state.data_dir is None else _chat(request)


@router.post("/chat/code")
def chat_code(request: Request):
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    if request.app.state.telegram is None:
        return error(503, "telegram_not_configured", "Chưa cấu hình Bot Token phía máy chủ.")
    code = telegram_pairing.new_code(request.app.state.data_dir, now=now(request))
    return {**_chat(request), "code": code}


@router.post("/chat/unpair")
def chat_unpair(request: Request):
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    telegram_pairing.unpair(request.app.state.data_dir)
    return _chat(request)


@router.get("/chat/questions")
def chat_questions(request: Request):
    """Câu bot chưa hiểu: what waits to be taught and what was taught."""
    require_owner(request)
    return unavailable() if request.app.state.data_dir is None else telegram_questions.view(request.app.state.data_dir)


def _changed(request: Request, change, *args):
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return telegram_questions.view(data_dir) if change(data_dir, *args) else error(404, "question_missing", "Câu này không còn trong danh sách; tải lại trang.")


@router.post("/chat/questions/teach")
def teach_question(request: Request, body: TeachRequest):
    return _changed(request, telegram_questions.teach, body.id, body.kind)


@router.post("/chat/questions/drop")
def drop_question(request: Request, body: QuestionRequest):
    return _changed(request, telegram_questions.drop, body.id)


@router.post("/chat/questions/forget")
def forget_question(request: Request, body: QuestionRequest):
    return _changed(request, telegram_questions.forget, body.id)


def _report(repo, owner, report_id):
    return get_report(repo, owner, report_id)


def _market(request: Request, report: dict) -> dict | None:
    """The brief's public market snapshot with local ordering; None when there is none (old reports keep their old text)."""
    from investment_agent.brief.view import market_for_session

    from .watchlist import held_tickers
    try:
        held = held_tickers(request)
    except RepositoryUnavailable:
        held = set()
    return market_for_session(request.app.state.data_dir, held)(report.get("session_date"))


@router.post("/preview")
def preview(request: Request, body: ReportRequest):
    owner, repo, _ = _deps(request)
    if repo is None:
        return unavailable()
    report = _report(repo, owner, body.report_id)
    if report is None:
        return error(404, "report_missing", "Không tìm thấy bản tin.")
    return {"parts": split_message(render_report(report, _market(request, report))), "status": report["status"]}


@router.post("/test-send")
def test_send(request: Request, body: SendRequest):
    """Real send to the configured group, only on an explicit owner action."""
    owner, repo, state = _deps(request)
    if state.telegram is None or state.deliveries is None:
        return error(503, "telegram_not_configured", "Chưa cấu hình Bot Token phía máy chủ.")
    if repo is None:
        return unavailable()
    if not body.confirm:
        return error(422, "confirmation_required", "Cần xác nhận gửi thật tới nhóm đã cấu hình.")
    settings, _ = current_settings(repo, owner)
    report = _report(repo, owner, body.report_id)
    if report is None:
        return error(404, "report_missing", "Không tìm thấy bản tin.")
    rows = state.deliveries.parts(report["report_id"], settings.chat_id or "", report.get("report_version", "1")) if settings.chat_id else []
    copy = bool(rows) and all(r.status == "sent" for r in rows)
    if copy:
        # Already delivered: send a fresh copy under its own delivery key, leaving the report's delivery record as it is.
        report = {**report, "report_version": f"test-{uuid4().hex[:12]}"}
    result = deliver(report, settings, state.telegram, state.deliveries, _market(request, report),
                     keyboard=telegram_pairing.ask_buttons(state.data_dir) if state.data_dir else None)
    return {"status": result.status, "parts_sent": result.parts_sent, "parts_total": result.parts_total, "copy": copy}


@router.get("/deliveries/{report_id}")
def deliveries(request: Request, report_id: str):
    owner, repo, state = _deps(request)
    if state.deliveries is None or repo is None:
        return unavailable()
    settings, _ = current_settings(repo, owner)
    report = _report(repo, owner, report_id) if len(report_id) == 32 else None
    version = report.get("report_version", "1") if report else "1"
    parts = state.deliveries.parts(report_id, settings.chat_id, version) if settings.chat_id else []
    return {"parts": [{"index": p.index, "count": p.count, "status": p.status, "message_id": p.message_id} for p in parts]}


@router.post("/resolve")
def resolve(request: Request, body: ResolveRequest):
    owner, repo, state = _deps(request)
    if state.deliveries is None or repo is None:
        return unavailable()
    settings, _ = current_settings(repo, owner)
    report = _report(repo, owner, body.report_id)
    if report is None or not settings.chat_id:
        return error(404, "report_missing", "Không tìm thấy bản tin hoặc nhóm nhận.")
    state.deliveries.resolve_unknown(body.report_id, settings.chat_id, body.part, outcome=body.outcome, version=report.get("report_version", "1"))
    return {"status": "resolved"}
