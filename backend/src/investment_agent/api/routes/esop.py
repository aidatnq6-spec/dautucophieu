"""Sổ ESOP nhập tay on the ticker profile (owner, 13/12/2026): the owner's ESOP issues (`settings/esop_<MÃ>`) and each year's cost against
the stored profit. A market price left out is VNDirect's unadjusted close of the issue day, looked up when saved; a day without a session
is refused, never filled from a nearby day. Public company figures, kept in the owner's store and never sent anywhere."""

from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.esop import MAX_ENTRIES, EsopError, validate_entries, yearly
from investment_agent.domain.models import ContractModel
from investment_agent.market.esop_news import esop_hints, stored_esop_news
from investment_agent.market.providers import vndirect_market
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.records import read_version
from investment_agent.valuation.sources import merged_fundamentals

from ..auth import require_owner
from .common import WRITE_ERRORS, error, unavailable, write_error

router = APIRouter(prefix="/internal/esop")
FETCHED = "VNDirect, giá đóng cửa chưa điều chỉnh"
BY_HAND = "Nhập tay"


class SaveRequest(ContractModel):
    entries: list[dict] = Field(max_length=MAX_ENTRIES)
    expected_version: int = Field(ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def record_id(symbol: str) -> str:
    return f"esop_{symbol}"


def _watched(request: Request, symbol: str) -> str | None:
    data_dir = request.app.state.data_dir
    symbol = symbol.upper()
    return symbol if data_dir is not None and symbol in load_watchlist(Path(data_dir)).symbols else None


def profits(data_dir: Path, symbol: str) -> dict[str, Decimal]:
    """Profit after tax by year from the stored annual figures, as Chất lượng báo cáo reads them."""
    annual = (merged_fundamentals(Path(data_dir), symbol)[0] or {}).get("annual") or {}
    return {y: Decimal(row["profit"]) for y, row in annual.items() if row.get("profit") is not None}


def _view(request: Request, record, symbol: str) -> dict:
    """The book, each year against the profit, and VNDirect's ESOP news with the years that have a result report but no issue entered."""
    entries = (record.payload if record else {}).get("entries", [])
    stored = stored_esop_news(request.app.state.data_dir, symbol) or {}
    news = stored.get("tin") or []
    return {"symbol": symbol, "version": record.version if record else 0, "entries": entries,
            "years": yearly(entries, profits(request.app.state.data_dir, symbol)),
            "news": {"lay_luc": stored.get("lay_luc"), "tin": news}, "hints": esop_hints(news, entries)}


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


@router.put("/{symbol}")
def save_book(symbol: str, request: Request, body: SaveRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if not (sym := _watched(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    try:
        entries = validate_entries(body.entries)
    except EsopError as exc:
        return error(422, exc.code, exc.message)
    for e in entries:
        if e["market_price"] is not None:
            e["market_source"] = e["market_source"] or BY_HAND
            continue
        try:
            close = vndirect_market.unadjusted_close(sym, e["date"])
        except Exception:  # network or answer shape: ask for the price by hand rather than guess
            return error(503, "price_unavailable", "Không lấy được giá VNDirect lúc này; thử lại hoặc nhập thị giá tay.")
        if close is None:
            return error(422, "no_session", f"VNDirect không có phiên giao dịch ngày {e['date']} của {sym}; kiểm tra ngày hoặc nhập thị giá tay.")
        e["market_price"], e["market_source"] = str(close), FETCHED
    if repo is None:
        return unavailable()
    try:
        repo.write(owner, "settings", record_id(sym), {"symbol": sym, "entries": entries}, expected_version=body.expected_version,
                   request_id=body.request_id)
        return _view(request, read_version(repo, owner, "settings", record_id(sym), None), sym)
    except WRITE_ERRORS as exc:
        return write_error(exc)
