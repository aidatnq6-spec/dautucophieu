"""Cổ phiếu của bạn theo pha kinh tế (spec 2026-12-26 WI buổi 3, mục 3). Made-up figures."""

from decimal import Decimal

from investment_agent.domain.investment_clock import clock
from investment_agent.domain.macro_shock import shocks
from investment_agent.domain.phase_stocks import phase_stocks

D = Decimal
SECTORS = {"BNK": "Ngân hàng", "MED": "Y tế", "TEL": "Viễn thông"}


def the_clock(quarters=None):
    years = [{"nam": y, "gdp": g, "cpi": c} for y, g, c in ((2020, "3", "3"), (2021, "5", "2"), (2022, "7", "1"))]  # recovery twice
    up, flat = {2021: 0.5, 2022: -0.1}, {2021: 0.1, 2022: 0.1}
    returns = {**{f"B{i}": up for i in range(5)}, **{f"U{i}": flat for i in range(8)}}
    return clock(shocks(years, quarters or {}), returns, {**{f"B{i}": "Ngân hàng" for i in range(5)}, **{f"U{i}": "Y tế" for i in range(8)}})


def run(values, betas=None, sectors=SECTORS, quarters=None):
    return phase_stocks(the_clock(quarters), values={k: D(v) if v else None for k, v in values.items()}, sectors=sectors, betas=betas or {})


def test_each_phase_has_the_share_in_the_sectors_the_lesson_names_and_their_record():
    out = run({"BNK": "60", "MED": "40"})
    phase = {p["phase"]: p for p in out["phases"]}
    assert list(phase) == ["phục hồi", "tăng nóng", "đình lạm", "suy thoái"]
    up = phase["phục hồi"]
    assert up["share"] == "0.6000" and up["sectors"] == [{"name": "Ngân hàng", "share": "0.6000", "symbols": ["BNK"], "beat": 1, "years": 2}]
    assert phase["đình lạm"]["share"] == "0.4000" and phase["đình lạm"]["sectors"][0]["years"] == 0  # no such year on record
    assert phase["tăng nóng"]["share"] == "0.0000" and phase["tăng nóng"]["sectors"] == []


def test_the_phase_now_is_the_clocks_and_may_only_lean():
    assert run({"BNK": "1"})["now"] is None
    out = run({"BNK": "1"}, quarters={"2026-Q2": {"gdp": "8.81", "cpi": "5.25"}, "2026-Q3": {"gdp": "9.95", "cpi": "4.8"}})
    assert out["now"] == {"phase": "phục hồi", "leaning": True, "period": "quý III/2026"}


def test_what_cannot_be_counted_is_named_and_stays_out_of_the_shares():
    out = run({"BNK": "50", "TEL": "50", "MED": None, "XXX": "100"})
    assert out["unpriced"] == ["MED"] and out["unsorted"] == ["XXX"]
    assert out["phases"][0]["share"] == "0.2500"  # of the priced value, XXX included: it is held, only its sector is unknown


def test_beta_splits_the_part_that_has_one():
    out = run({"BNK": "60", "MED": "20", "TEL": "20"}, betas={"BNK": "1.3", "MED": "0.6"})
    assert out["beta"] == {"defensive": "0.2500", "aggressive": "0.7500", "missing": ["TEL"]}
    assert run({"BNK": "60"})["beta"] == {"defensive": None, "aggressive": None, "missing": ["BNK"]}


def test_nothing_held_or_nothing_priced_gives_no_shares():
    assert run({})["status"] == "no_stocks" and run({"BNK": None})["status"] == "no_prices"
