from datetime import date, datetime, timedelta

from investment_agent.market.series import SeriesStore

from signed_client import call
from test_cheap_moments_route import forget_index
from test_history_stats_route import client  # today is 15/1/2027

URL = "/internal/history-stats/year-low"


def test_the_board_reads_the_stored_index_and_says_when_a_year_is_missing(tmp_path):
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    assert call(c, clock, "GET", URL).json() == {"reason": "no_index"}
    levels = [*[1000 + i % 2 for i in range(250)], 900, 918]
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(len(levels))]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(v)) for d, v in zip(days, levels)])
    out = call(c, clock, "GET", URL).json()
    assert out["reason"] is None and out["above_low"] == 0.02 and out["low"]["close"] == 900 and len(out["rows"]) == 1
