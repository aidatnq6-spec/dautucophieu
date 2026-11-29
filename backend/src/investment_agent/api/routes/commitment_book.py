"""Sổ cam kết và nợ tiềm tàng on the ticker profile (owner, 29/11/2026): the owner's copy of each year's indirect notes
(`settings/commitment_book_<MÃ>`), with what follows from those figures alone. Public company figures; kept in the owner's store."""

import re
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.commitment_book import CommitmentError, review, validate_year
from investment_agent.domain.models import ContractModel
from investment_agent.market.statements import StatementStore
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, error, unavailable, write_error

router = APIRouter(prefix="/internal/commitment-book")
YEAR = re.compile(r"^20\d{2}$")
BILLION = Decimal(1_000_000_000)


class SaveRequest(ContractModel):
    source: str = Field(max_length=400)
    fields: dict[str, str | None] = Field(max_length=20)
    contingent: list[dict] = Field(max_length=10)
    expected_version: int = Field(ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


class DeleteRequest(ContractModel):
    expected_version: int = Field(ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def record_id(symbol: str) -> str:
    return f"commitment_book_{symbol}"


def _watched(request: Request, symbol: str) -> str | None:
    data_dir = request.app.state.data_dir
    symbol = symbol.upper()
    return symbol if data_dir is not None and symbol in load_watchlist(Path(data_dir)).symbols else None


def _revenue(request: Request, symbol: str) -> dict[str, str]:
    """Net revenue by year in tỷ đồng, from VNDirect's statements stored for the ticker."""
    record = StatementStore(Path(request.app.state.data_dir) / "statements").read(symbol) or {}
    return {y: format((Decimal(f["revenue"]) / BILLION).normalize(), "f") for y, f in (record.get("years") or {}).items() if f.get("revenue")}


def _view(request: Request, record, symbol: str) -> dict:
    return {"symbol": symbol, "version": record.version if record else 0,
            **review((record.payload if record else {}).get("years", {}), revenue=_revenue(request, symbol))}


@router.get("/{symbol}")
def get_book(symbol: str, request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if not (sym := _watched(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    if repo is None:
        return unavailable()
    try:
        return _view(request, read_version(repo, owner, "settings", record_id(sym), None), sym)
    except RepositoryUnavailable:
        return unavailable()


def _change(request: Request, symbol: str, expected_version: int, request_id: str, edit):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        record = read_version(repo, owner, "settings", record_id(symbol), None)
        data = edit(dict(record.payload) if record else {"symbol": symbol, "years": {}})
        repo.write(owner, "settings", record_id(symbol), data, expected_version=expected_version, request_id=request_id)
        return _view(request, read_version(repo, owner, "settings", record_id(symbol), None), symbol)
    except WRITE_ERRORS as exc:
        return write_error(exc)


@router.put("/{symbol}/{year}")
def save_year(symbol: str, year: str, request: Request, body: SaveRequest):
    if not (sym := _watched(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    if not YEAR.fullmatch(year):
        return error(422, "invalid_year", "Năm theo dạng 2021.")
    try:
        entry = validate_year(body.source, body.fields, body.contingent)
    except CommitmentError as exc:
        return error(422, exc.code, exc.message)
    return _change(request, sym, body.expected_version, body.request_id, lambda data: {**data, "years": {**data["years"], year: entry}})


@router.post("/{symbol}/{year}/delete")
def delete_year(symbol: str, year: str, request: Request, body: DeleteRequest):
    if not (sym := _watched(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    return _change(request, sym, body.expected_version, body.request_id,
                   lambda data: {**data, "years": {k: v for k, v in data["years"].items() if k != year}})


@router.get("/{symbol}/proposals")
def lease_schedule_proposals(symbol: str, request: Request):
    """Đọc giúp bảng kỳ hạn tiền thuê (29/11/2026): the lease schedules of the stored statements' commitment notes that add up to their
    total, for the owner to check and save; read on this machine, nothing sent anywhere."""
    from investment_agent.market.filings import FilingStore
    from investment_agent.market.lease_proposal import lease_proposals
    require_owner(request)
    if not (sym := _watched(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    return {"symbol": sym, "documents": lease_proposals(FilingStore(Path(request.app.state.data_dir) / "filings").records(sym))}
