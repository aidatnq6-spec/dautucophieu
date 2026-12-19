import json

from investment_agent.market.cost_of_capital import cost_of_capital


def test_dcf_says_it_does_not_apply_to_banks_securities_firms_and_insurers_owner_16_12_2026(tmp_path):
    """A bank's statements sit in statements-financial: DCF ngược on FCFF does not apply, rather than "no annual report"."""
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"symbol": "VCB", "quarters": {}, "years": {}}), encoding="utf-8")
    dcf = cost_of_capital(tmp_path, "VCB", rf="4", beta="1", ke="0.12")["dcf"]
    assert dcf["reason"] == "DCF ngược theo FCFF không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: vay và giữ tiền của khách là hoạt động kinh doanh"
    none = cost_of_capital(tmp_path, "AAA", rf="4", beta="1", ke="0.12")["dcf"]
    assert none["reason"] == "Cần FCFF của 3 năm gần nhất: mới có báo cáo của 0 năm"


def test_the_base_rate_is_the_latest_stored_12_month_deposit_rate_owner_18_12_2026(tmp_path):
    from datetime import date
    from investment_agent.market.leading import MacroStore
    MacroStore(tmp_path).upsert("deposit_12m", [(date(2026, 12, 17), "5.66"), (date(2026, 12, 18), "5.64")], entry="auto")
    bn = lambda n: str(n * 10 ** 9)
    quarters = {"2025-Q3": {"st_debt": bn(1000), "equity": bn(900)}, "2025-Q4": {"interest": bn(25)}, "2026-Q1": {"interest": bn(25)},
                "2026-Q2": {"interest": bn(25)}, "2026-Q3": {"st_debt": bn(1000), "equity": bn(1000), "interest": bn(25)}}
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "AAA.json").write_text(json.dumps({"symbol": "AAA", "quarters": quarters}), encoding="utf-8")
    w = cost_of_capital(tmp_path, "AAA", rf="4.45", beta="1", ke="0.12")["wacc"]
    assert w["lai_suat_nen"] == "0.0564" and w["ngay_lai_suat_nen"] == "2026-12-18" and w["spread_ngam_dinh"] == "0.0436"


def test_the_synthetic_kd_rides_beside_the_actual_one_owner_19_12_2026(tmp_path):
    """Kd tổng hợp (CGBA buổi 6 phần 2): coverage rating in Damodaran's table, Damodaran's country spread; banks are left out."""
    from investment_agent.market.erp import ErpStore
    from investment_agent.market.synthetic_rating import RatingStore
    bn = lambda n: str(n * 10 ** 9)  # noqa: E731
    quarters = {q: {"pbt": bn(300), "interest": bn(50)} for q in ("2025-Q4", "2026-Q1", "2026-Q2")}
    quarters["2025-Q3"] = {"st_debt": bn(1000), "equity": bn(900)}
    quarters["2026-Q3"] = {"st_debt": bn(1000), "equity": bn(1000), "pbt": bn(300), "interest": bn(50)}
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "AAA.json").write_text(json.dumps({"symbol": "AAA", "quarters": quarters}), encoding="utf-8")
    ErpStore(tmp_path).save({"erp": "0.0813", "default_spread": "0.0256", "fetched_at": "2026-12-18T00:00:00+00:00"})
    RatingStore(tmp_path).save({"ngay_so_lieu": "January 2026", "fetched_at": "2026-12-18T00:00:00+00:00", "bang": [
        {"tu": "-100000", "den": "6.499999", "hang": "A1/A+", "spread": "0.007"}, {"tu": "6.5", "den": "8.499999", "hang": "Aa2/AA", "spread": "0.0055"}]})
    k = cost_of_capital(tmp_path, "AAA", rf="4.45", beta="1", ke="0.12")["kd_tong_hop"]
    # EBIT 4 quý 1 400 tỷ ÷ lãi vay 200 tỷ = 7,00 lần → Aa2/AA; Kd = 4,45% + 2,56% + 0,55%; Kd thực tế 200 ÷ 1 000 = 20%
    assert k["hang"] == "Aa2/AA" and k["kd"] == "0.0756" and k["kd_thuc_te"] == "0.2" and k["chenh_lech"] == "0.1244"
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"symbol": "VCB", "quarters": {}}), encoding="utf-8")
    assert cost_of_capital(tmp_path, "VCB", rf="4", beta="1", ke="0.12")["kd_tong_hop"]["ly_do"] == \
        "Không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: chi phí nợ của họ không xếp hạng theo khả năng trả lãi"


def test_the_optimal_capital_structure_rides_along_owner_19_12_2026(tmp_path):
    """Cấu trúc vốn tối ưu (CGBA buổi 6 phần 2): on the latest quarter's debt, VNDirect's market cap and beta, the ERP passed in."""
    from investment_agent.market.beta import BetaStore
    from investment_agent.market.erp import ErpStore
    from investment_agent.market.synthetic_rating import RatingStore
    bn = lambda n: str(n * 10 ** 9)  # noqa: E731
    quarters = {q: {"pbt": bn(300), "interest": bn(50)} for q in ("2025-Q4", "2026-Q1", "2026-Q2")}
    quarters["2025-Q3"] = {"st_debt": bn(1000), "equity": bn(900)}
    quarters["2026-Q3"] = {"st_debt": bn(1000), "equity": bn(1000), "pbt": bn(300), "interest": bn(50)}
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "AAA.json").write_text(json.dumps({"symbol": "AAA", "quarters": quarters}), encoding="utf-8")
    ErpStore(tmp_path).save({"erp": "0.0813", "default_spread": "0.0256", "fetched_at": "2026-12-18T00:00:00+00:00"})
    RatingStore(tmp_path).save({"ngay_so_lieu": "January 2026", "fetched_at": "2026-12-18T00:00:00+00:00", "bang": [
        {"tu": "-100000", "den": "2.999999", "hang": "B2/B", "spread": "0.0321"}, {"tu": "3", "den": "100000", "hang": "A2/A", "spread": "0.0078"}]})
    BetaStore(tmp_path).save({"values": {}, "market_caps": {"AAA": {"value": bn(3000), "date": "2026-12-18"}}})
    o = cost_of_capital(tmp_path, "AAA", rf="4.45", beta="1", ke="0.1258", erp="8.13")["cau_truc_toi_uu"]
    assert o["ly_do"] is None and o["no_vay"] == bn(1000) and o["von_hoa"] == bn(3000) and o["ty_le_no_hien_tai"] == "0.2500"
    assert len(o["duong"]) == 10 and o["ty_le_no_toi_uu"] is not None
    assert cost_of_capital(tmp_path, "AAA", rf="4.45", beta="1", ke="0.1258")["cau_truc_toi_uu"]["ly_do"] == "Chưa có ERP"


def test_the_fcfe_reverse_dcf_rides_beside_the_fcff_one_owner_19_12_2026(tmp_path):
    """DCF ngược theo FCFE (CGBA buổi 6 phần 2): on Ke and the same long-term growth; banks are left out."""
    from investment_agent.market.beta import BetaStore
    bn = lambda n: str(n * 10 ** 9)  # noqa: E731
    years = {str(y): {"cfo": bn(110), "capex": bn(-20), "borrow_in": bn(50), "borrow_out": bn(-40)} for y in (2023, 2024, 2025)}
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "AAA.json").write_text(json.dumps({"symbol": "AAA", "years": years, "quarters": {"2026-Q3": {}}}),
                                                      encoding="utf-8")
    BetaStore(tmp_path).save({"values": {}, "market_caps": {"AAA": {"value": bn(1500), "date": "2026-12-18"}}})
    f = cost_of_capital(tmp_path, "AAA", rf="4.45", beta="1", ke="0.12", growth="0.05")["dcf_fcfe"]
    assert f["reason"] is None and f["fcfe_binh_quan"] == bn(100) and f["tang_truong_ngam_dinh"] == "0.05"
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"symbol": "VCB", "quarters": {}}), encoding="utf-8")
    assert cost_of_capital(tmp_path, "VCB", rf="4", beta="1", ke="0.12")["dcf_fcfe"]["reason"] == \
        "DCF ngược theo FCFE không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: vay và giữ tiền của khách là hoạt động kinh doanh"
