"""Thuyết minh gián tiếp on the ticker profile (owner, 29/11/2026): the notes on commitments, contingencies and related parties found
in the watched ticker's financial statements read on this machine (market/indirect_notes.py). Public company text, nothing personal."""

from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.market.filings import FilingStore
from investment_agent.market.indirect_notes import indirect_view
from investment_agent.market.watchlist import load_watchlist

from ..auth import require_owner
from .common import error

router = APIRouter(prefix="/internal/indirect-notes")


@router.get("/{symbol}")
def get_notes(symbol: str, request: Request):
    require_owner(request)
    data_dir, sym = request.app.state.data_dir, symbol.upper()
    if data_dir is None or sym not in load_watchlist(Path(data_dir)).symbols:
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    return {"symbol": sym, **indirect_view(FilingStore(Path(data_dir) / "filings").records(sym))}
