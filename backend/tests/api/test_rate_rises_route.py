from datetime import date, datetime

from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.vn_deposit_year import refresh_vn_deposit_year

from signed_client import call
from test_deposit_book_route import client

URL = "/internal/macro/rate-rises"


def test_past_rises_and_todays_rates(tmp_path):
    page = "\n".join(["FREQ,INDICATOR,ECONOMY_CODE,TIME_PERIOD,OBS_VALUE", *(f"A,FMIR_OD_T12_XPA_PS,VIE,{y},{v}" for y, v in ((2021, "5.5"), (2022, "6.6"), (2023, "6.9"), (2024, "4.89")))])
    refresh_vn_deposit_year(tmp_path, get=lambda url: page, today=date(2026, 12, 26))
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2021, 12, 31), "1498"), (datetime(2022, 11, 15), "912"), (datetime(2024, 12, 31), "1266")])
    MacroStore(tmp_path).upsert("vn_interbank_1m", [(date(2026, 10, 1), "5.97"), (date(2026, 12, 24), "8.82")], entry="auto")
    c, clock = client(tmp_path)
    out = call(c, clock, "GET", URL).json()
    assert [(s["start"], s["peak"], s["index"]["date"], s["index"]["when"]) for s in out["spells"]] == [(2021, 2023, "2022-11-15", "before")]
    assert (out["from"], out["to"]) == (2021, 2024) and out["now"]["vn_interbank_1m"]["change"] == "2.85" and out["now"]["vn10y"] is None and out["refinancing"] is None


def test_nothing_stored(tmp_path):
    c, clock = client(tmp_path)
    out = call(c, clock, "GET", URL).json()
    assert out["spells"] == [] and out["from"] is None
