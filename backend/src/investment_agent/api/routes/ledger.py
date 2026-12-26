import base64
import binascii

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.ledger import LedgerError, LedgerEvent, parse_events, replay
from investment_agent.domain.ledger_import import plan_import
from investment_agent.domain.models import ContractModel
from investment_agent.domain.reconciliation import Amendment, Change
from investment_agent.domain.tcbs_statement import StatementFileError, parse_tcbs_xlsx
from investment_agent.domain.trade_behaviour import merge_files, trade_behaviour
from investment_agent.services.records import LedgerBook
from investment_agent.repositories.personal import InvalidRecord, RepositoryUnavailable, VersionConflict

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, read_current, read_version, unavailable, write_error

router = APIRouter(prefix="/internal/ledger")
# One aggregate record: its version covers the whole ledger, so order and inventory
# rules are checked against exactly the events the CAS write replaces.
COLLECTION, RECORD = "ledger_events", "main"


class _Mutation(ContractModel):
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


class AppendRequest(_Mutation):
    event: LedgerEvent


class AmendRequest(_Mutation):
    amendment: Amendment


class RemoveHoldingRequest(_Mutation):
    security_id: str = Field(min_length=1, max_length=64)


class TcbsImportRequest(_Mutation):
    content_base64: str = Field(min_length=1, max_length=1_000_000)
    commit: bool = False


class BehaviourFile(ContractModel):
    name: str = Field(min_length=1, max_length=120)
    content_base64: str = Field(min_length=1, max_length=1_000_000)


class BehaviourRequest(ContractModel):
    files: tuple[BehaviourFile, ...] = Field(min_length=1, max_length=12)


def _view(version, book, *, stale=False):
    amended = book.effective()
    return {"version": version, "events": [e.model_dump(mode="json") for e in amended.events],
            "original_events": [e.model_dump(mode="json") for e in book.events],
            "audit": [a.model_dump(mode="json") for a in amended.audit],
            "changes": [c.model_dump(mode="json") for c in book.changes],
            "state": replay(list(amended.events)).model_dump(mode="json"), "stale": stale}


def _rejected(exc: LedgerError):
    return error(422, f"ledger_{exc.code}", "Thay đổi mâu thuẫn với sổ hiện tại (số lượng, tiền, thứ tự, trùng mã hoặc sửa đổi không hợp lệ).")


def _mutate(request: Request, body: _Mutation, change):
    """change(book) mutates the book and returns the affected_from date."""
    owner = require_owner(request)
    repo = request.app.state.personal_repository
    if repo is None:
        return unavailable()
    # Build on the exact version the client saw: a retry then reproduces the original
    # payload and the repository returns the committed revision instead of applying twice.
    try:
        head = read_version(repo, owner, COLLECTION, RECORD, None)
        base = read_version(repo, owner, COLLECTION, RECORD, body.expected_version) if body.expected_version else None
    except RepositoryUnavailable:
        return unavailable()
    current = head.version if head else 0
    if body.expected_version > current or (body.expected_version and base is None):
        return write_error(VersionConflict())
    book = LedgerBook(base)
    try:
        affected_from = change(book)
        book.changes.append(Change(ledger_version=body.expected_version + 1, affected_from=affected_from))
        if body.expected_version == current:
            replay(list(book.effective().events))
    except LedgerError as exc:
        if body.expected_version == current:
            return _rejected(exc)
        return write_error(VersionConflict())
    # Behind the head: only an identical retry succeeds; anything else is a VersionConflict in the repository.
    try:
        saved = repo.write(owner, COLLECTION, RECORD, book.payload(), expected_version=body.expected_version, request_id=body.request_id)
    except InvalidRecord:
        return error(422, "ledger_too_large", "Sổ vượt giới hạn lưu một bản ghi; cần tách kỳ sổ.")
    except WRITE_ERRORS as exc:
        return write_error(exc)
    return _view(saved.version, LedgerBook(saved))


@router.get("")
def current(request: Request):
    owner = require_owner(request)
    repo = request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        record, stale = read_current(repo, owner, COLLECTION, RECORD)
    except RepositoryUnavailable:
        return unavailable()
    return _view(record.version if record else 0, LedgerBook(record), stale=stale)


@router.post("/events")
def append(request: Request, body: AppendRequest):
    def change(book):
        book.events.append(body.event)
        return body.event.effective_at
    return _mutate(request, body, change)


@router.post("/trade-behaviour")
def post_trade_behaviour(request: Request, body: BehaviourRequest):
    """Soi hành vi giao dịch: figures by year from TCInvest order histories. The files are read for this answer and not kept; the ledger is not touched."""
    require_owner(request)
    parsed, problems = [], []
    for f in body.files:
        try:
            orders, bad = parse_tcbs_xlsx(base64.b64decode(f.content_base64, validate=True), today=now(request).date())
        except (StatementFileError, binascii.Error, ValueError) as exc:
            return error(422, "invalid_file", f"{f.name}: {exc if isinstance(exc, StatementFileError) else 'Không đọc được file.'}")
        parsed.append(orders)
        problems += [{"file": f.name, **p} for p in bad]
    merged, duplicates = merge_files(parsed)
    return {**trade_behaviour(merged), "duplicates": duplicates, "problems": problems}


@router.post("/import-tcbs")
def import_tcbs(request: Request, body: TcbsImportRequest):
    """A TCInvest order history (.xlsx): with commit false what it would add, line by line; with commit true the new orders, all or none."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        orders, problems = parse_tcbs_xlsx(base64.b64decode(body.content_base64, validate=True), today=now(request).date())
    except (StatementFileError, binascii.Error, ValueError) as exc:
        return error(422, "invalid_file", str(exc) if isinstance(exc, StatementFileError) else "Không đọc được file.")
    if body.commit:
        def change(book):
            plan = plan_import(book.events, list(book.effective().events), orders)
            if plan["blocked"]:
                raise LedgerError(plan["blocked"]["code"])
            if not plan["events"]:
                raise LedgerError("nothing_to_import")
            added = parse_events(plan["events"])
            book.events.extend(added)
            return min(e.effective_at for e in added)
        return _mutate(request, body, change)
    try:
        record, _ = read_current(repo, owner, COLLECTION, RECORD)
    except RepositoryUnavailable:
        return unavailable()
    book = LedgerBook(record)
    plan = plan_import(book.events, list(book.effective().events), orders)
    return {"version": record.version if record else 0, "rows": plan["rows"], "counts": plan["counts"], "blocked": plan["blocked"], "problems": problems}


def _removal(events, security: str, request_id: str) -> list[Amendment]:
    """Cancels every line of one security (dividend receipts name only their entitlement) and takes it out of the opening balance.
    The ids come from the request, so the same request sent again builds the same amendments."""
    actions = {e.action_id for e in events if getattr(e, "security_id", None) == security and getattr(e, "action_id", None)}
    out = []
    for e in events:
        common = {"amendment_id": f"rm-{request_id[:40]}-{len(out)}", "target_event_id": e.event_id, "reason": "Chủ sở hữu xóa cổ phiếu khỏi sổ"}
        if e.type == "opening_balance" and any(p.security_id == security for p in e.positions):
            rest = tuple(p for p in e.positions if p.security_id != security)
            out.append(Amendment(action="replace", replacement=e.model_copy(update={"positions": rest}), **common))
        elif getattr(e, "security_id", None) == security or getattr(e, "action_id", None) in actions:
            out.append(Amendment(action="cancel", **common))
    return out


@router.post("/holdings/remove")
def remove_holding(request: Request, body: RemoveHoldingRequest):
    """Xóa on Cổ phiếu đang nắm giữ: all of the security's lines or none; each cancelled line can be restored in Sổ giao dịch."""
    def change(book):
        amendments = _removal(book.effective().events, body.security_id, body.request_id)
        if not amendments:
            raise LedgerError("unknown_security")
        book.amendments.extend(amendments)
        return min(a.affected_from for a in book.effective().audit[-len(amendments):])
    return _mutate(request, body, change)


@router.post("/amendments")
def amend(request: Request, body: AmendRequest):
    def change(book):
        book.amendments.append(body.amendment)
        return book.effective().audit[-1].affected_from
    return _mutate(request, body, change)
