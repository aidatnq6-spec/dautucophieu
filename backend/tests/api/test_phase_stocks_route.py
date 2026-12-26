"""Cổ phiếu của bạn theo pha kinh tế over HTTP. Synthetic figures."""

import json

from investment_agent.market.beta import BetaStore

from signed_client import call
from test_deposit_book_route import client

PATH = "/internal/phase-stocks"


def test_the_holding_is_placed_by_its_sector_and_beta(tmp_path):
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "t", "listing": {"symbols": ["FPT"], "icb_codes": {"FPT": "9500"}, "icb_names": {"9500": "Công nghệ Thông tin"}}}),
                                                encoding="utf-8")
    BetaStore(tmp_path).save({"values": {"FPT": {"beta": "0.9", "date": "2027-01-10"}}})
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    assert body["status"] == "ok" and body["now"] is None and body["unsorted"] == []
    assert body["phases"][0]["phase"] == "phục hồi" and body["phases"][0]["share"] == "1.0000" and body["phases"][0]["sectors"][0]["symbols"] == ["FPT"]
    assert body["beta"] == {"defensive": "1.0000", "aggressive": "0.0000", "missing": []}


def test_without_the_listing_the_ticker_is_named_as_unsorted(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    assert body["unsorted"] == ["FPT"] and body["phases"][0]["share"] == "0.0000"
