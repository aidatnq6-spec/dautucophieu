"""Tháp 5 tầng from the books. Synthetic figures."""

import json

from signed_client import call
from test_deposit_book_route import client, save_book
from test_property_book_route import save as save_property

PATH = "/internal/asset-tiers"


def test_without_the_tower_there_is_nothing_to_place(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", PATH).json() == {"status": "no_tower"}


def test_the_books_fill_the_tiers(tmp_path):
    c, clock = client(tmp_path)
    save_book(c, clock, reserve="0"), save_property(c, clock)
    body = call(c, clock, "GET", PATH).json()
    assert body["status"] == "ok" and body["reason"] == "no_vn30" and body["vn30_date"] is None
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    (tmp_path / "index-groups.json").write_text(json.dumps({"as_of": "2027-01-10", "groups": {"VN30": ["FPT"]}}), encoding="utf-8")
    body = call(c, clock, "GET", PATH).json()
    tiers = {t["tier"]: {p["id"]: p["amount"] for p in t["parts"]} for t in body["tiers"]}
    assert tiers[3] == {"rental": "1000000000", "deposit": "300000000", "cash": "110000000"} and list(tiers[4]) == ["vn30"] and tiers[5] == {}
    assert body["inverted"] is False and body["vn30_date"] == "2027-01-10"
