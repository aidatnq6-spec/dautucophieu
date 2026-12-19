from investment_agent.valuation.optimal_structure import optimal_structure

# Damodaran's table for large non-financial firms, January 2026 (ratings.html)
TABLE = {"ngay_so_lieu": "January 2026", "bang": [{"tu": "-100000", "den": "0.199999", "hang": "D2/D", "spread": "0.19"}, {"tu": "0.2", "den": "0.649999", "hang": "C2/C", "spread": "0.16"}, {"tu": "0.65", "den": "0.799999", "hang": "Ca2/CC", "spread": "0.1261"}, {"tu": "0.8", "den": "1.249999", "hang": "Caa/CCC", "spread": "0.0885"}, {"tu": "1.25", "den": "1.499999", "hang": "B3/B-", "spread": "0.0509"}, {"tu": "1.5", "den": "1.749999", "hang": "B2/B", "spread": "0.0321"}, {"tu": "1.75", "den": "1.999999", "hang": "B1/B+", "spread": "0.0275"}, {"tu": "2", "den": "2.2499999", "hang": "Ba2/BB", "spread": "0.0184"}, {"tu": "2.25", "den": "2.49999", "hang": "Ba1/BB+", "spread": "0.0138"}, {"tu": "2.5", "den": "2.999999", "hang": "Baa2/BBB", "spread": "0.0111"}, {"tu": "3", "den": "4.249999", "hang": "A3/A-", "spread": "0.0089"}, {"tu": "4.25", "den": "5.499999", "hang": "A2/A", "spread": "0.0078"}, {"tu": "5.5", "den": "6.499999", "hang": "A1/A+", "spread": "0.007"}, {"tu": "6.5", "den": "8.499999", "hang": "Aa2/AA", "spread": "0.0055"}, {"tu": "8.50", "den": "100000", "hang": "Aaa/AAA", "spread": "0.004"}]}
bn = lambda x: str(int(x * 10 ** 9))  # noqa: E731


def _quarters(ebit, interest):
    return {k: {"pbt": bn((ebit - interest) / 4), "interest": bn(interest / 4)} for k in ("2020-Q1", "2020-Q2", "2020-Q3", "2020-Q4")}


def test_hpg_in_the_lesson_sits_by_the_bottom_of_a_flat_curve():
    """HPG 23/07/2021 (CGBA buổi 6 phần 2): D 54.141 tỷ, E 204.836 tỷ, β 1,181, Rf 2,16%, ERP 7,4%, spread quốc gia 1,47%; EBIT 17.549 tỷ."""
    o = optimal_structure(quarters=_quarters(17549, 2191), debt=bn(54141), market_cap=bn(204836), beta="1.181", rf="2.16", erp="7.4",
                          country_spread="0.0147", table=TABLE)
    assert o["ly_do"] is None and o["quy"] == "2020-Q4" and o["ngay_bang"] == "January 2026"
    assert o["ty_le_no_hien_tai"] == "0.2091" and o["hang_hien_tai"] == "Aa2/AA"
    lvl = {r["ty_le_no"]: r for r in o["duong"]}
    assert lvl["0.20"]["ke"] == "0.1082" and lvl["0.00"]["kd"] is None and lvl["0.00"]["wacc"] == lvl["0.00"]["ke"]
    assert o["ty_le_no_toi_uu"] == "0.20" and o["wacc_toi_thieu"] == "0.0932" and o["nhanh"] == "gan_toi_uu"
    assert o["chenh_wacc"] == "0.0000"  # Ke 10,90% at today's 20,91% (the lesson: 10,89%); the lesson's 9,72% does not follow from its own inputs (0,2099 × 4,35% × 0,8 + 0,7901 × 10,89% = 9,33%)
    assert lvl["0.70"]["hang"] == "C2/C" and float(lvl["0.70"]["wacc"]) > 0.15  # past the coverage the rating collapses
    assert [x["gia"] for x in o["do_nhay"]] == ["-0.20", "0.00", "0.20"] and o["do_nhay"][1]["ty_le_no_toi_uu"] == "0.20"
    assert o["do_nhay"][2]["ty_le_no_hien_tai"] == "0.1805"


def test_a_heavy_borrower_sits_right_of_the_optimum_and_a_cash_rich_one_left():
    heavy = optimal_structure(quarters=_quarters(1000, 600), debt=bn(6000), market_cap=bn(4000), beta="1.2", rf="4.45", erp="8.13",
                              country_spread="0.0256", table=TABLE)
    assert heavy["nhanh"] == "phai" and float(heavy["chenh_wacc"]) > 0
    light = optimal_structure(quarters=_quarters(5000, 0), debt="0", market_cap=bn(20000), beta="0.9", rf="4.45", erp="8.13",
                              country_spread="0", table=TABLE)  # cheap debt (no country spread): the tax shield beats the dearer equity
    assert light["ty_le_no_hien_tai"] == "0.0000" and light["nhanh"] == "trai" and light["hang_hien_tai"] is None


def test_missing_inputs_give_reasons():
    kw = dict(debt=bn(1), market_cap=bn(10), beta="1", rf="4", erp="8", country_spread="0.0256", table=TABLE)
    assert optimal_structure(quarters={}, **kw)["ly_do"] == "Chưa đủ 4 quý có lợi nhuận trước thuế và chi phí lãi vay"
    assert optimal_structure(quarters=_quarters(1, 0), **{**kw, "market_cap": None})["ly_do"] == "Chưa có vốn hóa VNDirect"
    assert optimal_structure(quarters=_quarters(1, 0), **{**kw, "table": None})["ly_do"] == "Chưa tải được bảng xếp hạng tổng hợp của Damodaran"
    assert optimal_structure(quarters=_quarters(-5, 1), **kw)["ly_do"].startswith("EBIT 4 quý không dương")


def test_kd_is_anchored_on_the_actual_cost_of_debt_owner_19_12_2026():
    """Cách C (owner): Kd at each level = Rf + (Kd thực tế − Rf − spread of today's rating) + that level's spread, never below Rf."""
    q = _quarters(17549, 2191)  # 8,0 lần → Aa2/AA, spread 0,55%
    o = optimal_structure(quarters=q, debt=bn(54141), market_cap=bn(204836), beta="1.181", rf="2.16", erp="7.4", country_spread="0.0147",
                          table=TABLE, kd_actual="0.0500")
    assert o["moc_kd"] == {"cach": "kd_thuc_te", "phan_bu": "0.0229", "hang_thuc_te": "Aa2/AA"}  # 5% − 2,16% − 0,55%
    lvl = {r["ty_le_no"]: r for r in o["duong"]}
    assert lvl["0.10"]["hang"] == "Aaa/AAA" and lvl["0.10"]["kd"] == "0.0485"  # 2,16% + 2,29% + 0,40%
    cheap = optimal_structure(quarters=q, debt=bn(54141), market_cap=bn(204836), beta="1.181", rf="2.16", erp="7.4", country_spread="0.0147",
                              table=TABLE, kd_actual="0.0100")
    assert {r["ty_le_no"]: r for r in cheap["duong"]}["0.10"]["kd"] == "0.0216"  # floored at Rf
    plain = optimal_structure(quarters=q, debt=bn(54141), market_cap=bn(204836), beta="1.181", rf="2.16", erp="7.4", country_spread="0.0147",
                              table=TABLE)
    assert plain["moc_kd"] == {"cach": "spread_quoc_gia", "phan_bu": "0.0147", "hang_thuc_te": None}
    assert plain["phang"] is True  # HPG 2021: today's WACC within 0,1 point of the lowest


def test_an_optimum_at_the_90_percent_edge_says_it_is_the_model_not_room_to_borrow_owner_19_12_2026():
    """A curve still falling at 90% (FPT 19/12/2026): EBIT held at every level keeps the rating high, so modelled Kd stays far below Ke;
    the model has no cost of distress beyond the rating spread, so the edge is the model's limit, not real room to borrow."""
    o = optimal_structure(quarters=_quarters(12000, 800), debt=bn(12000), market_cap=bn(78000), beta="0.84", rf="4.45", erp="8.13",
                          country_spread="0.0256", table=TABLE, kd_actual="0.0453")
    assert o["ty_le_no_toi_uu"] == "0.90" and o["bien"] is True and float(o["moc_kd"]["phan_bu"]) < 0
    lvl = {r["ty_le_no"]: r for r in o["duong"]}
    pct = lambda x: f"{float(x) * 100:.2f}".replace(".", ",").replace("-", "−")  # noqa: E731
    assert o["giai_thich_bien"] == (
        f"Đường WACC còn đi xuống tới mức nợ 90%, biên của mô hình: EBIT 4 quý giữ nguyên ở mọi mức nợ nên ở 90% hạng vẫn là "
        f"{lvl['0.90']['hang']}, Kd mô hình {pct(lvl['0.90']['kd'])}% vẫn thấp xa Ke {pct(lvl['0.90']['ke'])}%; Kd neo theo Kd thực tế "
        f"nên phần bù trên Rf ngoài spread của hạng là {pct(o['moc_kd']['phan_bu'])} điểm. Mô hình không tính chi phí kiệt quệ tài chính "
        f"ngoài spread của hạng, nên mức 90% là giới hạn của mô hình, không phải dư địa vay thật")
    hpg = optimal_structure(quarters=_quarters(17549, 2191), debt=bn(54141), market_cap=bn(204836), beta="1.181", rf="2.16", erp="7.4",
                            country_spread="0.0147", table=TABLE)
    assert hpg["bien"] is False and hpg["giai_thich_bien"] is None
