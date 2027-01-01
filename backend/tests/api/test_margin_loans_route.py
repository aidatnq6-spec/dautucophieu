import json
from datetime import datetime

from investment_agent.market.series import SeriesStore

from signed_client import call
from test_history_stats_route import client

URL = "/internal/market/margin-loans"


def test_the_board_reads_the_store_and_says_when_it_is_empty(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", URL).json()["reason"] == "no_data"
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2026, 6, 30), "1000"), (datetime(2026, 9, 30), "1100")])
    (tmp_path / "margin-loans.json").write_text(json.dumps({"read_on": "2027-01-14", "conflicts": 0, "loans": {"2026-09-30": {"AAA": "95"}},
                                                            "equity": {"2026-09-30": {"AAA": "100"}}}), encoding="utf-8")
    body = call(c, clock, "GET", URL).json()
    assert body["rows"][0]["ratio"] == "0.9500" and body["rows"][0]["firms"] == 1 and body["read_on"] == "2027-01-14"
    assert "AAA" not in json.dumps(body)  # totals only
