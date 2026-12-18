from decimal import Decimal

from investment_agent.valuation.wacc import unlevered_beta, wacc

B = 10 ** 9


def q(st=None, lt=None, equity=None, interest=None):
    row = {}
    for key, value in (("st_debt", st), ("lt_debt", lt), ("equity", equity), ("interest", interest)):
        if value is not None:
            row[key] = str(value * B)
    return row


def five(latest, year_ago, interest=(100, 100, 100, 100)):
    """Quarters 2025-Q3 .. 2026-Q3: the year-ago balance, then three quarters of interest, then the latest balance."""
    return {"2025-Q3": q(**year_ago), "2025-Q4": q(interest=interest[0]), "2026-Q1": q(interest=interest[1]),
            "2026-Q2": q(interest=interest[2]), "2026-Q3": q(**latest, interest=interest[3])}


def test_unlevered_beta_matches_the_lessons_hsg_and_hpg():
    # CGBA 3.2.2b: HSG β 1,5232, vay 8.469 / vốn chủ 6.150 → 0,7247; HPG β 1,4424, 42.665 / 52.580 → 0,8746 (T = 20%)
    assert unlevered_beta(Decimal("1.5231608849602729"), Decimal(8469), Decimal(6150)).quantize(Decimal("0.0001")) == Decimal("0.7247")
    assert unlevered_beta(Decimal("1.4423563777495176"), Decimal(42665), Decimal(52580)).quantize(Decimal("0.0001")) == Decimal("0.8746")


def test_wacc_weights_book_debt_and_equity_with_the_actual_cost_of_debt():
    # debt 400 + 600 = 1.000, equity 1.000 → 50/50; interest 4 × 20 = 80 on average debt (1.000 + 600) / 2 = 800 → Kd 10%
    out = wacc(quarters=five({"st": 400, "lt": 600, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20)),
               rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert out["quy"] == "2026-Q3" and out["reason"] is None
    assert out["kd_thuc_te"] == "0.1" and out["kd"] == "0.1" and out["kd_la_rf"] is False
    assert out["ty_le_no"] == "0.5" and out["thue"] == "0.2" and out["ke"] == "0.1421"
    assert out["wacc"] == "0.1111"  # 0,5 × 10% × 0,8 + 0,5 × 14,21% = 4% + 7,105%
    assert out["beta_khong_no"] == "0.6667"  # 1,2 ÷ (1 + 0,8 × 1)
    assert out["no_vay"] == str(1000 * B) and out["von_chu"] == str(1000 * B) and out["lai_vay_4_quy"] == str(80 * B)


def test_an_actual_cost_of_debt_below_the_bond_yield_takes_the_bond_yield():
    out = wacc(quarters=five({"st": 1000, "equity": 1000}, {"st": 1000, "equity": 1000}, (5, 5, 5, 5)), rf="4.45", beta="1", ke="0.1258", market_cap=str(1000 * B))
    assert out["kd_thuc_te"] == "0.02" and out["kd"] == "0.0445" and out["kd_la_rf"] is True
    assert out["wacc"] == "0.0807"  # 0,5 × 4,45% × 0,8 + 0,5 × 12,58% = 1,78% + 6,29%


def test_no_borrowing_in_either_quarter_makes_wacc_the_cost_of_equity():
    out = wacc(quarters=five({"equity": 1000}, {"equity": 900}, (0, 0, 0, 0)), rf="4.45", beta="0.8", ke="0.1095", market_cap=str(1000 * B))
    assert out["wacc"] == "0.1095" and out["kd"] is None and out["ty_le_no"] == "0" and out["beta_khong_no"] == "0.8"


def test_missing_figures_give_a_reason_and_no_number():
    full = five({"st": 400, "equity": 1000}, {"st": 400, "equity": 900}, (5, 5, 5, 5))
    assert wacc(quarters=None, rf="4.45", beta="1", ke="0.12")["reason"] == "Chưa có báo cáo theo quý (chỉ doanh nghiệp thường)"
    no_ke = wacc(quarters=full, rf=None, beta=None, ke=None)  # no Rf: the actual cost of debt stands, without a floor
    assert no_ke["wacc"] is None and no_ke["reason"] == "Chưa có Ke (thiếu Rf, beta hoặc ERP)" and no_ke["kd"] == "0.05"
    assert no_ke["beta_khong_no"] is None and no_ke["ty_le_no_so_sach"] == "0.2857" and no_ke["ty_le_no"] is None  # 400 ÷ 1.400
    negative = five({"st": 400, "equity": -5}, {"st": 400, "equity": 900})
    assert wacc(quarters=negative, rf="4.45", beta="1", ke="0.12")["reason"] == "Vốn chủ quý 30/09/2026 âm: không tính được tỷ trọng"
    gap = {k: v for k, v in full.items() if k != "2025-Q3"}
    assert wacc(quarters=gap, rf="4.45", beta="1", ke="0.12")["reason"] == "Thiếu quý 30/09/2025 để tính nợ vay bình quân"
    hole = {**full, "2026-Q1": {}}
    assert wacc(quarters=hole, rf="4.45", beta="1", ke="0.12")["reason"] == "Thiếu chi phí lãi vay quý 31/03/2026"
    reversed_ = five({"st": 400, "equity": 1000}, {"st": 400, "equity": 900}, (-50, 10, 10, 10))
    assert wacc(quarters=reversed_, rf="4.45", beta="1", ke="0.12")["reason"] == "Chi phí lãi vay 4 quý không dương mà vẫn có vay"


def test_roic_below_wacc_destroys_value_the_lessons_rule_owner_16_12_2026():
    from investment_agent.valuation.wacc import value_spread
    w = {"quy": "2026-Q3", "wacc": "0.0861", "reason": None}
    below = value_spread(w, {"2026-06-30": {"ROIC_TR_AVG4Q": "0.2"}, "2026-09-30": {"ROIC_TR_AVG4Q": "0.0634"}})
    assert below["roic"] == "0.0634" and below["wacc"] == "0.0861" and below["chenh_lech"] == "-0.0227" and below["huy_gia_tri"] is True
    assert below["ly_do"] is None and below["quy"] == "2026-Q3"
    assert below["cau"] == "ROIC thấp hơn WACC: mỗi đồng vốn đầu tư thêm làm giảm giá trị doanh nghiệp."
    above = value_spread(w, {"2026-09-30": {"ROIC_TR_AVG4Q": "0.0861"}})
    assert above["huy_gia_tri"] is False and above["chenh_lech"] == "0"
    assert above["cau"] == "ROIC không thấp hơn WACC: doanh nghiệp tạo ra giá trị trên vốn đầu tư."


def test_roic_against_wacc_needs_both_in_the_same_quarter():
    from investment_agent.valuation.wacc import value_spread
    w = {"quy": "2026-Q3", "wacc": "0.0861", "reason": None}
    assert value_spread({"quy": "2026-Q3", "wacc": None, "reason": "Chưa có Ke (thiếu Rf, beta hoặc ERP)"}, {})["ly_do"] == \
        "Chưa có WACC: Chưa có Ke (thiếu Rf, beta hoặc ERP)"
    assert value_spread(w, None)["ly_do"] == "Chưa có ROIC 4 quý (VNDirect)"
    late = value_spread(w, {"2026-06-30": {"ROIC_TR_AVG4Q": "0.1"}})
    assert late["huy_gia_tri"] is None and late["ly_do"] == "ROIC mới tới quý 30/06/2026, WACC tính ở quý 30/09/2026"


def _years(fcff_parts):
    """Years whose FCFF = CFO + lãi vay × (1 − thuế/LNTT) + capex comes out at each given tỷ (thuế 0, lãi vay 0, capex 0)."""
    return {str(2023 + i): {"cfo": str(v * B), "capex": "0", "interest": "0", "pbt": str(100 * B), "tax": "0"} for i, v in enumerate(fcff_parts)}


def test_reverse_dcf_gives_the_growth_the_price_implies_and_a_sensitivity_grid_owner_16_12_2026():
    from investment_agent.valuation.wacc import reverse_dcf
    quarters = {"2026-Q3": {"st_debt": str(300 * B), "lt_debt": "0", "cash": str(100 * B), "st_investments": "0", "minority_equity": "0"}}
    out = reverse_dcf(years=_years([90, 100, 110]), quarters=quarters, wacc="0.10", market_cap=str(1800 * B), growth="0.05")
    # FCFF bình quân 100 tỷ; EV = 1.800 + 200 = 2.000 tỷ; g = (2.000 × 10% − 100) ÷ (2.000 + 100) = 4,76%
    assert out["fcff_binh_quan"] == str(100 * B) and out["ev_thi_truong"] == str(2000 * B) and out["tang_truong_ngam_dinh"] == "0.0476"
    assert out["nam"] == ["2023", "2024", "2025"] and out["reason"] is None
    grid = {(c["wacc"], c["tang_truong"]): c["lan_von_hoa"] for c in out["do_nhay"]}
    # WACC 10%, g 5%: EV = 100 × 1,05 ÷ 5% = 2.100; vốn chủ 1.900 ÷ 1.800 = 1,0556 lần
    assert grid[("0.1", "0.05")] == "1.0556" and len(out["do_nhay"]) == 9
    assert grid[("0.09", "0.06")] == "1.8519" and grid[("0.11", "0.04")] == "0.7143"  # (100 × 1,04 ÷ 7% − 200) ÷ 1.800


def test_reverse_dcf_says_why_it_does_not_apply():
    from investment_agent.valuation.wacc import reverse_dcf
    q = {"2026-Q3": {"st_debt": "0", "lt_debt": "0", "cash": "0", "st_investments": "0"}}
    assert reverse_dcf(years=_years([-50, 10, 20]), quarters=q, wacc="0.1", market_cap="1000", growth="0.05")["reason"] == \
        "FCFF bình quân 3 năm không dương: DCF không áp dụng"
    assert reverse_dcf(years=_years([10, 20]), quarters=q, wacc="0.1", market_cap="1000", growth="0.05")["reason"] == \
        "Cần FCFF của 3 năm gần nhất: mới có báo cáo của 2 năm"
    assert reverse_dcf(years=_years([10, 20, 30]), quarters=q, wacc=None, market_cap="1000", growth="0.05")["reason"] == "Chưa có WACC"
    assert reverse_dcf(years=_years([10, 20, 30]), quarters=q, wacc="0.1", market_cap=None, growth="0.05")["reason"] == "Chưa có vốn hóa VNDirect"


def test_reverse_dcf_names_each_year_without_fcff_and_why_owner_16_12_2026():
    """A loss year has no tax rate; a year VNDirect left without its main lines names them; never filled from the quarters."""
    from investment_agent.valuation.wacc import reverse_dcf
    q = {"2026-Q3": {"st_debt": "0", "lt_debt": "0", "cash": "0", "st_investments": "0"}}
    years = _years([10, 20, 30, 40])
    years["2023"] = {"share_premium": "5"}  # the annual report holds only side lines
    years["2024"]["pbt"] = str(-5 * B)  # a loss before tax: tax rate 0% (owner, 16/12/2026), not a gap
    years["2025"]["tax"] = str(200 * B)  # tax above profit before tax
    out = reverse_dcf(years=years, quarters=q, wacc="0.1", market_cap="1000", growth="0.05")
    assert out["nam"] == ["2024", "2025", "2026"]
    assert out["reason"] == "Cần FCFF của 3 năm gần nhất: năm 2025 thuế TNDN ÷ LNTT ngoài khoảng 0–100%"
    years = _years([10, 20, 30])
    years["2023"] = {"share_premium": "5"}
    assert reverse_dcf(years=years, quarters=q, wacc="0.1", market_cap="1000", growth="0.05")["reason"] == (
        "Cần FCFF của 3 năm gần nhất: năm 2023 báo cáo năm thiếu lưu chuyển tiền HĐKD, tiền chi mua sắm TSCĐ, chi phí lãi vay, "
        "thuế TNDN, LNTT")


def test_reverse_dcf_names_the_loss_years_taken_at_a_zero_tax_rate_owner_16_12_2026():
    from investment_agent.valuation.wacc import reverse_dcf
    q = {"2026-Q3": {"st_debt": "0", "lt_debt": "0", "cash": "0", "st_investments": "0"}}
    years = _years([90, 100, 110])
    years["2024"].update(pbt=str(-5 * B), interest=str(10 * B))  # FCFF 2024 = 100 + 10 × (1 − 0) + 0 = 110
    out = reverse_dcf(years=years, quarters=q, wacc="0.1", market_cap=str(1800 * B), growth="0.05")
    assert out["reason"] is None and out["nam_lo"] == ["2024"] and out["fcff_binh_quan"] == "103333333333"


def test_reverse_dcf_adds_up_four_quarters_for_a_year_whose_annual_lines_are_missing_owner_16_12_2026():
    """Only for DCF ngược, only when the annual report lacks a line and all four quarters hold every FCFF line; the year is named."""
    from investment_agent.valuation.wacc import reverse_dcf
    years = _years([90, 100, 110])
    years["2023"] = {"share_premium": "5"}
    quarter = {"cfo": str(25 * B), "capex": "0", "interest": "0", "pbt": str(30 * B), "tax": "0"}  # 4 × 25 = 100 tỷ
    q = {**{f"2023-Q{i}": dict(quarter) for i in (1, 2, 3, 4)},
         "2026-Q3": {"st_debt": "0", "lt_debt": "0", "cash": "0", "st_investments": "0"}}
    out = reverse_dcf(years=years, quarters=q, wacc="0.1", market_cap=str(1800 * B), growth="0.05")
    assert out["reason"] is None and out["nam_cong_quy"] == ["2023"] and out["fcff_binh_quan"] == str(Decimal(310 * B) // 3 + 0)
    del q["2023-Q4"]["cfo"]  # a quarter short of a line: still missing, said as the annual lines stand
    gap = reverse_dcf(years=years, quarters=q, wacc="0.1", market_cap=str(1800 * B), growth="0.05")
    assert gap["reason"].startswith("Cần FCFF của 3 năm gần nhất: năm 2023 báo cáo năm thiếu") and gap["nam_cong_quy"] == []


def test_a_first_loan_in_the_latest_quarter_takes_the_bond_yield_as_kd_owner_16_12_2026():
    """No borrowing the same quarter a year ago and no interest yet: Kd = Rf (the max(actual, Rf) rule), named as a new loan."""
    out = wacc(quarters=five({"st": 250, "equity": 1000}, {"equity": 900}, (0, 0, 0, 0)), rf="4.45", beta="1", ke="0.1258", market_cap=str(1000 * B))
    assert out["vay_moi"] is True and out["kd_la_rf"] is True and out["kd"] == "0.0445" and out["kd_thuc_te"] is None
    assert out["reason"] is None and out["wacc"] == "0.1078"  # 0,2 × 4,45% × 0,8 + 0,8 × 12,58% = 0,712% + 10,064%
    no_rf = wacc(quarters=five({"st": 250, "equity": 1000}, {"equity": 900}, (0, 0, 0, 0)), rf=None, beta="1", ke="0.1258", market_cap=str(1000 * B))
    assert no_rf["reason"] == "Vay mới trong năm, chưa có lãi vay và chưa có Rf để lấy làm Kd"
    held = five({"st": 400, "equity": 1000}, {"st": 400, "equity": 900}, (0, 0, 0, 0))  # borrowing a year ago too: still a gap
    assert wacc(quarters=held, rf="4.45", beta="1", ke="0.12")["reason"] == "Chi phí lãi vay 4 quý không dương mà vẫn có vay"


def test_dcf_carries_the_reason_wacc_is_missing():
    import json
    from investment_agent.market.cost_of_capital import cost_of_capital
    from pathlib import Path
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        root = Path(d); (root / "statements").mkdir()
        quarters = five({"st": 400, "equity": 1000}, {"st": 400, "equity": 900}, (-50, 10, 10, 10))
        (root / "statements" / "AAA.json").write_text(json.dumps({"symbol": "AAA", "quarters": quarters, "years": _years([10, 20, 30])}), encoding="utf-8")
        dcf = cost_of_capital(root, "AAA", rf="4.45", beta="1", ke="0.12")["dcf"]
        assert dcf["reason"] == "Chưa có WACC: Chi phí lãi vay 4 quý không dương mà vẫn có vay"


def test_debt_counts_convertible_bonds_and_preferred_shares_to_buy_back_owner_18_12_2026():
    # CGBA buổi 5 mục 5: every interest-bearing debt; VNDirect keeps 13343 and 13346 outside long-term borrowing (13340)
    latest = {**q(st=400, lt=400, equity=1000, interest=20), "convertible_bonds": str(150 * B), "redeemable_preferred": str(50 * B)}
    quarters = five({"st": 400, "lt": 400, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20))
    quarters["2026-Q3"] = latest
    out = wacc(quarters=quarters, rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert out["no_vay"] == str(1000 * B) and out["ty_le_no"] == "0.5"  # 400 + 400 + 150 + 50
    assert out["kd_thuc_te"] == "0.1"  # 80 on (1.000 + 600) / 2


def test_reverse_dcf_net_debt_counts_convertible_bonds_and_preferred_shares_to_buy_back_owner_18_12_2026():
    from investment_agent.valuation.wacc import reverse_dcf
    years = _years([100, 100, 100])
    base = {"st_debt": str(100 * B), "lt_debt": str(100 * B), "cash": str(50 * B), "st_investments": "0"}
    plain = reverse_dcf(years=years, quarters={"2026-Q3": base}, wacc="0.1", market_cap=str(1000 * B), growth="0.03")
    more = reverse_dcf(years=years, quarters={"2026-Q3": {**base, "convertible_bonds": str(30 * B), "redeemable_preferred": str(20 * B)}},
                       wacc="0.1", market_cap=str(1000 * B), growth="0.03")
    assert plain["no_rong"] == str(150 * B) and more["no_rong"] == str(200 * B)


def test_wacc_weighs_equity_at_its_market_value_and_shows_the_book_one_owner_18_12_2026():
    # CGBA buổi 5 mục 4.2: E = shares × today's price (VNDirect market cap), D at book. Debt 1.000, book equity 1.000, market cap 3.000:
    # market weights 25/75 → 0,25 × 10% × 0,8 + 0,75 × 14,21% = 12,66%; book weights 50/50 → 11,11%
    out = wacc(quarters=five({"st": 400, "lt": 600, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20)),
               rf="4.45", beta="1.2", ke="0.1421", market_cap=str(3000 * B))
    assert out["von_hoa"] == str(3000 * B) and out["ty_le_no"] == "0.25" and out["ty_le_von_chu"] == "0.75" and out["wacc"] == "0.1266"
    assert out["ty_le_no_so_sach"] == "0.5" and out["wacc_so_sach"] == "0.1111"
    assert "giá thị trường" in out["luu_y"]


def test_without_a_market_cap_wacc_says_so_and_keeps_the_book_one_owner_18_12_2026():
    out = wacc(quarters=five({"st": 400, "lt": 600, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20)),
               rf="4.45", beta="1.2", ke="0.1421", market_cap=None)
    assert out["wacc"] is None and out["reason"] == "Chưa có vốn hóa VNDirect để tính tỷ trọng theo giá thị trường"
    assert out["wacc_so_sach"] == "0.1111"


def test_the_base_rate_is_the_12_month_deposit_rate_and_the_company_spread_is_the_rest_owner_18_12_2026():
    # CGBA buổi 5 mục 5.1: lãi suất vay = lãi suất tiền gửi bình quân 12 tháng + spread; tiền gửi 5,64% (18/12/2026); Kd thực tế 10% → spread 4,36%
    quarters = five({"st": 400, "lt": 600, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20))
    out = wacc(quarters=quarters, rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B), base_rate="5.64", base_date="2026-12-18")
    assert out["lai_suat_nen"] == "0.0564" and out["ngay_lai_suat_nen"] == "2026-12-18" and out["spread_ngam_dinh"] == "0.0436"
    assert out["kd"] == "0.1" and out["wacc"] == "0.1111"  # the floor stays Rf (owner, 18/12/2026): nothing else moves
    low = wacc(quarters=five({"st": 1000, "equity": 1000}, {"st": 1000, "equity": 1000}, (10, 10, 10, 10)), rf="4.45", beta="1", ke="0.12",
               market_cap=str(1000 * B), base_rate="5.64", base_date="2026-12-18")
    assert low["kd_thuc_te"] == "0.04" and low["spread_ngam_dinh"] == "-0.0164"  # below the base rate, as HPG's 4% in the lesson
    none = wacc(quarters=quarters, rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert none["lai_suat_nen"] is None and none["spread_ngam_dinh"] is None


def test_kd_takes_the_larger_of_interest_expense_and_interest_paid_owner_18_12_2026():
    # Interest capitalised into construction is paid but not expensed: 4 × 20 = 80 expensed, 4 × 30 = 120 paid on average debt 800
    quarters = five({"st": 400, "lt": 600, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20))
    for k in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"):
        quarters[k]["interest_paid"] = str(-30 * B)  # cash out, negative in the cash flow
    out = wacc(quarters=quarters, rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert out["kd_chi_phi"] == "0.1" and out["kd_tien_tra"] == "0.15" and out["kd_thuc_te"] == "0.15" and out["kd_theo_tien_tra"] is True
    assert out["kd"] == "0.15" and out["lai_vay_da_tra_4_quy"] == str(120 * B)
    for k in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"):
        quarters[k]["interest_paid"] = str(-10 * B)  # interest accrued but not yet paid: the expense stands
    low = wacc(quarters=quarters, rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert low["kd_thuc_te"] == "0.1" and low["kd_tien_tra"] == "0.05" and low["kd_theo_tien_tra"] is False
    del quarters["2026-Q1"]["interest_paid"]  # a quarter without the line: the expense alone, as before
    gap = wacc(quarters=quarters, rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert gap["kd_thuc_te"] == "0.1" and gap["kd_tien_tra"] is None and gap["kd_theo_tien_tra"] is False


def test_wacc_gives_the_short_term_share_of_debt_owner_18_12_2026():
    # 14 of 41 companies borrow below the 12-month deposit rate, their debt a median 98% short-term against 46% for the rest: the share
    # is shown beside the base rate. Short 400 of 1.000 → 0,4; all short → 1; no debt → none.
    out = wacc(quarters=five({"st": 400, "lt": 600, "equity": 1000}, {"st": 300, "lt": 300, "equity": 900}, (20, 20, 20, 20)),
               rf="4.45", beta="1.2", ke="0.1421", market_cap=str(1000 * B))
    assert out["ty_le_vay_ngan_han"] == "0.4"
    short = wacc(quarters=five({"st": 1000, "equity": 1000}, {"st": 1000, "equity": 1000}, (10, 10, 10, 10)), rf="4.45", beta="1", ke="0.12")
    assert short["ty_le_vay_ngan_han"] == "1"
    none = wacc(quarters=five({"equity": 1000}, {"equity": 1000}, (0, 0, 0, 0)), rf="4.45", beta="1", ke="0.12")
    assert none["ty_le_vay_ngan_han"] is None
