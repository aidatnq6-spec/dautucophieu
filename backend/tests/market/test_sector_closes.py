import json

from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.sector_closes import read_sector_closes


def test_closes_come_with_the_sector_and_an_unreadable_file_is_left_out(tmp_path):
    assert read_sector_closes(tmp_path) == ({}, {})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": ["AAA", "BBB", "CCC"], "icb_codes": {"AAA": "8300", "BBB": "8300", "CCC": "1"},
                                                                        "icb_names": {"8300": "Ngân hàng"}}}), encoding="utf-8")
    PriceHistoryStore(tmp_path).save("AAA", {"closes": [["2026-12-18", "10"]]})
    (tmp_path / "price-history" / "BBB.json").write_text("{", encoding="utf-8")
    assert read_sector_closes(tmp_path) == ({"AAA": [["2026-12-18", "10"]]}, {"AAA": "Ngân hàng", "BBB": "Ngân hàng", "CCC": "1"})
