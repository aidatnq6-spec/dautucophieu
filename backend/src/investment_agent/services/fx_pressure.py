"""Áp lực tỷ giá (MAI buổi 4, spec 2026-12-20): reads the stores for domain/fx_pressure.py."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.fx_pressure import bop_view, fx_pressure, rate_gap
from investment_agent.domain.inflation_gap import inflation_gap
from investment_agent.domain.liquidity import central_view
from investment_agent.market.balance_of_payments import BopStore
from investment_agent.market.leading import MacroStore


def read_fx_pressure(data_dir: Path, today: date) -> dict:
    store = MacroStore(data_dir)

    def points(indicator: str) -> list[tuple[date, str]]:
        return [(date.fromisoformat(o["date"]), o["value"]) for o in store.read(indicator)]

    def rates(indicator: str) -> list[tuple[date, Decimal]]:
        return [(d, Decimal(v)) for d, v in points(indicator)]
    gap = rate_gap(on=points("vn_interbank_on"), w1=points("vn_interbank_1w"), m1=points("vn_interbank_1m"), sofr=points("sofr"))
    saved = BopStore(data_dir).read()
    balance = bop_view(saved.get("quarters", {}), saved.get("reserves", {}))
    band = central_view(rates("usd_vnd_central"), vcb=rates("usd_vnd_vcb"), today=today)
    return {"ap_luc": fx_pressure(gap, band, balance), "chenh_lai_suat": gap, "can_can": balance,
            "lam_phat": inflation_gap(nso=points("vn_cpi_yoy"), wb=points("wb_vn_cpi_yoy"), us=points("us_cpi_yoy"), usdvnd=points("wb_vn_usdvnd"))}
