from datetime import date, datetime

from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_history_stats_route import client


def seed(tmp_path):
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2010 + i // 12, i % 12 + 1, 28), str(100 + i)) for i in range(96)])


def test_the_three_ways_use_todays_deposit_rate_or_the_one_typed(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    MacroStore(tmp_path).upsert("deposit_12m", [(date(2027, 1, 14), "5.6")], entry="auto")
    out = call(c, clock, "GET", "/internal/history-stats/buying/3/20/now").json()
    assert out["rate"] == "5.6" and out["rate_date"] == "2027-01-14" and [w["way"] for w in out["ways"]] == ["lump", "monthly", "dip"]
    assert out["years"] == 3 and out["drop"] == 20 and out["options"] == {"years": [3, 5, 10], "drops": [10, 20, 30]}
    typed = call(c, clock, "GET", "/internal/history-stats/buying/3/20/9.5").json()
    assert typed["rate"] == "9.5" and typed["rate_date"] is None and typed["ways"][1]["median"] != out["ways"][1]["median"]


def test_without_a_deposit_rate_it_asks_for_one(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    out = call(c, clock, "GET", "/internal/history-stats/buying/3/20/now").json()
    assert out["reason"] == "no_rate" and out["ways"] == [] and out["rate"] is None


def test_only_the_offered_choices_are_accepted(tmp_path):
    c, clock = client(tmp_path)
    for path in ("4/20/now", "3/25/now", "3/20/31", "3/20/abc", "3/20/NaN"):
        assert call(c, clock, "GET", f"/internal/history-stats/buying/{path}").status_code == 422
