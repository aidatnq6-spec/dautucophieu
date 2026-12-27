from datetime import datetime

from investment_agent.market.series import SeriesStore

from signed_client import call
from test_cheap_moments_route import forget_index
from test_history_stats_route import client

URL = "/internal/history-stats/cycles"


def test_the_cycles_come_from_the_stored_index(tmp_path):
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    assert call(c, clock, "GET", URL).json() == {"reason": "no_index"}
    points = [("2009-02-24", "235"), ("2009-10-22", "624"), ("2009-12-17", "435"), ("2010-05-06", "550"), ("2012-01-06", "336"), ("2018-04-09", "1204")]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime.fromisoformat(d), v) for d, v in points])
    out = call(c, clock, "GET", URL).json()
    assert out["reason"] is None and len(out["legs"]) == 4 and out["now"]["from"]["date"] == "2012-01-06"
    late = call(c, clock, "GET", "/internal/history-stats/delay").json()
    assert late["reason"] is None and [r["kind"] for r in late["rows"]] == ["low", "high", "low", "high", "low"] and late["rows"][0]["ways"]["macd_month"] == {"state": "late"}
    assert c.get(URL).status_code in (401, 403)
