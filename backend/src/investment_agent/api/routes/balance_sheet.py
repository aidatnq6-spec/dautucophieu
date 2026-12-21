"""Bảng cân đối rút gọn on the ticker profile (owner, 21/12/2026): the watched ticker's stored VNDirect year ends in the four blocks of the
lesson (market/balance_sheet.py). Public company figures, nothing personal."""

import json
from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.market.balance_sheet import USES_NOTE, balance_summary, sources_uses
from investment_agent.market.watchlist import load_watchlist

from ..auth import require_owner
from .common import error

router = APIRouter(prefix="/internal/balance-sheet")


@router.get("/{symbol}")
def get_balance_sheet(symbol: str, request: Request):
    require_owner(request)
    data_dir, sym = request.app.state.data_dir, symbol.upper()
    if data_dir is None or sym not in load_watchlist(Path(data_dir)).symbols:
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    path = Path(data_dir) / "statements" / f"{sym}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except (OSError, ValueError):
        record = None
    if record is None and (Path(data_dir) / "statements-financial" / f"{sym}.json").is_file():
        return {"ma": sym, "thieu": True, "ly_do": "Ngân hàng, công ty chứng khoán, bảo hiểm dùng mẫu bảng cân đối riêng, chưa dựng bảng rút gọn."}
    if record is None:
        return {"ma": sym, "thieu": True, "ly_do": f"Chưa có BCTC của {sym} trong kho (lượt 20:00 đọc lại)."}
    view = balance_summary(record)
    if view.get("thieu"):
        return {"ma": sym, **view}
    return {"ma": sym, "nguon": record.get("source"), "lay_luc": record.get("fetched_at"), **view,
            "nguon_su_dung": sources_uses(record), "ghi_chu_nguon_su_dung": USES_NOTE}  # Nguồn và sử dụng vốn (21/12/2026)
