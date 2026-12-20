"""Bảng tóm tắt vĩ mô (spec 2026-12-20): reads the stores for domain/macro_summary.py and marks a row old by its own source's limit."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from investment_agent.domain.fiscal_stance import fiscal_view
from investment_agent.domain.inflation_target import inflation_vs_target
from investment_agent.domain.macro_shock import shocks
from investment_agent.domain.macro_summary import NOTE, macro_summary
from investment_agent.domain.monetary_transmission import rate_spread, transmission
from investment_agent.domain.money_demand import credit_and_cash
from investment_agent.domain.rate_corridor import corridor
from investment_agent.market import fiscal, quarterly
from investment_agent.market.leading import MacroStore, load_indicators
from investment_agent.market.policy_rates import PolicyRateStore
from investment_agent.market.sessions import is_session
from investment_agent.market.vn_gdp import read_forecasts
from investment_agent.services.fx_pressure import read_fx_pressure

# the indicators behind a row: it is old once its date passes the tightest of their limits in config/macro-indicators.json
SOURCES = {"tien_te": ("vn_interbank_1m",), "duong_lai_suat": ("vn10y", "vn_interbank_on", "vn_interbank_1m"), "hanh_lang": ("vn_interbank_on",),
           "tin_dung": ("vn_credit_ytd", "m2_vn"), "lam_phat": ("vn_cpi_avg_ytd",), "ap_luc_ty_gia": ("vn_interbank_1w",)}
DAYS = {"tai_khoa": fiscal.MAX_AGE_DAYS, "cu_soc": quarterly.MAX_AGE_DAYS}


def _old(row: dict, limits: dict[str, dict], today: date) -> bool:
    if row["ngay"] is None:
        return False
    last = date.fromisoformat(row["ngay"])
    age = (today - last).days
    if row["id"] in DAYS:
        return age > DAYS[row["id"]]
    sources = [limits[i] for i in SOURCES[row["id"]]]
    if all(s.get("max_age_sessions") for s in sources):
        missed = sum(is_session(last + timedelta(days=i)) for i in range(1, age + 1))
        return missed > min(s["max_age_sessions"] for s in sources)
    return age > min(s["max_age_days"] for s in sources)


def read_summary(data_dir: Path, today: date) -> dict:
    store = MacroStore(data_dir)

    def points(indicator: str) -> list[tuple[date, str]]:
        return [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(indicator)]
    on, m1, m2 = points("vn_interbank_on"), points("vn_interbank_1m"), points("m2_vn")
    rows = macro_summary(
        spread=rate_spread(points("vn10y"), on, m1), money=transmission(m2=m2, on=on, m1=m1, omo=[], today=today),
        fiscal=fiscal_view(fiscal.FiscalStore(data_dir).months()),
        corridor=corridor(refinancing=PolicyRateStore(data_dir).read().get("refinancing", []), discount=[], reserve=[], on=on, w1=[], m1=m1, omo=[]),
        credit=credit_and_cash(points("vn_credit_ytd"), m2, []), shocks=shocks([], quarterly.QuarterStore(data_dir).quarters()),
        inflation=inflation_vs_target(points("vn_cpi_avg_ytd"), [], read_forecasts(data_dir)["forecasts"]),
        pressure=read_fx_pressure(data_dir, today)["ap_luc"])
    limits = {i["id"]: i for i in load_indicators()}
    return {"dong": [{**r, "cu": _old(r, limits, today)} for r in rows], "luu_y": NOTE}
