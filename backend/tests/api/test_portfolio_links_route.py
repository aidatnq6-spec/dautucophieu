"""Cấu trúc danh mục over HTTP; the owner holds FPT, the clock reads 15/01/2027. Synthetic prices."""

import json
from datetime import date, datetime, timedelta
from math import sin

from investment_agent.market.beta import BetaStore
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_deposit_book_route import client as bare_client

DAYS = [date(2027, 1, 14) - timedelta(days=i) for i in range(200, -1, -1)]


def client(tmp_path):
    series, levels = SeriesStore(tmp_path / "trend-sources"), {"VNINDEX": 1000.0, "FPT": 50.0, "SSI": 30.0}
    points = {s: [] for s in levels}
    for i, d in enumerate(DAYS):
        for s, k in (("VNINDEX", 1), ("FPT", 1), ("SSI", 1.5)):
            levels[s] *= 1 + k * 0.01 * sin(i)
            points[s].append((datetime(d.year, d.month, d.day), f"{levels[s]:.6f}"))
    for s, p in points.items():
        series.upsert(f"{s}-1d", p)
    BetaStore(tmp_path).path.write_text(json.dumps({"values": {"FPT": {"beta": "0.90"}}}), encoding="utf-8")
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "annual": {}, "years": {}, "quarters": {}, "share_issues": [], "dividends": [{"date": "2026-06-01", "cash": "3000"}]})
    (tmp_path / "market-symbols.txt").write_text("FPT\nHPG\n", encoding="utf-8")
    return bare_client(tmp_path)


def test_what_is_held_and_what_a_change_would_do(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/portfolio-links").json()
    assert body["count"] == 1 and body["size"] == "few" and body["beta"]["portfolio"] == "0.90" and body["groups"]["unread"] == ["FPT"]
    changed = call(c, clock, "GET", "/internal/portfolio-links/whatif/cash/ssi/6000000").json()
    assert changed["after"]["count"] == 2 and changed["twins"] == [{"symbol": "FPT", "correlation": "1.00"}]
    assert changed["after"]["beta"]["rows"][1]["measured"] or changed["after"]["beta"]["rows"][0]["measured"]
    for path in ("CASH/CASH/1000", "FPT/SSI/999999999999", "CASH/ZZZ/1000", "CASH/SSI/-5", "CASH/SSI/abc"):
        assert call(c, clock, "GET", f"/internal/portfolio-links/whatif/{path}").status_code == 422
    assert call(c, clock, "GET", "/internal/portfolio-links/risk").json()["reason"] == "short"


def test_buying_what_moves_with_a_holding_is_told(tmp_path):
    c, clock = client(tmp_path)
    flags = {f["kind"]: f for f in call(c, clock, "GET", "/internal/buy-check/SSI/1000000").json()["flags"]}
    assert flags["twins"]["twins"] == [{"symbol": "FPT", "correlation": "1.00"}]
    assert "twins" not in {f["kind"] for f in call(c, clock, "GET", "/internal/buy-check/FPT/1000000").json()["flags"]}


def test_dividends_beside_the_deposit(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/dividend-deposit").json()
    (row,) = body["rows"]
    assert row["symbol"] == "FPT" and row["held"] and row["cash"] == "3000" and body["unread"] == ["HPG"] and body["deposit"]["rate"] == "0.05" and body["since"] == 2026


def test_the_two_questions_before_buying(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/buy-context/stock/fpt").json()
    assert body["market"]["phase"]["date"] == "2027-01-14" and body["market"]["pe"] is None and body["market"]["fx"] is None
    assert body["stock"]["symbol"] == "FPT" and body["stock"]["fair"] is None and body["stock"]["reason"]
    assert call(c, clock, "GET", "/internal/buy-context/stock/ZZZ").json()["stock"] is None
    assert call(c, clock, "GET", "/internal/buy-context/reached").json() == {"rows": [], "judged": 0, "unjudged": ["FPT"]}
