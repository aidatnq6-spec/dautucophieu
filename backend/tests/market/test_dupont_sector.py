from decimal import Decimal

from investment_agent.market.sector_compare import dupont_vs_sector

Q = "2026-09-30"


def row(roe, margin, turnover, equity_to_assets, debt_to_equity="0.8"):
    return {"ROAE_TR_AVG4Q": roe, "NET_MARGIN_TR": margin, "APP_ASSET_TURNOVER_TR": turnover, "EQUITY_TO_ASSET_AQ": equity_to_assets,
            "DEBT_TO_EQUITY_AQ": debt_to_equity}


PEERS = {"PPA": row("0.10", "0.10", "0.5", "0.5"), "PPB": row("0.12", "0.12", "0.5", "0.5"), "PPC": row("0.08", "0.08", "0.5", "0.5")}


def test_roe_above_the_sector_mainly_on_leverage_gets_the_yellow_label_owner_22_12_2026():
    # Bài Phân tích DuPont: same margin and turnover as the median, but equity only 20% of assets (leverage 5 against 2)
    out = dupont_vs_sector("KKK", Q, row("0.25", "0.10", "0.5", "0.2", "2"), PEERS)
    assert out["chu_yeu"] == "đòn bẩy" and out["canh_bao"] is True
    by = {n["nhan_to"]: n for n in out["nhan_to"]}
    assert by["đòn bẩy"] == {"nhan_to": "đòn bẩy", "gia_tri": "5", "trung_vi": "2"} and by["biên ròng"]["trung_vi"] == "0.1"
    assert out["roe"] == "0.25" and out["roe_trung_vi"] == "0.1" and out["so_doanh_nghiep"] == 3
    # owner, 22/12/2026: how much of the liabilities is interest-bearing debt, debt ÷ equity over liabilities ÷ equity (assets ÷ equity − 1)
    assert out["vay_tren_no"] == "0.5" and out["vay_tren_no_trung_vi"] == "0.8"
    assert out["cau"] == ("ROE 4 quý 25% cao hơn trung vị ngành 10% chủ yếu nhờ đòn bẩy (5 lần, ngành 2 lần); vay chịu lãi chiếm 50% nợ phải trả "
                          "(ngành 80%), phần còn lại là nợ không chịu lãi như người mua trả trước, phải trả người bán.")
    assert out["nhan"].startswith("ROE nhờ đòn bẩy, nghiêng về nợ không chịu lãi")  # 50% of liabilities borrowed, the sector 80%


def test_roe_above_on_margin_has_no_label_and_below_names_the_weakest_factor():
    up = dupont_vs_sector("KKK", Q, row("0.20", "0.20", "0.5", "0.5"), PEERS)
    assert up["chu_yeu"] == "biên ròng" and up["canh_bao"] is False and up["nhan"] is None
    down = dupont_vs_sector("KKK", Q, row("0.05", "0.10", "0.25", "0.5"), PEERS)
    assert down["chu_yeu"] == "vòng quay tài sản" and down["canh_bao"] is False
    assert down["cau"] == "ROE 4 quý 5% thấp hơn trung vị ngành 10% chủ yếu do vòng quay tài sản (0,25 lần, ngành 0,5 lần)."


def test_a_loss_too_few_peers_or_a_missing_factor_says_why():
    loss = dupont_vs_sector("KKK", Q, row("-0.05", "-0.02", "0.5", "0.5"), PEERS)
    assert loss["chu_yeu"] is None and "lỗ" in loss["ly_do"]
    few = dupont_vs_sector("KKK", Q, row("0.2", "0.2", "0.5", "0.5"), {"PPA": PEERS["PPA"]})
    assert few["chu_yeu"] is None and "Dưới 3" in few["ly_do"]
    gap = dupont_vs_sector("KKK", Q, {"ROAE_TR_AVG4Q": "0.2"}, PEERS)
    assert gap["chu_yeu"] is None and "chưa có" in gap["ly_do"]
    assert Decimal(PEERS["PPA"]["NET_MARGIN_TR"]) == Decimal("0.10")


def test_the_debt_share_is_blank_without_debt_to_equity_and_left_out_of_a_margin_led_sentence():
    no_de = dupont_vs_sector("KKK", Q, {**row("0.25", "0.10", "0.5", "0.2"), "DEBT_TO_EQUITY_AQ": None}, PEERS)
    assert no_de["vay_tren_no"] is None and no_de["cau"].endswith("(5 lần, ngành 2 lần); chưa có nợ vay ÷ vốn chủ để tách phần vay chịu lãi.")
    margin_led = dupont_vs_sector("KKK", Q, row("0.20", "0.20", "0.5", "0.5"), PEERS)
    assert margin_led["vay_tren_no"] == "0.8" and "vay chịu lãi" not in margin_led["cau"]


def test_a_leverage_lead_mostly_on_non_interest_liabilities_gets_its_own_words_owner_22_12_2026():
    # debt 0.8 of 4 in liabilities per unit of equity: 20% interest-bearing, the sector 80%
    out = dupont_vs_sector("KKK", Q, row("0.25", "0.10", "0.5", "0.2", "0.8"), PEERS)
    assert out["canh_bao"] is True and out["nhan"].startswith("ROE nhờ đòn bẩy, nghiêng về nợ không chịu lãi")
    assert "người mua trả trước" in out["nhan"] and "doanh thu chưa thực hiện" in out["nhan"]
    borrowed = dupont_vs_sector("KKK", Q, row("0.25", "0.10", "0.5", "0.2", "3.6"), PEERS)  # 90% against 80%
    assert borrowed["nhan"].startswith("ROE nhờ đòn bẩy: vay nhiều hơn ngành")
    unknown = dupont_vs_sector("KKK", Q, {**row("0.25", "0.10", "0.5", "0.2"), "DEBT_TO_EQUITY_AQ": None}, PEERS)
    assert unknown["nhan"].startswith("ROE nhờ đòn bẩy: vay nhiều hơn ngành")  # no share to tell: the label as before
