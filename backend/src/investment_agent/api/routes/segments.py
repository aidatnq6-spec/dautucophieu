"""Thuyết minh Báo cáo bộ phận on the ticker profile (owner, 21/12/2026): the segment note of the watched ticker's latest annual
statements kept whole (market/segments.py). Public company text, nothing personal."""

from pathlib import Path

from fastapi import APIRouter, Request

from investment_agent.market.segments import operating_suggestions, segment_view
from investment_agent.market.watchlist import load_watchlist

from ..auth import require_owner
from .common import error

router = APIRouter(prefix="/internal/segments")


@router.get("/{symbol}")
def get_segments(symbol: str, request: Request):
    require_owner(request)
    data_dir, sym = request.app.state.data_dir, symbol.upper()
    if data_dir is None or sym not in load_watchlist(Path(data_dir)).symbols:
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    view = segment_view(Path(data_dir), sym)
    return {**view, "goi_y_van_hanh": operating_suggestions(view)}  # Gợi ý nhập Số liệu vận hành (21/12/2026): nothing saved here
