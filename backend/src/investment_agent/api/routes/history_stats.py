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


@router.get("/history-stats/floor")
def get_floor(request: Request):
    """Mức lời khi chỉ chia tài sản rồi để yên: each layer's return by year. The mix stays on the page; nothing personal is read."""
    from investment_agent.domain.floor_returns import floor_years
    from investment_agent.market.bond_fund_years import bond_fund_years
    from investment_agent.market.series import SeriesStore
    from investment_agent.market.sjc_year_end import gold_year_ends
    from investment_agent.market.vn_cpi_year import cpi_years
    from investment_agent.market.vn_deposit_year import deposit_years
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    data_dir = Path(request.app.state.data_dir)
    by_year = lambda rows: {r["year"]: r["value"] for r in rows}  # noqa: E731
    return floor_years(deposit=by_year(deposit_years(data_dir)), gold=gold_year_ends(data_dir), funds=bond_fund_years(data_dir),
                       index=[(t.date(), v) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")],
                       cpi=by_year(cpi_years(data_dir)), today=now(request).astimezone(VN).date())


@router.get("/history-stats/buying/{years}/{drop}/{rate}")
def get_buying_ways(request: Request, years: int, drop: int, rate: str):
    """Mua một lần, mua đều hay mua thêm khi giảm sâu; rate: percent a year on the money waiting, "years" for each
    year's own 12-month deposit rate (State Bank of Vietnam, through the ADB)."""
    from investment_agent.domain.buying_ways import DROPS, YEARS, buying_ways
    from investment_agent.market.leading import MacroStore
    from investment_agent.market.series import SeriesStore
    from investment_agent.market.vn_deposit_year import deposit_years
    require_owner(request)
    typed = None if rate == "years" else Decimal(rate) if re.fullmatch(r"\d{1,2}(\.\d{1,2})?", rate) else Decimal(-1)
    if years not in YEARS or drop not in DROPS or (typed is not None and not 0 <= typed <= 30):
        return error(422, "invalid_choice", "Chọn 3, 5 hoặc 10 năm, mức giảm 10, 20 hoặc 30%, và lãi tiền chờ từ 0 đến 30%/năm.")
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    latest = (MacroStore(Path(data_dir)).read("deposit_12m") or [None])[-1]
    stored = deposit_years(Path(data_dir)) if typed is None else []
    points = [(t.date(), v) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")]
    out = buying_ways(points, years=years, drop=drop, rate=float(typed) if typed is not None else {y["year"]: float(y["value"]) for y in stored},
                      today=now(request).astimezone(VN).date())
    used = [y for y in stored if out["from"] and y["year"] >= int(out["from"][:4])]
    by_rate = sorted((y["value"] for y in used), key=Decimal)
    return {**out, "rate": rate if typed is not None else None, "rates": {"from": used[0]["year"], "to": used[-1]["year"], "low": by_rate[0], "high": by_rate[-1]} if used else None,
            "today_rate": latest["value"] if latest else None, "options": {"years": list(YEARS), "drops": list(DROPS)}}


@router.get("/history-stats/cheap")
def get_cheap_moments(request: Request):
    """Rẻ như 2022, nhưng khác gì?: today beside VN-Index's earlier falls of 20% or more."""
    from investment_agent.services.cheap_moments import cheap_moments
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return cheap_moments(Path(data_dir), today=now(request).astimezone(VN).date())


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
