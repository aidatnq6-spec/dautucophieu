from investment_agent.market.sector_compare import sector_beta, sector_unlevered_beta

Q = "2026-09-30"


def test_the_sectors_unlevered_beta_is_weighted_by_market_cap_as_in_the_lesson():
    # CGBA 3.2.2b: HSG β 1,5232, D/E 1,3771, vốn hóa 6.758; HPG β 1,4424, D/E 0,8114, vốn hóa 96.417 → β không đòn bẩy ngành 0,8648
    peers = [("1.5231608849602729", "1.3770731707317072", "6758"), ("1.4423563777495176", "0.81143020159756563", "96417")]
    assert str(sector_unlevered_beta(peers).quantize(__import__("decimal").Decimal("0.0001"))) == "0.8648"


def _inputs():
    rows = {"AAA": {"DEBT_TO_EQUITY_AQ": "1.3770731707317072"}, "BBB": {"DEBT_TO_EQUITY_AQ": "0.81143020159756563"},
            "CCC": {"DEBT_TO_EQUITY_AQ": "0.5"}, "DDD": {"DEBT_TO_EQUITY_AQ": "-2"}, "EEE": {}}
    betas = {"AAA": {"beta": "1.5231608849602729", "date": Q}, "BBB": {"beta": "1.4423563777495176", "date": Q},
             "CCC": {"beta": "1", "date": Q}, "DDD": {"beta": "1", "date": Q}, "EEE": {"beta": "1", "date": Q}, "KKK": {"beta": "0.9", "date": Q}}
    caps = {"AAA": {"value": "6758"}, "BBB": {"value": "96417"}, "CCC": {"value": "0"}, "DDD": {"value": "500"}, "EEE": {"value": "500"}}
    return rows, betas, caps


def test_the_ticker_gets_the_sector_beta_relevered_on_its_own_debt_to_equity_owner_16_12_2026():
    rows, betas, caps = _inputs()
    rows["CCC"]["DEBT_TO_EQUITY_AQ"] = "0.5"
    caps["CCC"] = {"value": "1"}  # a third peer with almost no weight keeps the lesson's 0,8648
    out = sector_beta("KKK", Q, {"DEBT_TO_EQUITY_AQ": "1"}, rows, betas, caps)
    # DDD (negative equity) and EEE (no D/E) left out; relevered at D/E 1: 0,8648 × (1 + 0,8 × 1) = 1,5566 as in the lesson
    assert out["so_doanh_nghiep"] == 3 and out["beta_khong_no_nganh"] == "0.8648" and out["beta_theo_nganh"] == "1.5566"
    assert out["beta_rieng"] == "0.9" and out["de"] == "1" and out["ly_do"] is None and out["quy"] == Q


def test_sector_beta_says_why_it_is_missing():
    rows, betas, caps = _inputs()
    assert sector_beta("KKK", Q, {}, {"AAA": rows["AAA"]}, betas, caps)["ly_do"] == "Dưới 3 doanh nghiệp cùng ngành có beta, vốn hóa và vay ÷ vốn chủ"
    no_de = sector_beta("KKK", Q, {}, {**rows, "CCC": {"DEBT_TO_EQUITY_AQ": "0.5"}}, betas, {**caps, "CCC": {"value": "100"}})
    assert no_de["beta_khong_no_nganh"] is not None and no_de["beta_theo_nganh"] is None
    assert no_de["ly_do"] == "KKK chưa có vay ÷ vốn chủ quý 30/09/2026 (hoặc vốn chủ âm) để tái đòn bẩy"
