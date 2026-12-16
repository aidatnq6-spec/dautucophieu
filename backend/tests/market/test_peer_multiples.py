from decimal import Decimal

from investment_agent.market.sector_compare import peer_multiples, tukey


def test_tukey_drops_values_beyond_one_and_a_half_quartile_ranges_from_four_values_on():
    kept, removed = tukey([Decimal(v) for v in ("8", "9", "10", "11", "12", "95")])
    assert kept == [Decimal(v) for v in ("8", "9", "10", "11", "12")] and removed == 1
    few, none = tukey([Decimal("5"), Decimal("50"), Decimal("500")])  # under four values nothing is judged an outlier
    assert len(few) == 3 and none == 0


def test_peer_multiples_use_every_hose_peer_of_the_ticker_group_with_outliers_out_owner_16_12_2026():
    """P/E, P/B cùng ngành (CGBA bài 4.1.3): the whole HOSE group of So sánh ngành, VNDirect's multiples, outliers (VCB-like) left out."""
    multiples = {"AAA": {"pe": "8", "pb": "1.1", "date": "2026-12-15"}, "BBB": {"pe": "9", "pb": "1.2", "date": "2026-12-15"},
                 "CCC": {"pe": "10", "pb": "1.3", "date": "2026-12-15"}, "DDD": {"pe": "11", "pb": None, "date": "2026-12-15"},
                 "EEE": {"pe": "95", "pb": "1.4", "date": "2026-12-15"}, "FFF": {"pe": "-3", "pb": "0", "date": "2026-12-15"}, "KKK": {"pe": "7"}}
    out = peer_multiples(["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"], multiples, group="Thép (ICB cấp 4)")
    assert out["pe"] == [Decimal("8"), Decimal("9"), Decimal("10"), Decimal("11")] and out["removed_pe"] == 1  # 95 out; -3 not a multiple
    assert out["pb"] == [Decimal("1.1"), Decimal("1.2"), Decimal("1.3"), Decimal("1.4")] and out["removed_pb"] == 0
    assert out["group"] == "Thép (ICB cấp 4)" and out["date"] == "2026-12-15"
