from datetime import date, datetime, timedelta, timezone

from investment_agent.domain.cheap_moments import shift
from investment_agent.market.index_history import IndexHistoryStore
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_history_stats_route import client  # today is 15/1/2027

URL = "/internal/history-stats/cheap"


def forget_index(tmp_path):  # the shared client stores a VN-Index of its own
    for path in (*(tmp_path / "trend-sources").glob("VNINDEX*"), *(tmp_path / "index-valuation").glob("*")):
        path.unlink()


def seed(tmp_path):
    index = [(date(2022, 1, 3) + timedelta(days=i), 1500 - 5 * i) for i in range(120)] + [(date(2023, 6, 1), 1400), (date(2027, 1, 4), 1500), (date(2027, 1, 14), 1300)]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(v)) for d, v in index])
    SeriesStore(tmp_path / "index-valuation").upsert("VNINDEX-pe-1d", [(datetime(2022, 5, 2), "9.5"), (datetime(2027, 1, 14), "9.9")])
    profits = {**{shift("2020-Q1", i): "10" for i in range(4)}, **{shift("2021-Q1", i): "12" for i in range(4)}, **{shift("2022-Q1", i): "9" for i in range(19)}}
    for symbol, now in (("AAA", "15"), ("VIC", "90")):
        rows = {q: {"npat_parent": v, "equity_parent": "100", "shares": "10"} for q, v in profits.items()}
        for q in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"):
            rows[q]["npat_parent"] = now
        IndexHistoryStore(tmp_path / "index-history").save(symbol, {"symbol": symbol, "fetched_at": datetime(2027, 1, 14, tzinfo=timezone.utc).isoformat(), "quarters": rows,
                                                                    "closes": [["2022-05-31", "20"], ["2026-12-31", "12"]]})
        PriceHistoryStore(tmp_path).save(symbol, {"closes": [["2022-05-02", "10"], ["2027-01-14", "9" if symbol == "AAA" else "30"]]})


def test_todays_row_stands_beside_the_past_low_with_what_profits_did_next(tmp_path):
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    seed(tmp_path)
    out = call(c, clock, "GET", URL).json()
    low, today = out["rows"]
    assert (low["date"], low["pe"], low["now"], low["quarter"]) == ("2022-05-02", "9.5", False, "2021-Q4")
    assert low["before"]["all"]["change"] == "0.2000" and low["after"]["all"]["change"] == "-0.2500"
    assert today["now"] and today["pe"] == "9.9" and today["pb"] is None and today["after"] is None
    assert today["month_pe"]["month"] == "2026-12" and today["before"]["ex_vin"]["tickers"] == 1
    assert out["under"]["year"] == 2022 and [r["symbol"] for r in out["under"]["rows"]] == ["AAA"]


def test_without_an_index_it_says_so(tmp_path):
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    assert call(c, clock, "GET", URL).json() == {"rows": [], "under": None, "reason": "no_index"}


def test_tickers_from_hnx_are_left_out_of_every_row_and_counted(tmp_path):
    import json
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    seed(tmp_path)
    before = call(c, clock, "GET", URL).json()
    assert before["joined_out"] == 0
    for store in (IndexHistoryStore(tmp_path / "index-history"), PriceHistoryStore(tmp_path)):
        store.save("SHS", {**store.read("AAA"), "symbol": "SHS"})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"joined": {"SHS": "2026-12-28"}}}), encoding="utf-8")
    from investment_agent.services import cheap_moments
    cheap_moments._CACHE.clear()
    assert call(c, clock, "GET", URL).json() == {**before, "joined_out": 1}
