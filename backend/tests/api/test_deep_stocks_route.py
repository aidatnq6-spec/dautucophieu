import json
from datetime import date, datetime, timedelta

from investment_agent.domain import deep_stocks as domain
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_cheap_moments_route import forget_index
from test_history_stats_route import client  # today is 15/1/2027

URL = "/internal/history-stats/deep-stocks"


def test_nothing_stored_says_which_part_is_missing(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", URL).json() == {"reason": "no_prices"}
    assert call(c, clock, "GET", f"{URL}/AAA").json() == {"reason": "no_prices"}
    assert call(c, clock, "GET", f"{URL}/A-A").status_code == 400


def test_the_board_and_a_tickers_line_read_the_stored_closes(tmp_path, monkeypatch):
    monkeypatch.setattr(domain.deep_stocks, "__kwdefaults__", {"min_tickers": 1})
    c, clock = client(tmp_path)
    forget_index(tmp_path)
    days = [date(2027, 1, 14) - timedelta(days=i) for i in range(600)][::-1]
    level = [1000] * 250 + [840] * 5 + [1000] * 344 + [800]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(v)) for d, v in zip(days, level)])
    store = PriceHistoryStore(tmp_path)
    for s in ("AAA", "HNX"):
        store.save(s, {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": [[d.isoformat(), str(v)] for d, v in zip(days, [10] * 250 + [6, 4] + [9] * 347 + [5])]})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"joined": {"HNX": "2026-12-28"}}}), encoding="utf-8")
    out = call(c, clock, "GET", URL).json()
    group = next(g for g in out["once"]["groups"] if g["group"] == "from30")
    assert out["reason"] is None and group == {"group": "from30", "buys": 1, "median": 0.5, "up50": 1.0, "loss30": 1.0}
    line = call(c, clock, "GET", f"{URL}/aaa").json()
    assert (line["fall"], line["group"], line["loss30"], line["index"]) == (-0.4444, "from30", 1.0, -0.2)
    assert call(c, clock, "GET", f"{URL}/HNX").json() == {"reason": "short"}
