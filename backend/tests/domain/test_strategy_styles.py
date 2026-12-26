from datetime import date
from decimal import Decimal

from investment_agent.domain.strategy_styles import fund_record, own_against_funds, own_style, resource_fit, without_spikes

DAYS = {"DCDS": {"2022-12-30": "100", "2023-06-30": "50", "2023-12-29": "120", "2024-12-31": "150"},
        "VIBF": {"2023-12-29": "100", "2024-06-28": "90", "2024-12-31": "110"}}
INDEX = {"2022-12-30": "1000", "2023-12-29": "1100", "2024-12-31": "1210"}


def test_each_whole_year_and_the_fall_over_the_days_all_share():
    out = fund_record(DAYS, INDEX, today=date(2025, 3, 1))
    assert out["years"] == [{"year": 2024, "index": "0.1000", "funds": {"DCDS": "0.2500", "VIBF": "0.1000"}}, {"year": 2023, "index": "0.1000", "funds": {"DCDS": "0.2000", "VIBF": None}}]
    assert out["since"] == "2023-12-29"
    assert out["falls"]["VIBF"]["deepest"] == "0.1000" and out["falls"]["DCDS"]["deepest"] == "0.0000"  # its halving came before the shared days
    assert fund_record({}, INDEX, today=date(2025, 3, 1)) == {"years": [], "since": None, "falls": {}}


def test_the_owner_beside_the_funds_over_the_same_days():
    series = [{"date": "2024-06-28", "portfolio": "100"}, {"date": "2024-09-30", "portfolio": "80"}, {"date": "2024-12-31", "portfolio": "105"}]
    out = own_against_funds(series, DAYS, INDEX, today=date(2025, 1, 5))
    (row,) = out["years"]
    assert row["own"] == "0.0500" and row["funds"]["VIBF"] == "0.2222" and row["funds"]["DCDS"] is None and row["index"] is None  # no price near 28/06
    assert out["falls"]["own"]["deepest"] == "0.2000" and out["falls"]["VIBF"]["deepest"] == "0.0000"


STOCKS = [{"symbol": s, "value": Decimal(v)} for s, v in (("AAA", 50), ("BBB", 30), ("CCC", 20))]
SECTORS = {"AAA": "Ngân hàng", "BBB": "Bán lẻ", "CCC": "Thép"}
YEAR = {"year": 2025, "turnover": "0.3000", "partial": False}
MIX = {"stock": Decimal(90), "other": Decimal(10), "missing": []}
PUBLISHED = {"DCDS": Decimal(82), "VESAF": Decimal(89), "VIBF": Decimal(48)}


def style(**over):
    return own_style(**{"stocks": STOCKS, "vn30": {"AAA", "BBB"}, "sectors": SECTORS, "years": [YEAR], "mix": MIX, "published": PUBLISHED, **over})


def test_what_the_owner_does_is_nearest_to_one_strategy():
    assert style()["strategy"] == 3
    assert style(vn30={"CCC"})["strategy"] == 1
    assert style(years=[{**YEAR, "turnover": "0.8500"}])["strategy"] == 2
    assert style(mix={"stock": Decimal(60), "other": Decimal(40), "missing": []})["strategy"] == 5  # 60% is nearer VIBF's 48% than 82%
    assert style(sectors={**SECTORS, "CCC": "Bán lẻ"})["strategy"] == 4


def test_a_running_year_counts_only_once_it_is_already_fast():
    running = {"year": 2026, "turnover": "0.4000", "partial": True}
    assert "2025" in next(t for t in style(years=[running, YEAR])["traits"] if t["id"] == "turnover")["text"]
    assert style(years=[{**running, "turnover": "0.9000"}, YEAR])["strategy"] == 2


def test_what_cannot_be_read_is_named_and_nothing_is_guessed():
    assert style(stocks=[])["strategy"] is None
    out = style(vn30=None)
    assert out["strategy"] is None and next(t for t in out["traits"] if t["id"] == "size")["points"] == []
    assert style(mix=None)["unknown"] == ["mix"] and style(years=[])["unknown"] == ["turnover"]


def fit(**over):
    return resource_fit(**{"age": 35, "risk": "growth", "saving": Decimal("0.4"), "experience": "D", "time": "daily", "capital": None, **over})


def test_the_lesson_s_three_profiles():
    assert fit()["profiles"] == ["B"] and fit()["strategies"] == [2, 1] and fit()["target"] == [15, 20]
    a = fit(age=25, risk="strong_growth", saving=Decimal("0.1"), experience="A")
    assert a["profiles"] == ["A"] and a["strategies"] == [1]
    c = fit(age=50, risk="cautious", saving=Decimal("0.6"), time="monthly")
    assert c["profiles"] == ["C"] and c["strategies"] == [3, 5] and c["target"] == [10, 15]


def test_a_tie_keeps_both_and_missing_facts_do_not_vote():
    out = fit(age=25, risk="cautious", saving=None, experience=None, time=None)
    assert out["profiles"] == ["A", "C"] and out["target"] is None and [r["id"] for r in out["rows"] if r["profiles"] == []] == ["saving", "experience", "time"]
    assert fit(age=None, risk=None, saving=None, experience=None, time=None)["profiles"] == []


def test_a_price_that_jumps_and_comes_straight_back_is_left_out_and_told():
    days = {"2020-01-03": "41030", "2020-01-04": "51858", "2020-01-05": "52429", "2020-01-06": "40870"}
    assert without_spikes(days) == ({"2020-01-03": "41030", "2020-01-06": "40870"}, ["2020-01-04", "2020-01-05"])
    crash = {"2020-01-03": "100", "2020-01-10": "80", "2020-01-17": "78", "2020-01-24": "79", "2020-02-24": "99"}
    assert without_spikes(crash) == (crash, [])  # it stayed down: a real fall
