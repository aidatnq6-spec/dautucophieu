"""Sáu nhóm cổ phiếu over HTTP. Synthetic figures."""

from investment_agent.market.fundamentals import FundamentalsStore

from signed_client import call
from test_deposit_book_route import client

PATH = "/internal/stock-groups"


def test_the_holding_and_the_watched_are_placed_with_their_figures(tmp_path):
    year = lambda p: {"profit": str(p), "revenue": "1000", "total_assets": "2000", "equity": "500", "cfo": "100", "dividends_paid": "-60"}  # noqa: E731
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "annual": {str(y): year(100) for y in range(2015, 2027)}})
    (tmp_path / "market-symbols.txt").write_text("FPT\nHPG\n", encoding="utf-8")
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    row = next(r for r in body["rows"] if r["id"] == "defensive")
    assert [(s["symbol"], s["held"], s["year"]) for s in row["stocks"]] == [("FPT", True, 2026)]
    assert body["held"]["groups"]["defensive"] == "1.0000" and body["unread"] == ["HPG"]
