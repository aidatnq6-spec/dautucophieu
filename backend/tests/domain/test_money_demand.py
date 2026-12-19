"""Tín dụng, tiền mặt và thước đo Fisher (MAI buổi 3, owner 19/12/2026): credit against M2 since the last year end with the owner's 3-point
warning, cash in M2, and M2's growth against the GDP target plus the inflation target (label at ±3 points, only on a year-on-year figure).
Made-up figures."""

from datetime import date

from investment_agent.domain.money_demand import credit_and_cash, fisher

M2 = [(date(2025, 12, 31), "20000000"), (date(2026, 8, 31), "21400000"), (date(2026, 9, 30), "21600000")]
CREDIT = [(date(2025, 10, 31), "15.2"), (date(2025, 12, 31), "19"), (date(2026, 8, 31), "9.5"), (date(2026, 9, 30), "11")]
CASH = [(date(2025, 9, 30), "10.5"), (date(2026, 8, 31), "9.9"), (date(2026, 9, 30), "9.4")]


def _target(kind, value, year=2026, published="2026-01-10"):
    return {"indicator": kind, "year": year, "value": value, "published": published, "source_name": "Nguồn thử"}


TARGETS = [_target("gdp_target", "10"), _target("cpi_target", "4.5")]


def test_credit_is_set_against_m2_month_by_month_and_warns_from_three_points():
    out = credit_and_cash(CREDIT, M2, CASH)
    assert [r["thang"] for r in out["cac_thang"]] == ["2025-09-30", "2025-10-31", "2025-12-31", "2026-08-31", "2026-09-30"]
    assert out["cac_thang"][1] == {"thang": "2025-10-31", "tin_dung": "15.2", "m2": None, "chenh": None, "tien_mat": None}
    assert out["cac_thang"][2]["m2"] is None  # December 2024 is on the old method
    assert out["cac_thang"][-1] == {"thang": "2026-09-30", "tin_dung": "11", "m2": "8", "chenh": "3", "tien_mat": "9.4"}
    c = out["tin_dung"]
    assert (c["thang"], c["tang_so_cuoi_nam"], c["so_sanh"]["m2"], c["so_sanh"]["chenh"]) == ("2026-09-30", "11", "8", "3")
    assert c["canh_bao"] == "Đến tháng 09/2026 tín dụng tăng nhanh hơn M2 3 điểm % so với cuối năm trước (ngưỡng 3 điểm)"
    assert credit_and_cash([(date(2026, 9, 30), "10.99")], M2, [])["tin_dung"]["canh_bao"] is None


def test_credit_ahead_of_m2_by_a_month_is_compared_on_the_last_month_both_have():
    c = credit_and_cash([*CREDIT, (date(2026, 10, 31), "12")], M2, CASH)["tin_dung"]
    assert c["thang"] == "2026-10-31" and c["tang_so_cuoi_nam"] == "12" and c["so_sanh"]["thang"] == "2026-09-30"
    assert c["cung_thang_nam_truoc"] == "15.2"  # October 2025, also since its own year end


def test_cash_in_m2_moves_against_the_month_before_and_the_same_month_a_year_before():
    cash = credit_and_cash([], [], CASH)["tien_mat"]
    assert cash == {"thang": "2026-09-30", "ty_le": "9.4", "thang_truoc": "2026-08-31", "truoc": "9.9", "thay_doi": "-0.5", "huong": "giam",
                    "cung_ky": "10.5"}


def test_nothing_stored_gives_reasons():
    out = credit_and_cash([], M2, [])
    assert out["tin_dung"] == {"ly_do": "Chưa có tăng trưởng tín dụng trong kho"} and out["tien_mat"] == {"ly_do": "Chưa có tỷ lệ tiền mặt trên M2 trong kho"}
    alone = credit_and_cash(CREDIT, [], [])["tin_dung"]
    assert alone["so_sanh"] is None and alone["ly_do_so_sanh"] == "Chưa có tháng nào có cả tín dụng và M2 so với cuối năm trước"


def test_fisher_shows_the_year_to_date_beside_the_reference_without_a_label():
    out = fisher(M2, TARGETS)
    assert (out["nam"], out["muc_tham_chieu"], out["so_thang"], out["tang_so_cuoi_nam"]) == (2026, "14.5", 9, "8")
    assert out["nhan"] is None and out["chenh"] is None
    assert out["ly_do_nhan"].startswith("M2 9 tháng không so thẳng được với mức cả năm. Chưa so được với cùng tháng năm trước")


def test_fisher_labels_a_year_on_year_figure_from_three_points_either_way():
    def at(value):
        out = fisher([(date(2025, 10, 31), "1000"), (date(2026, 10, 31), value)], TARGETS)
        return out["tang_so_cung_ky"], out["chenh"], out["nhan"]
    assert at("1175") == ("17.5", "3", "vượt xa")
    assert at("1174") == ("17.4", "2.9", "gần mức tham chiếu")
    assert at("1115") == ("11.5", "-3", "thấp hơn xa")


def test_fisher_needs_both_targets_of_m2s_own_year_and_takes_the_latest_published():
    assert fisher(M2, [_target("gdp_target", "10")])["ly_do"] == "Chưa nhập chỉ tiêu lạm phát năm 2026"
    assert fisher(M2, [_target("gdp_target", "9", year=2027)])["ly_do"] == "Chưa nhập chỉ tiêu GDP năm 2026; chưa nhập chỉ tiêu lạm phát năm 2026"
    assert fisher(M2, [*TARGETS, _target("gdp_target", "8", published="2026-06-01")])["muc_tham_chieu"] == "12.5"
    assert fisher([], TARGETS)["ly_do"] == "Chưa có M2 trong kho"
