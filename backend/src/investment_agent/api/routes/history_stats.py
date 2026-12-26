"""Thống kê lịch sử: VN-Index some sessions later by P/E group and by the macro lights' levels (services.history_stats). Public data only."""

import re
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

from investment_agent.services.history_stats import HORIZONS, history_stats

from ..auth import require_owner
from .common import error, now, unavailable

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


@router.get("/history-stats/states/{h}/{a}/{b}/{fx}")
def get_history_states(request: Request, h: int, a: str, b: str, fx: str):
    """The 2×2 of conditions a and b, VN-Index h sessions later; fx: the USD/VND condition's threshold in % over three months."""
    from investment_agent.domain.history_states import CONDITIONS
    from investment_agent.services.history_stats import FX_THRESHOLDS, history_states
    require_owner(request)
    if h not in HORIZONS or a not in CONDITIONS or b not in CONDITIONS or a == b or fx not in FX_THRESHOLDS:
        return error(422, "invalid_states", "Chọn số phiên 20, 60, 120, 250 hoặc 500, hai điều kiện khác nhau và ngưỡng tỷ giá 0,5, 1, 2 hoặc 3%.")
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return history_states(Path(data_dir), a=a, b=b, h=h, fx=fx, today=now(request).astimezone(VN).date())


@router.get("/history-stats/buying/{years}/{drop}/{rate}")
def get_buying_ways(request: Request, years: int, drop: int, rate: str):
    """Mua một lần, mua đều hay mua thêm khi giảm sâu; rate: percent a year on the money waiting, "now" for today's 12-month deposit rate."""
    from investment_agent.domain.buying_ways import DROPS, YEARS, buying_ways
    from investment_agent.market.leading import MacroStore
    from investment_agent.market.series import SeriesStore
    require_owner(request)
    typed = None if rate == "now" else Decimal(rate) if re.fullmatch(r"\d{1,2}(\.\d{1,2})?", rate) else Decimal(-1)
    if years not in YEARS or drop not in DROPS or (typed is not None and not 0 <= typed <= 30):
        return error(422, "invalid_choice", "Chọn 3, 5 hoặc 10 năm, mức giảm 10, 20 hoặc 30%, và lãi tiền chờ từ 0 đến 30%/năm.")
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    latest = (MacroStore(Path(data_dir)).read("deposit_12m") or [None])[-1] if typed is None else None
    used = rate if typed is not None else latest["value"] if latest else None
    points = [(t.date(), v) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")]
    out = buying_ways(points, years=years, drop=drop, rate=float(used or 0), today=now(request).astimezone(VN).date())
    if used is None:
        out = {**out, "reason": "no_rate", "periods": 0, "ways": []}
    return {**out, "rate": used, "rate_date": latest["date"] if latest else None, "options": {"years": list(YEARS), "drops": list(DROPS)}}


@router.get("/history-stats/{h}")
def get_history_stats(request: Request, h: int):
    """h: sessions ahead, as a path segment (the web proxy forwards no query string)."""
    require_owner(request)
    if h not in HORIZONS:
        return error(422, "invalid_horizon", "Số phiên phải là 20, 60, 120, 250 hoặc 500.")
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return history_stats(Path(data_dir), h=h, today=now(request).astimezone(VN).date())
