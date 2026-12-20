"""Bảng tóm tắt vĩ mô (spec 2026-12-20): the labels of the Vĩ mô blocks gathered in eight rows, never recomputed."""
from datetime import date, timedelta

from investment_agent.domain.fiscal_stance import fiscal_view
from investment_agent.domain.fx_pressure import bop_view, fx_pressure, rate_gap
from investment_agent.domain.inflation_target import inflation_vs_target
from investment_agent.domain.macro_shock import shocks
from investment_agent.domain.macro_summary import macro_summary
from investment_agent.domain.monetary_transmission import rate_spread, transmission
from investment_agent.domain.money_demand import credit_and_cash
from investment_agent.domain.rate_corridor import corridor

DAYS = [date(2026, 12, 1) + timedelta(days=i) for i in range(25)]
RATE = {"value": "4.5", "decision": "1/QĐ-NHNN", "decided": "2023-06-16", "applied": "2023-06-19"}

NO_PRESSURE = fx_pressure(rate_gap(on=[], w1=[], m1=[], sofr=[]), {"room": None, "near_ceiling": None, "vcb": None}, bop_view({}, {}))


def flat(value):
    return [(d, value) for d in DAYS]


def rows(*, vn10y=(), on=(), m1=(), months=None, refinancing=(), credit=(), m2=(), quarters=None, avg=(), targets=(), pressure=None):
    on, m1, m2 = list(on), list(m1), list(m2)
    out = macro_summary(
        spread=rate_spread(list(vn10y), on, m1), money=transmission(m2=m2, on=on, m1=m1, omo=[], today=DAYS[-1]), fiscal=fiscal_view(months or {}),
        corridor=corridor(refinancing=list(refinancing), discount=[], reserve=[], on=on, w1=[], m1=m1, omo=[]),
        credit=credit_and_cash(list(credit), m2, []), shocks=shocks([], quarters or {}), inflation=inflation_vs_target(list(avg), [], list(targets)), pressure=pressure or NO_PRESSURE)
    return {r["id"]: r for r in out}


def test_an_empty_store_keeps_every_row_with_its_reason():
    got = rows()
    assert list(got) == ["tien_te", "tai_khoa", "duong_lai_suat", "hanh_lang", "tin_dung", "ap_luc_ty_gia", "cu_soc", "lam_phat"]
    assert all(r["nhan"] is None and r["so"] is None and r["ky"] is None and r["ngay"] is None and r["ly_do"] and not r["canh_bao"] for r in got.values())


def test_the_rates_rows_carry_the_labels_of_their_blocks():
    got = rows(vn10y=flat("4.46"), on=flat("5"), m1=[(d, "6" if i < 20 else "7.46") for i, d in enumerate(DAYS)], refinancing=[RATE])
    assert got["tien_te"] == {"id": "tien_te", "ten": "Tiền tệ", "nhan": "thắt chặt", "canh_bao": False, "ky": "25/12/2026", "ngay": "2026-12-25", "ly_do": None,
                              "so": "Liên ngân hàng 1 tháng 7,46%, +1,46 điểm so với 20 phiên trước"}
    curve = got["duong_lai_suat"]
    assert (curve["nhan"], curve["canh_bao"]) == ("đảo ngược", True)
    assert curve["so"] == ("TPCP 10 năm 4,46%; chênh với liên ngân hàng 1 tháng −3 điểm (đảo ngược từ 01/12/2026), "
                           "với qua đêm −0,54 điểm (đảo ngược từ 01/12/2026)")
    assert (got["hanh_lang"]["nhan"], got["hanh_lang"]["canh_bao"], got["hanh_lang"]["so"]) == \
        ("căng thẳng", True, "Qua đêm 5% so với trần 4,5%; vượt trần 20/20 phiên gần nhất")


def test_only_the_overnight_rate_inverted_names_the_overnight_rate_alone():
    curve = rows(vn10y=flat("4.46"), on=flat("5"), m1=flat("4"))["duong_lai_suat"]
    assert curve["nhan"] == "đảo ngược" and curve["so"].count("đảo ngược") == 1 and "với qua đêm −0,54 điểm (đảo ngược từ" in curve["so"]
    calm = rows(vn10y=flat("4.46"), on=flat("3"), m1=flat("4"))["duong_lai_suat"]
    assert (calm["nhan"], calm["canh_bao"]) == ("không đảo ngược", False)


def test_too_few_sessions_show_the_figure_and_why_there_is_no_label():
    few = [(d, "5") for d in DAYS[:5]]
    got = rows(on=few, m1=few, refinancing=[RATE])
    assert got["tien_te"]["nhan"] is None and got["tien_te"]["so"] == "Liên ngân hàng 1 tháng 5%"
    assert got["tien_te"]["ly_do"] == "Cần 21 phiên lãi suất liên ngân hàng 1 tháng, kho có 5"
    assert got["hanh_lang"]["nhan"] is None and got["hanh_lang"]["so"].endswith("vượt trần 5/5 phiên gần nhất") and "Cần 20 phiên" in got["hanh_lang"]["ly_do"]


def test_the_budget_row_is_of_the_latest_month_that_has_a_label():
    got = rows(months={"2026-11-30": {"chi_cung_ky": "14", "dau_tu_cung_ky": "20.1"}, "2026-12-31": {"chi_cung_ky": "9"}})["tai_khoa"]
    assert (got["nhan"], got["ky"], got["ngay"]) == ("mở rộng", "tháng 11/2026", "2026-11-30")
    assert got["so"] == "Tổng chi ngân sách +14%, vốn đầu tư từ ngân sách +20,1% so với cùng kỳ"


def test_credit_against_m2_follows_the_warning_of_its_block():
    m2 = [(date(2025, 12, 31), "100"), (date(2026, 9, 30), "108")]
    ahead = rows(credit=[(date(2026, 9, 30), "11.5")], m2=m2)["tin_dung"]
    assert (ahead["nhan"], ahead["canh_bao"], ahead["ky"]) == ("vượt ngưỡng cảnh báo", True, "tháng 09/2026")
    assert ahead["so"] == "Tín dụng +11,5%, M2 +8% so với cuối năm trước; chênh +3,5 điểm"
    near = rows(credit=[(date(2026, 9, 30), "9")], m2=m2)["tin_dung"]
    assert (near["nhan"], near["canh_bao"]) == ("dưới ngưỡng cảnh báo", False)
    assert rows(credit=[(date(2026, 9, 30), "9")])["tin_dung"]["ly_do"] == "Chưa có tháng nào có cả tín dụng và M2 so với cuối năm trước"


def test_the_shock_row_is_the_latest_quarter_compared_and_says_why_it_is_unclear():
    got = rows(quarters={"2026-Q2": {"gdp": "6.81", "cpi": "5.05"}, "2026-Q3": {"gdp": "7.95", "cpi": "4.6"}})["cu_soc"]
    assert (got["nhan"], got["ky"], got["ngay"], got["ly_do"]) == ("không rõ", "quý III/2026", "2026-09-30", "CPI đổi dưới 0,5 điểm")
    assert got["so"] == "Tăng trưởng GDP +1,14 điểm, CPI −0,45 điểm so với quý trước"


def test_inflation_is_set_against_the_target_of_its_own_year_only():
    avg = [(date(2026, 11, 30), "4.44")]
    target = {"indicator": "cpi_target", "year": 2026, "value": "4.5", "source_name": "Nguồn thử", "published": "2025-11-13"}
    under = rows(avg=avg, targets=[target])["lam_phat"]
    assert (under["nhan"], under["canh_bao"], under["ky"]) == ("chưa vượt chỉ tiêu", False, "11 tháng 2026")
    assert under["so"] == "CPI bình quân +4,44%, chỉ tiêu 4,5%"
    over = rows(avg=avg, targets=[{**target, "value": "4"}])["lam_phat"]
    assert (over["nhan"], over["canh_bao"]) == ("vượt chỉ tiêu", True)
    none = rows(avg=avg, targets=[{**target, "year": 2025}])["lam_phat"]
    assert none["nhan"] is None and none["so"] == "CPI bình quân +4,44%" and none["ly_do"].startswith("Chưa nhập chỉ tiêu lạm phát năm 2026")


def test_the_exchange_rate_row_joins_the_leading_signs_and_the_balance():
    """Áp lực tỷ giá (MAI buổi 4, 20/12/2026)."""
    quarters = {"2026-Q1": {"vang_lai": "2207", "von": "0", "tai_chinh": "764", "loi_sai_sot": "-4049", "tong_the": "-1078", "nhap_khau": "131645", "nguon": "IMF",
                            **dict.fromkeys(("hang_hoa", "dich_vu", "thu_nhap_dau_tu", "chuyen_giao", "truc_tiep", "gian_tiep", "khac"), "0")}}
    joined = fx_pressure(rate_gap(on=[], w1=flat("3.05"), m1=[], sofr=flat("4.17")),
                         {"room": "0.0282", "near_ceiling": False, "vcb": {"date": "2026-12-25", "value": "26250"}}, bop_view(quarters, {}))
    got = rows(pressure=joined)["ap_luc_ty_gia"]
    assert (got["nhan"], got["canh_bao"], got["ky"], got["ngay"]) == ("áp lực, nghi găm giữ", True, "25/12/2026", "2026-12-25")
    assert got["so"] == ("Liên ngân hàng 1 tuần trừ SOFR −1,12 điểm, âm 20/20 phiên; Vietcombank cách trần 2,82%; "
                         "cán cân tổng thể quý I/2026 −1,078 tỷ USD")
