"""Bảng cân đối rút gọn on the ticker profile (owner, 21/12/2026): the watched ticker's stored VNDirect year ends in the four blocks of the
lesson (market/balance_sheet.py). Public company figures, nothing personal."""

import json
from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.market.balance_sheet import balance_summary, sources_uses, uses_note
from investment_agent.market.corporate_events import EventStore
from investment_agent.market.statements import as_read
from investment_agent.market.watchlist import load_watchlist

from ..auth import require_owner
from .common import error

router = APIRouter(prefix="/internal/balance-sheet")


def _read(path: Path) -> dict | None:
    """A ticker's stored statements (a bank's, securities firm's or insurer's sit in statements-financial), or none."""
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except (OSError, ValueError):
        return None


@router.get("/{symbol}")
def get_balance_sheet(symbol: str, request: Request):
    require_owner(request)
    data_dir, sym = request.app.state.data_dir, symbol.upper()
    if data_dir is None or sym not in load_watchlist(Path(data_dir)).symbols:
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    record = as_read(_read(Path(data_dir) / "statements" / f"{sym}.json"), Path(data_dir), sym) or _read(Path(data_dir) / "statements-financial" / f"{sym}.json")
    if record is None:
        return {"ma": sym, "thieu": True, "ly_do": f"Chưa có BCTC của {sym} trong kho (lượt 20:00 đọc lại)."}
    view = balance_summary(record)
    if view.get("thieu"):
        return {"ma": sym, **view}
    return {"ma": sym, "nguon": record.get("source"), "lay_luc": record.get("fetched_at"), **view,
            "nguon_su_dung": sources_uses(record, events=(EventStore(Path(data_dir)).read(sym) or {}).get("events")),
            "ghi_chu_nguon_su_dung": uses_note(record)}  # Nguồn và sử dụng vốn (21/12/2026)
