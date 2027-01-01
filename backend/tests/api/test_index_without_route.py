from datetime import datetime

from investment_agent.market.index_history import IndexHistoryStore
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_cheap_moments_route import forget_index
from test_history_stats_route import client  # today is 15/1/2027

URL = "/internal/market/without-vingroup"


def stock(tmp_path, symbol, start, end, fetched="2027-01-14T13:00:00+00:00"):
    PriceHistoryStore(tmp_path).save(symbol, {"fetched_at": fetched, "closes": [["2026-12-31", start], ["2027-01-13", end], ["2027-01-14", "99"]]})
    IndexHistoryStore(tmp_path / "index-history").save(symbol, {"quarters": {"2026-Q2": {"shares": "10"}, "2027-Q1": {"shares": "9999"}}, "closes": [["2026-12-31", start]]})


def test_the_period_ends_where_every_ticker_has_been_read(tmp_path):
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2026, 12, 31), "1000"), (datetime(2027, 1, 13), "900"), (datetime(2027, 1, 14), "800")])
    stock(tmp_path, "VIC", "10", "12")
    stock(tmp_path, "AAA", "10", "8", fetched="2027-01-14T03:00:00+00:00")  # read before the close: only to the 13th
    stock(tmp_path, "OLD", "10", "1", fetched="2026-12-01T13:00:00+00:00")
    out = call(c, clock, "GET", f"{URL}/quarter").json()
    assert (out["start"], out["end"], out["vnindex"], out["not_read"]) == ("2026-12-31", "2027-01-13", "-0.1000", 1)
    assert out["older_shares"] == 2  # Q4 is not published yet
    assert out["all"]["change"] == "0.0000" and out["without"]["change"] == "-0.2000"


def test_nothing_stored_or_a_period_not_offered(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", f"{URL}/year").json() == {"reason": "no_prices"}
    assert call(c, clock, "GET", f"{URL}/5").status_code == 422


def test_a_ticker_that_was_on_hnx_when_the_period_began_is_left_out(tmp_path):
    import json
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2026, 9, 30), "1000"), (datetime(2027, 1, 14), "900")])
    for s in ("AAA", "SHS"):
        PriceHistoryStore(tmp_path).save(s, {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": [["2026-09-30", "10"], ["2026-12-28", "9"], ["2027-01-14", "5" if s == "SHS" else "11"]]})
        IndexHistoryStore(tmp_path / "index-history").save(s, {"quarters": {"2026-Q3": {"shares": "10"}}, "closes": [["2026-09-30", "10"]]})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"joined": {"SHS": "2026-12-28"}}}), encoding="utf-8")
    out = call(c, clock, "GET", f"{URL}/two_quarters").json()
    assert (out["start"], out["all"]["tickers"], out["all"]["change"], out["left_out"]) == ("2026-09-30", 1, "0.1000", 1)
