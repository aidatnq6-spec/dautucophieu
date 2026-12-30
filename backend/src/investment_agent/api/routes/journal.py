"""Nhật ký đầu tư: reason and emotion behind each decision, the context captured on save, and appended notes (never edits)."""

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.exit_plans import exit_rows
from investment_agent.domain.holding_periods import holding_periods
from investment_agent.domain.journal import JournalEntry
from investment_agent.domain.journal_import import ImportFileError, parse_journal_file
from investment_agent.domain.models import ContractModel
from investment_agent.domain.six_steps import StepsChoice, StepsInput, six_steps
from investment_agent.domain.trade_plan import PlanInput, anchored, plan_view
from investment_agent.domain.view_results import by_strategy, view_result
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.holdings_view import held_from_repo
from investment_agent.services.journal import EntryNotFound, append_entry, append_note, capture_context, change, import_entries, read_journal
from investment_agent.services.price_alerts import read_alerts
from investment_agent.services.records import LedgerBook, portfolio_settings, read_version
from investment_agent.services.theses import read_theses
from investment_agent.services.weekly_brief import VN

from ..auth import require_owner
from .common import WRITE_ERRORS, error, unavailable, write_error
from .common import now as request_now

router = APIRouter(prefix="/internal")
REQUEST_ID = r"^[A-Za-z0-9_-]{1,64}$"


class EntryRequest(ContractModel):
    symbol: str = Field(min_length=2, max_length=10)
    kind: Literal["buy", "sell", "hold", "view"]
    reason: str = Field(default="", max_length=4000)
    emotion: Literal["calm", "excited", "fomo", "anxious", "panic", "regret"] | None = None
    emotion_note: str = Field(default="", max_length=500)
    ledger_event_id: str | None = Field(default=None, max_length=128)
    plan: PlanInput | None = None
    steps: StepsInput | None = None
    request_id: str = Field(pattern=REQUEST_ID)


def _closes(request: Request, symbol: str) -> list:
    data_dir = request.app.state.data_dir
    return (PriceHistoryStore(Path(data_dir)).read(symbol) or {}).get("closes") or [] if data_dir is not None else []


def _index(request: Request) -> dict[str, float]:
    data_dir = request.app.state.data_dir
    return {t.date().isoformat(): float(v) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")} if data_dir is not None else {}


def _choice(steps: StepsInput, closes: list, at) -> StepsChoice:
    """The choice with the signs of this moment, worked out here and not taken from the page."""
    seen = six_steps([(d, float(c)) for d, c in closes if float(c) > 0], at)
    return StepsChoice(**steps.model_dump(), **({"on": seen["on"], "signs": tuple(k for k, v in seen["signs"].items() if v), "unknown": seen["unknown"]} if seen else {}))


class NoteRequest(ContractModel):
    text: str = Field(min_length=1, max_length=2000)
    request_id: str = Field(pattern=REQUEST_ID)


class ImportRequest(ContractModel):
    content: str = Field(min_length=1, max_length=900_000)
    commit: bool = False
    request_id: str = Field(pattern=REQUEST_ID)


@router.post("/journal/import")
def import_journal(request: Request, body: ImportRequest):
    """An older journal file: with commit false what it would add, line by line; with commit true the new lines are saved at once."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        entries, problems = parse_journal_file(body.content, today=request_now(request).date())
        have = {e.entry_id for e in read_journal(repo, owner)[0]}
    except ImportFileError as exc:
        return error(422, "invalid_file", str(exc))
    except RepositoryUnavailable:
        return unavailable()
    fresh = [e for e in entries if e.entry_id not in have]
    if not body.commit:
        return {"rows": [e.model_dump(mode="json") for e in fresh], "new": len(fresh), "duplicates": len(entries) - len(fresh), "problems": problems,
                "imported": 0}
    try:
        added = import_entries(repo, owner, fresh, request_id=body.request_id)
    except WRITE_ERRORS as exc:
        return write_error(exc)
    return {"rows": [], "new": 0, "duplicates": len(entries) - added, "problems": problems, "imported": added}


@router.get("/journal")
def get_journal(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        entries, version = read_journal(repo, owner)
        settings, _ = portfolio_settings(repo, owner)
        held = sorted(held_from_repo(repo, owner))
    except RepositoryUnavailable:
        return unavailable()
    market, rows, prices = request.app.state.market, [], {}
    index = _index(request) if any(e.steps for e in entries) else {}
    results = {e.entry_id: view_result(e.steps.on, [(d, float(v)) for d, v in _closes(request, e.symbol) if float(v) > 0], index) for e in entries if e.steps}
    for e in reversed(entries):
        if e.symbol not in prices:  # one price per ticker: hundreds of entries share a few dozen tickers
            point = market.price(e.symbol)
            prices[e.symbol] = point.price if point is not None else None
        current = prices[e.symbol]
        rows.append({**e.model_dump(mode="json"), "current_price": str(current) if current is not None else None,
                     "change": change(e.context.get("price"), current),
                     "plan_view": plan_view(e.plan, _closes(request, e.symbol)) if e.plan else None, "view_result": results.get(e.entry_id)})
    return {"views": by_strategy([(e.steps.strategy, results[e.entry_id]) for e in entries if e.steps]), "version": version, "threshold": str(settings.journal_review_threshold), "held": held, "entries": rows}


@router.get("/journal/exits")
def get_exits(request: Request):
    """Cách xử lý khi sai: for each ticker held, the stop kept with its buy, its thesis' conditions and the alerts under the price."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        periods = holding_periods(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events)
        return {"rows": exit_rows(periods, read_journal(repo, owner)[0], read_theses(repo, owner)[0], read_alerts(repo, owner)[0], lambda s: _closes(request, s))}
    except RepositoryUnavailable:
        return unavailable()


@router.post("/journal")
def post_entry(request: Request, body: EntryRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    symbol, today = body.symbol.strip().upper(), request_now(request).date()
    if body.plan is not None and body.kind != "buy":
        return error(422, "invalid_plan", "Chỉ lệnh mua mới có kế hoạch dừng lỗ.")
    if (body.steps is not None) != (body.kind == "view"):
        return error(422, "invalid_steps", "Mục Nhận định cần khung thời gian và chiến lược; các loại mục khác thì không có.")
    try:
        context = capture_context(symbol, market=request.app.state.market, data_dir=request.app.state.data_dir, repo=repo, owner=owner, today=today)
        entry = JournalEntry(entry_id=body.request_id, symbol=symbol, kind=body.kind, created_on=today, reason=body.reason.strip(),
                             emotion=body.emotion, emotion_note=body.emotion_note.strip(), context=context, ledger_event_id=body.ledger_event_id,
                             plan=anchored(body.plan, _closes(request, symbol)) if body.plan else None,
                             steps=_choice(body.steps, _closes(request, symbol), request_now(request).astimezone(VN)) if body.steps else None)
    except ValueError:
        return error(422, "invalid_entry", "Mã hoặc nội dung nhật ký không hợp lệ.")
    except RepositoryUnavailable:
        return unavailable()
    try:
        saved = append_entry(repo, owner, entry, request_id=body.request_id)
    except WRITE_ERRORS as exc:
        return write_error(exc)
    return saved.model_dump(mode="json")


@router.post("/journal/{entry_id}/notes")
def post_note(request: Request, entry_id: str, body: NoteRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        saved = append_note(repo, owner, entry_id, text=body.text.strip(), on=request_now(request).date(), request_id=body.request_id)
    except EntryNotFound:
        return error(404, "entry_not_found", "Không tìm thấy mục nhật ký.")
    except WRITE_ERRORS as exc:
        return write_error(exc)
    return saved.model_dump(mode="json")
