"""Chấm điểm 5 áp lực cạnh tranh on the ticker profile (owner, 14/12/2026): one sheet per ICB level-4 industry (`settings/five_forces_<ICB>`),
shared by the watched tickers of that industry. The industry comes from the stored HOSE listing (VNDirect). The owner's own opinion, kept
in their store and never sent anywhere."""

import json
from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.five_forces import FORCES, FiveForcesError, summary, validate
from investment_agent.domain.models import ContractModel
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.records import read_version

from ..auth import require_owner
from .common import WRITE_ERRORS, error, unavailable, write_error

router = APIRouter(prefix="/internal/five-forces")
NO_INDUSTRY = "Danh sách HOSE đã lưu chưa có ngành ICB cấp 4 của mã này; chưa chấm được."


class SaveRequest(ContractModel):
    forces: dict[str, dict]
    expected_version: int = Field(ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def record_id(code: str) -> str:
    return f"five_forces_{code}"


def _industry(data_dir: Path, symbol: str) -> tuple[str | None, str | None]:
    try:
        listing = json.loads((data_dir / "hose-listing.json").read_text(encoding="utf-8")).get("listing") or {}
    except (OSError, ValueError):
        return None, None
    code = (listing.get("icb4_codes") or {}).get(symbol)
    return (str(code), (listing.get("icb4_names") or {}).get(code) or f"ICB {code}") if code else (None, None)


def _context(request: Request, symbol: str):
    """The watched symbol, its industry code and name and the other watched tickers of it; None when the symbol is not watched."""
    data_dir = request.app.state.data_dir
    symbol = symbol.upper()
    if data_dir is None:
        return None
    watched = load_watchlist(Path(data_dir)).symbols
    if symbol not in watched:
        return None
    code, name = _industry(Path(data_dir), symbol)
    peers = sorted(s for s in watched if s != symbol and code is not None and _industry(Path(data_dir), s)[0] == code)
    return symbol, code, name, peers


def _view(symbol: str, code, name, peers, record) -> dict:
    sheet = validate((record.payload if record else {}).get("forces") or {})
    return {"symbol": symbol, "icb_code": code, "icb_name": name, "watched_peers": peers, "version": record.version if record else 0,
            "reason": None if code else NO_INDUSTRY,
            "forces": [{"key": k, "label": label, "hint": hint, **sheet[k]} for k, label, hint in FORCES], **summary(sheet)}


@router.get("/{symbol}")
def get_sheet(symbol: str, request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if not (ctx := _context(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    sym, code, name, peers = ctx
    if code is None:
        return _view(sym, None, None, [], None)
    if repo is None:
        return unavailable()
    try:
        return _view(sym, code, name, peers, read_version(repo, owner, "settings", record_id(code), None))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/{symbol}")
def save_sheet(symbol: str, request: Request, body: SaveRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if not (ctx := _context(request, symbol)):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    sym, code, name, peers = ctx
    if code is None:
        return error(422, "no_industry", NO_INDUSTRY)
    try:
        sheet = validate(body.forces)
    except FiveForcesError as exc:
        return error(422, exc.code, exc.message)
    if repo is None:
        return unavailable()
    try:
        repo.write(owner, "settings", record_id(code), {"icb_code": code, "icb_name": name, "forces": sheet},
                   expected_version=body.expected_version, request_id=body.request_id)
        return _view(sym, code, name, peers, read_version(repo, owner, "settings", record_id(code), None))
    except WRITE_ERRORS as exc:
        return write_error(exc)
