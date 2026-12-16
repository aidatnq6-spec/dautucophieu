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


def test_a_ticker_multiple_beyond_the_groups_tukey_fences_is_flagged_owner_16_12_2026():
    """Bội số lệch ngành: the ticker's own VNDirect P/E, P/B against the fences of its peers' positive multiples (outliers included)."""
    multiples = {s: {"pe": pe, "pb": pb, "date": "2026-12-15"} for s, pe, pb in
                 (("AAA", "8", "1"), ("BBB", "9", "1.2"), ("CCC", "10", "1.4"), ("DDD", "11", "1.6"), ("EEE", "12", None))}
    peers = ["AAA", "BBB", "CCC", "DDD", "EEE"]
    high = peer_multiples(peers, {**multiples, "ZZZ": {"pe": "30", "pb": "1.3"}}, group="Thép (ICB cấp 4)", own="ZZZ")
    # on the log scale (owner, 16/12/2026): P/E 8–12, ln Q1 = ln 9, ln Q3 = ln 11, fences 9 ÷ (11/9)^1.5 = 6.6607 and 11 × (11/9)^1.5 = 14.8634
    assert high["gap_pe"] == {"own": Decimal("30"), "median": Decimal("10"), "low": Decimal("6.6607"), "high": Decimal("14.8634"), "level": "high", "reason": None,
                              "roe": None, "roe_median": None, "spread": Decimal("1.2222"), "dispersed": False, "profit_ratio": None}
    assert high["gap_pb"]["level"] == "within"
    low = peer_multiples(peers, {**multiples, "ZZZ": {"pe": "5", "pb": "-1"}}, group=None, own="ZZZ")
    assert low["gap_pe"]["level"] == "low"
    assert low["gap_pb"] == {"own": None, "median": Decimal("1.3"), "low": Decimal("0.8082"), "high": Decimal("2.0535"), "level": None,
                             "reason": "P/B của mã không dương", "roe": None, "roe_median": None,
                             "spread": Decimal("1.2609"), "dispersed": False, "profit_ratio": None}
    few = peer_multiples(["AAA", "BBB", "CCC"], {**multiples, "ZZZ": {"pe": "30"}}, group=None, own="ZZZ")
    assert few["gap_pe"]["level"] is None and few["gap_pe"]["reason"] == "Cần ít nhất 4 mã cùng nhóm có P/E dương để dựng rào Tukey (có 3)"
    assert few["gap_pb"]["reason"] == "Chưa có P/B VNDirect của mã"


def test_a_high_pb_with_a_normal_pe_and_a_higher_roe_than_the_group_is_told_apart_owner_16_12_2026():
    """P/B ≈ P/E × ROE: P/B beyond the fences while P/E is within and the implied ROE (P/B ÷ P/E) beats the group's median is high_roe."""
    multiples = {s: {"pe": pe, "pb": pb} for s, pe, pb in
                 (("AAA", "8", "0.8"), ("BBB", "9", "0.9"), ("CCC", "10", "1"), ("DDD", "11", "1.1"), ("EEE", "12", "1.2"))}
    peers = ["AAA", "BBB", "CCC", "DDD", "EEE"]  # implied ROE 10% each
    out = peer_multiples(peers, {**multiples, "ZZZ": {"pe": "10", "pb": "3"}}, group=None, own="ZZZ")
    assert out["gap_pe"]["level"] == "within" and out["gap_pb"]["level"] == "high_roe"
    assert out["gap_pb"]["roe"] == Decimal("0.3") and out["gap_pb"]["roe_median"] == Decimal("0.1")
    expensive = peer_multiples(peers, {**multiples, "ZZZ": {"pe": "30", "pb": "3"}}, group=None, own="ZZZ")
    assert expensive["gap_pe"]["level"] == "high" and expensive["gap_pb"]["level"] == "high"  # P/E high too: still high
    low_roe = {**multiples, "AAA": {"pe": "4", "pb": "2"}, "BBB": {"pe": "4", "pb": "2"}, "CCC": {"pe": "4", "pb": "2"}, "ZZZ": {"pe": "10", "pb": "3"}}
    # peers' implied ROE median 50% > 30%: the high P/B is not explained by ROE
    assert peer_multiples(peers, low_roe, group=None, own="ZZZ")["gap_pb"]["level"] in ("high", "within")
    assert peer_multiples(peers, {**multiples, "ZZZ": {"pe": "10", "pb": "1"}}, group=None, own="ZZZ")["gap_pb"]["roe"] is None


def test_a_widely_spread_group_gives_a_label_instead_of_a_level_owner_16_12_2026():
    """Q3/Q1 of the peers' positive multiple above 3: the comparison is labelled unreliable and no level is given; the peer median stays."""
    wide = {s: {"pe": pe, "pb": "1"} for s, pe in (("AAA", "4"), ("BBB", "5"), ("CCC", "10"), ("DDD", "20"), ("EEE", "25"))}
    out = peer_multiples(["AAA", "BBB", "CCC", "DDD", "EEE"], {**wide, "ZZZ": {"pe": "60", "pb": "1"}}, group=None, own="ZZZ")
    gap = out["gap_pe"]  # Q1 5, Q3 20: 4 times
    assert gap["level"] is None and gap["spread"] == Decimal("4") and gap["dispersed"] is True
    assert gap["reason"] == "Nhóm phân tán rộng (Q3/Q1 = 4 lần, trên 3): so sánh P/E kém tin cậy"
    assert out["pe"] and out["spread_pe"] == Decimal("4")  # the peer method keeps its median, with the spread beside it
    assert out["gap_pb"]["dispersed"] is False and out["gap_pb"]["spread"] == Decimal("1")


def test_a_high_pe_on_a_sunken_four_quarter_profit_is_told_apart_owner_16_12_2026():
    """P/E beyond the fences while the parent profit of the last four quarters is under half its three-year average: high_drop."""
    multiples = {s: {"pe": pe, "pb": "1"} for s, pe in (("AAA", "8"), ("BBB", "9"), ("CCC", "10"), ("DDD", "11"), ("EEE", "12"))}
    peers = ["AAA", "BBB", "CCC", "DDD", "EEE"]
    own = {**multiples, "ZZZ": {"pe": "80", "pb": "1"}}
    out = peer_multiples(peers, own, group=None, own="ZZZ", profit_ratio=Decimal("0.19"))
    assert out["gap_pe"]["level"] == "high_drop" and out["gap_pe"]["profit_ratio"] == Decimal("0.19")
    assert peer_multiples(peers, own, group=None, own="ZZZ", profit_ratio=Decimal("0.95"))["gap_pe"]["level"] == "high"
    assert peer_multiples(peers, own, group=None, own="ZZZ")["gap_pe"]["level"] == "high"  # no profit figures: as before


def test_profit_ratio_is_the_last_four_quarters_over_the_three_year_average(tmp_path):
    import json
    from investment_agent.market.sector_compare import profit_ratio
    B = 10 ** 9
    years = {"2023": {"npat_parent": str(2000 * B)}, "2024": {"npat_parent": str(3000 * B)}, "2025": {"npat_parent": str(1000 * B)}}
    quarters = {"2025-Q4": {"npat_parent": str(-500 * B)}, "2026-Q1": {"npat_parent": str(200 * B)}, "2026-Q2": {"npat_parent": str(100 * B)},
                "2026-Q3": {"npat_parent": str(400 * B)}}
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"years": years, "quarters": quarters}), encoding="utf-8")
    assert profit_ratio(tmp_path, "VCB") == Decimal("0.1")  # 200 ÷ 2.000
    (tmp_path / "statements").mkdir()
    gap = {k: v for k, v in quarters.items() if k != "2026-Q1"}
    (tmp_path / "statements" / "AAA.json").write_text(json.dumps({"years": years, "quarters": gap}), encoding="utf-8")
    assert profit_ratio(tmp_path, "AAA") is None  # a quarter missing: no ratio
