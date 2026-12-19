"""DCF ngược theo FCFE (CGBA buổi 6 phần 2, owner 19/12/2026): FCFE = CFO − capex + vay ròng, discounted at Ke."""

from investment_agent.valuation.fcfe import reverse_dcf_fcfe

B = 10 ** 9


def _years(parts):
    """Years whose FCFE = CFO + capex + tiền vay nhận được + tiền trả nợ gốc comes out at each given tỷ (capex −20, vay ròng +10)."""
    return {str(2023 + i): {"cfo": str((v + 10) * B), "capex": str(-20 * B), "borrow_in": str(50 * B), "borrow_out": str(-40 * B)}
            for i, v in enumerate(parts)}


Q = {"2026-Q3": {"minority_equity": "0"}}


def test_fcfe_gives_the_growth_the_price_implies_and_a_grid():
    out = reverse_dcf_fcfe(years=_years([90, 100, 110]), quarters=Q, ke="0.12", market_cap=str(1500 * B), growth="0.05")
    # FCFE bình quân 100 tỷ; g = (1.500 × 12% − 100) ÷ (1.500 + 100) = 5%
    assert out["fcfe_binh_quan"] == str(100 * B) and out["von_chu_thi_truong"] == str(1500 * B)
    assert out["tang_truong_ngam_dinh"] == "0.05" and out["reason"] is None and out["nam"] == ["2023", "2024", "2025"]
    assert out["ke"] == "0.12"
    grid = {(c["ke"], c["tang_truong"]): c["lan_von_hoa"] for c in out["do_nhay"]}
    assert len(grid) == 9 and grid[("0.12", "0.05")] == "1"  # 100 × 1,05 ÷ 7% = 1.500
    assert grid[("0.11", "0.06")] == "1.4133"  # 100 × 1,06 ÷ 5% = 2.120 ÷ 1.500
    assert grid[("0.13", "0.04")] == "0.7704"  # 100 × 1,04 ÷ 9% = 1.155,6 ÷ 1.500


def test_fcfe_counts_non_controlling_interests_beside_the_market_cap():
    q = {"2026-Q3": {"minority_equity": str(100 * B)}}
    out = reverse_dcf_fcfe(years=_years([90, 100, 110]), quarters=q, ke="0.12", market_cap=str(1500 * B), growth="0.05")
    # vốn chủ hợp nhất 1.600; g = (1.600 × 12% − 100) ÷ 1.700 = 5,41%; ô gốc (1.500 − 100) ÷ 1.500
    assert out["von_chu_thi_truong"] == str(1600 * B) and out["tang_truong_ngam_dinh"] == "0.0541"
    grid = {(c["ke"], c["tang_truong"]): c["lan_von_hoa"] for c in out["do_nhay"]}
    assert grid[("0.12", "0.05")] == "0.9333"


def test_fcfe_says_why_it_does_not_apply():
    assert reverse_dcf_fcfe(years=_years([-200, 10, 20]), quarters=Q, ke="0.1", market_cap="1000", growth="0.05")["reason"] == \
        "FCFE bình quân 3 năm không dương: DCF theo FCFE không áp dụng"
    assert reverse_dcf_fcfe(years=_years([10, 20]), quarters=Q, ke="0.1", market_cap="1000", growth="0.05")["reason"] == \
        "Cần FCFE của 3 năm gần nhất: mới có báo cáo của 2 năm"
    assert reverse_dcf_fcfe(years=_years([10, 20, 30]), quarters=Q, ke=None, market_cap="1000", growth="0.05")["reason"] == "Chưa có Ke"
    assert reverse_dcf_fcfe(years=_years([10, 20, 30]), quarters=Q, ke="0.1", market_cap=None, growth="0.05")["reason"] == \
        "Chưa có vốn hóa VNDirect"
    years = _years([10, 20, 30])
    years["2023"] = {"share_premium": "5"}
    assert reverse_dcf_fcfe(years=years, quarters=Q, ke="0.1", market_cap="1000", growth="0.05")["reason"] == (
        "Cần FCFE của 3 năm gần nhất: năm 2023 báo cáo năm thiếu lưu chuyển tiền HĐKD, tiền chi mua sắm TSCĐ, tiền vay nhận được, "
        "tiền trả nợ gốc vay")


def test_fcfe_adds_up_four_quarters_for_a_year_whose_annual_lines_are_missing():
    years = _years([90, 100, 110])
    years["2023"] = {"share_premium": "5"}
    quarter = {"cfo": str(25 * B), "capex": "0", "borrow_in": "0", "borrow_out": "0"}  # 4 × 25 = 100 tỷ
    q = {**{f"2023-Q{i}": dict(quarter) for i in (1, 2, 3, 4)}, **Q}
    out = reverse_dcf_fcfe(years=years, quarters=q, ke="0.12", market_cap=str(1500 * B), growth="0.05")
    assert out["reason"] is None and out["nam_cong_quy"] == ["2023"] and out["fcfe_binh_quan"] == str(310 * B // 3)
    del q["2023-Q4"]["borrow_in"]
    gap = reverse_dcf_fcfe(years=years, quarters=q, ke="0.12", market_cap=str(1500 * B), growth="0.05")
    assert gap["reason"].startswith("Cần FCFE của 3 năm gần nhất: năm 2023 báo cáo năm thiếu") and gap["nam_cong_quy"] == []


def test_fcfe_shows_each_year():
    out = reverse_dcf_fcfe(years=_years([90, 100, 110]), quarters=Q, ke="0.12", market_cap=str(1500 * B), growth="0.05")
    assert out["theo_nam"][0] == {"nam": "2023", "cfo": str(100 * B), "capex": str(-20 * B), "vay_rong": str(10 * B), "fcfe": str(90 * B)}
