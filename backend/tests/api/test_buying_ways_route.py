from datetime import date, datetime

from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.vn_deposit_year import refresh_vn_deposit_year

from signed_client import call
from test_history_stats_route import client

URL = "/internal/history-stats/buying"


def seed(tmp_path, years=range(2010, 2017)):
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2010 + i // 12, i % 12 + 1, 28), str(100 + i)) for i in range(96)])  # to 12/2017
    if years:
        page = "\n".join(["FREQ,INDICATOR,ECONOMY_CODE,TIME_PERIOD,OBS_VALUE", *(f"A,FMIR_OD_T12_XPA_PS,VIE,{y},{6 + (y == 2012)}" for y in years)])
        refresh_vn_deposit_year(tmp_path, get=lambda url: page, today=date(2026, 12, 26))


def test_the_waiting_money_earns_each_years_own_rate_or_the_one_typed(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    MacroStore(tmp_path).upsert("deposit_12m", [(date(2027, 1, 14), "5.6")], entry="auto")
    out = call(c, clock, "GET", f"{URL}/3/20/years").json()
    assert out["rate"] is None and out["rates"] == {"from": 2010, "to": 2016, "low": "6", "high": "7"} and out["today_rate"] == "5.6"
    assert [w["way"] for w in out["ways"]] == ["lump", "monthly", "dip"] and out["left_out"] == 36  # 2017 to 2019
    assert out["options"] == {"years": [3, 5, 10], "drops": [10, 20, 30]}
    typed = call(c, clock, "GET", f"{URL}/3/20/9.5").json()
    assert typed["rate"] == "9.5" and typed["rates"] is None and typed["left_out"] == 0 and typed["periods"] == out["periods"] + 36


def test_without_yearly_rates_it_asks_for_one(tmp_path):
    seed(tmp_path, years=None)
    c, clock = client(tmp_path)
    out = call(c, clock, "GET", f"{URL}/3/20/years").json()
    assert out["reason"] == "no_rates" and out["ways"] == [] and out["rates"] is None and out["today_rate"] is None


def test_only_the_offered_choices_are_accepted(tmp_path):
    c, clock = client(tmp_path)
    for path in ("4/20/years", "3/25/years", "3/20/31", "3/20/abc", "3/20/NaN"):
        assert call(c, clock, "GET", f"{URL}/{path}").status_code == 422
