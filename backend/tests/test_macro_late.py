"""A source that fails while its last figure still stands for today is late, not a fault (owner, 21/11/2026), for the Chuỗi giá trị series too
(EVN stopped answering on 01/01/2027 and Tổng quan called macro-sync broken the same day, with a figure from the day before)."""

from datetime import datetime, timedelta

from investment_agent.cli import _macro_late
from investment_agent.market.leading import CHAIN_SERIES, VN, MacroStore


def _stored(tmp_path, key, days):
    day = datetime.now(VN).date() - timedelta(days=days)
    MacroStore(tmp_path).upsert(key, [(day, "1")], entry="auto")


def test_a_chain_series_within_its_own_age_is_late_and_past_it_stale(tmp_path):
    _stored(tmp_path, "vn_hydro_inflow_yoy", 7)
    _stored(tmp_path, "com_dairy", 60)  # monthly
    failed = {"vn_hydro_inflow_yoy": "error:ConnectError", "com_dairy": "error:ConnectError", "com_steel_hrc": "error:ConnectError"}
    assert _macro_late(tmp_path, failed, []) == (["com_dairy", "vn_hydro_inflow_yoy"], ["com_steel_hrc"])  # none stored: nothing stands for today


def test_a_daily_series_past_seven_days_is_still_told(tmp_path):
    _stored(tmp_path, "vn_hydro_inflow_yoy", 8)
    assert _macro_late(tmp_path, {"vn_hydro_inflow_yoy": "error:ConnectError"}, []) == ([], ["vn_hydro_inflow_yoy"])


def test_every_chain_series_has_an_age(tmp_path):
    for key in CHAIN_SERIES:
        _stored(tmp_path, key, 1)
    assert _macro_late(tmp_path, dict.fromkeys(CHAIN_SERIES, "error:ConnectError"), [])[1] == []
