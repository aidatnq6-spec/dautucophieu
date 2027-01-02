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


def test_a_ticker_from_hnx_counts_from_the_day_it_joined_hose(tmp_path):
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"icb_codes": {"AAA": "1", "SHS": "1", "PVS": "1"}, "joined": {"SHS": "2026-12-28", "PVS": "2026-12-28"}}}),
                                                encoding="utf-8")
    store = PriceHistoryStore(tmp_path)
    for s in ("AAA", "SHS"):
        store.save(s, {"closes": [["2026-12-23", "11"], ["2026-12-28", "10"]]})
    store.save("PVS", {"closes": [["2026-12-23", "11"]]})  # no session on HOSE stored yet
    assert read_sector_closes(tmp_path)[0] == {"AAA": [["2026-12-23", "11"], ["2026-12-28", "10"]], "SHS": [["2026-12-28", "10"]]}


def test_what_is_worked_out_from_the_whole_floor_is_kept_until_a_price_file_changes(tmp_path, monkeypatch):
    from investment_agent.market import sector_closes
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"icb_codes": {"AAA": "1"}, "icb_names": {"1": "Ngân hàng"}}}), encoding="utf-8")
    store = PriceHistoryStore(tmp_path)
    store.save("AAA", {"closes": [["2024-12-31", "10"], ["2025-12-31", "12"]]})
    reads, real = [], sector_closes.read_sector_closes
    monkeypatch.setattr(sector_closes, "read_sector_closes", lambda d: reads.append(1) or real(d))
    for _ in range(3):
        returns, sectors = sector_closes.sector_year_returns(tmp_path)
        assert {y: round(v, 6) for y, v in returns["AAA"].items()} == {2025: 0.2} and sectors == {"AAA": "Ngân hàng"}
    assert len(reads) == 1
    store.save("AAA", {"closes": [["2024-12-31", "10"], ["2025-12-31", "12.50"]]})
    assert round(sector_closes.sector_year_returns(tmp_path)[0]["AAA"][2025], 6) == 0.25
    assert len(reads) == 2
