from investment_agent.valuation.synthetic_kd import synthetic_kd

TABLE = {"ngay_so_lieu": "January 2026", "bang": [
    {"tu": "-100000", "den": "0.199999", "hang": "D2/D", "spread": "0.19"},
    {"tu": "2.5", "den": "2.999999", "hang": "Baa2/BBB", "spread": "0.0111"},
    {"tu": "6.5", "den": "8.499999", "hang": "Aa2/AA", "spread": "0.0055"},
    {"tu": "8.50", "den": "100000", "hang": "Aaa/AAA", "spread": "0.004"}]}


def _q(pbt, interest):
    return {f"2026-Q{i}": {"pbt": str(pbt), "interest": str(interest)} for i in (1, 2, 3)} | {"2025-Q4": {"pbt": str(pbt), "interest": str(interest)}}


def test_kd_from_the_coverage_rating_next_to_the_actual_one():
    out = synthetic_kd(_q(3000, 500), rf="4.45", country_spread="0.0256", table=TABLE, kd_actual="0.0610")
    # EBIT 4 quý = (3000 + 500) × 4 = 14 000; lãi vay 2 000; 7,00 lần → Aa2/AA, spread 0,55%
    assert out["quy"] == "2026-Q3" and out["he_so"] == "7.00" and out["hang"] == "Aa2/AA"
    assert out["spread_doanh_nghiep"] == "0.0055" and out["spread_quoc_gia"] == "0.0256"
    assert out["kd"] == "0.0756" and out["kd_thuc_te"] == "0.0610" and out["chenh_lech"] == "-0.0146"  # 4,45% + 2,56% + 0,55%
    assert out["ngay_bang"] == "January 2026" and out["ly_do"] is None


def test_missing_inputs_give_reasons():
    assert synthetic_kd(_q(3000, 0), rf="4", country_spread="0.0256", table=TABLE, kd_actual=None)["ly_do"] == \
        "Không có chi phí lãi vay 4 quý gần nhất: không xếp hạng theo khả năng trả lãi"
    short = {"2026-Q3": {"pbt": "1", "interest": "1"}}
    assert synthetic_kd(short, rf="4", country_spread="0.0256", table=TABLE, kd_actual=None)["ly_do"] == "Chưa đủ 4 quý có lợi nhuận trước thuế và chi phí lãi vay"
    assert synthetic_kd(_q(1, 1), rf="4", country_spread="0.0256", table=None, kd_actual=None)["ly_do"] == "Chưa tải được bảng xếp hạng tổng hợp của Damodaran"
    assert synthetic_kd(_q(1, 1), rf=None, country_spread="0.0256", table=TABLE, kd_actual=None)["ly_do"] == "Chưa có lợi suất trái phiếu 10 năm"
    assert synthetic_kd(_q(1, 1), rf="4", country_spread=None, table=TABLE, kd_actual=None)["ly_do"] == "Chưa có default spread quốc gia của Damodaran"
    loss = synthetic_kd(_q(-900, 100), rf="4", country_spread="0.0256", table=TABLE, kd_actual=None)
    assert loss["hang"] == "D2/D" and loss["he_so"] == "-8.00" and loss["chenh_lech"] is None
