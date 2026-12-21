"""Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1, owner 19/12/2026): the stored Vietnam series sorted by the lesson's three groups."""

from datetime import date

from investment_agent.domain.indicator_groups import indicator_groups


def _m(*pairs):
    return [(date.fromisoformat(d), v) for d, v in pairs]


SERIES = {
    "vn_pmi": _m(("2026-10-31", "53.4"), ("2026-11-30", "52.1")),
    "vn_retail_yoy": _m(("2026-10-31", "15.9"), ("2026-11-30", "16.7")),
    "vn10y": _m(("2026-12-16", "4.40"), ("2026-12-17", "4.45"), ("2026-12-18", "4.45")),
    "vn_interbank_1m": _m(("2026-12-16", "7.00"), ("2026-12-17", "7.46")),
    "wb_vn_iip": _m(("2026-06-30", "100"), ("2026-07-31", "101.5")),
    "port_container_yoy": _m(("2026-10-31", "8.2")),
    "vn_cpi_yoy": _m(("2026-10-31", "5.09"), ("2026-11-30", "3.14")),
}
GDP = [{"year": 2024, "value": "7.03955197123018"}, {"year": 2025, "value": "8.01882998978245"}]


def _rows(out, group):
    return {r["ma"]: r for r in next(g for g in out["nhom"] if g["ma"] == group)["chi_bao"]}


def test_each_group_holds_the_lesson_indicators_with_latest_previous_and_direction():
    out = indicator_groups(SERIES, GDP)
    assert [g["ma"] for g in out["nhom"]] == ["dan_dat", "trung", "tre"]
    lead = _rows(out, "dan_dat")
    pmi = lead["vn_pmi"]
    assert (pmi["gia_tri"], pmi["ngay"], pmi["truoc"], pmi["huong"], pmi["ly_do"]) == ("52.1", "2026-11-30", "53.4", "giam", None)
    assert pmi["ten"] and pmi["don_vi"] == "điểm"
    assert lead["vn_retail_yoy"]["huong"] == "tang"
    # chênh lệch TPCP 10 năm − liên ngân hàng 1 tháng on the latest day both hold: 4,45 − 7,46; the day before 4,40 − 7,00
    spread = lead["chenh_lech_ngan_dai"]
    assert spread["gia_tri"] == "-3.01" and spread["ngay"] == "2026-12-17" and spread["truoc"] == "-2.6" and spread["huong"] == "giam"
    same = _rows(out, "trung")
    assert same["wb_vn_iip"]["huong"] == "tang" and same["port_container_yoy"]["truoc"] is None and same["port_container_yoy"]["huong"] is None
    late = _rows(out, "tre")
    assert late["gdp"]["gia_tri"] == "8.02" and late["gdp"]["ngay"] == "2025" and late["gdp"]["truoc"] == "7.04" and late["gdp"]["huong"] == "tang"
    assert late["vn_cpi_yoy"]["gia_tri"] == "3.14" and late["vn_cpi_yoy"]["huong"] == "giam"
    assert late["vn_unemployment"]["gia_tri"] is None and late["vn_unemployment"]["ly_do"] == "Chưa có số trong kho"


def test_credit_growth_is_compared_with_the_same_month_a_year_before_since_it_builds_up_through_the_year():
    """MAI buổi 3 (owner 19/12/2026): NHNN's figure is since the last year end, so the month before would always read lower."""
    points = _m(("2025-10-31", "15.2"), ("2026-09-30", "11"), ("2026-10-31", "12"))
    row = _rows(indicator_groups({"vn_credit_ytd": points}, []), "dan_dat")["vn_credit_ytd"]
    assert (row["gia_tri"], row["ngay"], row["truoc"], row["huong"]) == ("12", "2026-10-31", "15.2", "giam")
    early = _rows(indicator_groups({"vn_credit_ytd": points[:2]}, []), "dan_dat")["vn_credit_ytd"]
    assert (early["gia_tri"], early["truoc"], early["huong"]) == ("11", None, None)


def test_a_series_not_stored_yet_says_so():
    out = indicator_groups({}, [])
    lead = _rows(out, "dan_dat")
    assert lead["vn_pmi"]["gia_tri"] is None and lead["vn_pmi"]["ly_do"] == "Chưa có số trong kho"
    assert lead["chenh_lech_ngan_dai"]["ly_do"] == "Chưa có ngày nào có cả lợi suất TPCP 10 năm và lãi suất liên ngân hàng 1 tháng"
    assert _rows(out, "tre")["gdp"]["ly_do"] == "Chưa có số trong kho"
    assert all(g["y_nghia"] for g in out["nhom"]) and out["luu_y"]


def test_real_retail_sales_are_the_year_to_date_compared_with_the_month_before_owner_21_12_2026():
    """Cục Thống kê's retail sales since January with prices taken out; kỳ trước is the year to date a month before (owner's choice), the
    same period a year before as the report gives it goes in the note."""
    series = {"vn_retail_real_ytd": _m(("2026-10-31", "7.7"), ("2026-11-30", "8.4")),
              "vn_retail_real_ytd_prior": _m(("2026-10-31", "7.4"), ("2026-11-30", "6.8"))}
    row = _rows(indicator_groups(series, []), "trung")["vn_retail_real_ytd"]
    assert (row["gia_tri"], row["ngay"], row["truoc"], row["huong"], row["ly_do"]) == ("8.4", "2026-11-30", "7.7", "tang", None)
    assert "lũy kế" in row["ten"] and "Cùng kỳ năm trước 6,8%" in row["ghi_chu"]
    alone = _rows(indicator_groups({"vn_retail_real_ytd": series["vn_retail_real_ytd"]}, []), "trung")["vn_retail_real_ytd"]
    assert "Cùng kỳ năm trước" not in alone["ghi_chu"]
    assert "ban_le_thuc" not in _rows(indicator_groups({}, []), "trung")
    assert _rows(indicator_groups({}, []), "trung")["vn_retail_real_ytd"]["ly_do"] == "Chưa có số trong kho"


def test_unemployment_is_the_quarter_rate_against_the_quarter_before_owner_21_12_2026():
    row = _rows(indicator_groups({"vn_unemployment": _m(("2026-06-30", "2.23"), ("2026-09-30", "2.22"))}, []), "tre")["vn_unemployment"]
    assert (row["gia_tri"], row["ngay"], row["truoc"], row["huong"]) == ("2.22", "2026-09-30", "2.23", "giam") and "quý" in row["ten"]
    assert "that_nghiep" not in _rows(indicator_groups({}, []), "tre")
