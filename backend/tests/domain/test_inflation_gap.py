"""Chênh lệch lạm phát Việt Nam – Mỹ (MAI buổi 4, bước 4, owner 20/12/2026): background for Áp lực tỷ giá, never a leading sign."""
from datetime import date

from investment_agent.domain.inflation_gap import AGAINST, FOR, UNCLEAR, inflation_gap


def months(n, *, last=(2026, 9)):
    t = last[0] * 12 + last[1] - 1
    return [((t - i) // 12, (t - i) % 12 + 1) for i in reversed(range(n))]


def series(values, *, day=1, last=(2026, 9)):
    return [(date(y, m, day), v) for (y, m), v in zip(months(len(values), last=last), values) if v is not None]


def view(gaps, **kw):
    """Vietnam's inflation is the gap over an American 3%; None is a month America has no figure for."""
    vn = ["3" if g is None else str(3 + g) for g in gaps]
    us = [None if g is None else "3" for g in gaps]
    return inflation_gap(nso=series(vn, day=28), wb=[], us=series(us), usdvnd=kw.get("usdvnd", []))


def test_the_label_counts_the_months_vietnam_s_inflation_is_higher():
    assert (view([1] * 9 + [-1] * 3)["nhan"], view([1] * 9 + [-1] * 3)["so_thang_cao_hon"]) == (AGAINST, 9)
    assert view([1] * 8 + [-1] * 4)["nhan"] == UNCLEAR
    assert view([1] * 4 + [-1] * 8)["nhan"] == UNCLEAR
    assert view([1] * 3 + [-1] * 9)["nhan"] == FOR
    assert view([0] * 12)["so_thang_cao_hon"] == 0  # equal is not higher


def test_only_the_last_twelve_months_count_and_the_average_is_theirs():
    got = view([-5] * 6 + [2] * 11 + [-1])
    assert (got["nhan"], got["so_thang"], got["binh_quan"]) == (AGAINST, 12, "1.75")
    assert (got["moi_nhat"]["thang"], got["moi_nhat"]["chenh"]) == ("2026-09", "-1")


def test_a_label_needs_ten_months_with_both_figures_and_a_hole_stays_a_hole():
    ten = view([1] * 5 + [None, None] + [1] * 5)
    assert (ten["nhan"], ten["so_thang"], len(ten["cac_thang"])) == (AGAINST, 10, 12)
    hole = next(r for r in ten["cac_thang"] if r["my"] is None)
    assert hole["chenh"] is None and hole["viet_nam"] == "3" and hole["ly_do"] == "chưa có CPI Mỹ so cùng kỳ"
    nine = view([1] * 5 + [None] * 3 + [1] * 4)
    assert nine["nhan"] is None and nine["ly_do_nhan"] == "Cần ít nhất 10 trong 12 tháng có cả hai số, kho có 9"


def test_the_american_october_never_published_is_named():
    got = inflation_gap(nso=series(["5"] * 3, day=28, last=(2026, 11)), wb=[], us=series(["4", None, "4"], last=(2026, 11)), usdvnd=[])
    assert next(r for r in got["cac_thang"] if r["thang"] == "2026-10")["ly_do"] == "Mỹ không công bố CPI tháng 10/2025 nên không có mức so cùng kỳ"


def test_the_statistics_office_goes_before_the_world_bank_and_each_month_names_its_source():
    got = inflation_gap(nso=[(date(2026, 9, 30), "5.08")], wb=[(date(2026, 8, 31), "4.9"), (date(2026, 9, 30), "5.1")],
                        us=[(date(2026, 8, 1), "3.4"), (date(2026, 9, 1), "3.74")], usdvnd=[])
    assert [(r["thang"], r["viet_nam"], r["chenh"], r["nguon"]) for r in got["cac_thang"][:2]] == [
        ("2026-09", "5.08", "1.34", "Cục Thống kê"), ("2026-08", "4.9", "1.5", "World Bank")]


def test_the_dollar_s_change_on_the_year_stands_beside_and_its_link_is_measured_since_2013():
    rate = [(date(y, m, 28), str(20000 + 100 * i)) for i, (y, m) in enumerate(months(36))]
    got = view([i % 3 - 1 for i in range(24)], usdvnd=rate)
    assert got["cac_thang"][0]["usd_vnd"] == "5.38"  # 23500 over 22300
    assert got["lien_he"]["so_thang"] == 24 and got["lien_he"]["tu"] == "2024-10" and -1 <= float(got["lien_he"]["he_so"]) <= 1
    assert view([1] * 12)["lien_he"] is None  # nothing to measure
    old = inflation_gap(nso=[], wb=series([str(i % 5) for i in range(40)], last=(2013, 12)), us=series(["1"] * 40, last=(2013, 12)),
                        usdvnd=[(date(y, m, 28), str(20000 + 37 * (i % 7))) for i, (y, m) in enumerate(months(40, last=(2013, 12)))])
    assert old["lien_he"]["tu"] == "2013-01" and old["lien_he"]["so_thang"] == 12


def test_a_flat_series_has_no_link_to_measure():
    rate = [(date(y, m, 28), "20000") for y, m in months(36)]
    assert view([i % 3 - 1 for i in range(24)], usdvnd=rate)["lien_he"] is None


def test_an_empty_store_says_so():
    assert inflation_gap(nso=[], wb=[], us=[], usdvnd=[]) == {"ly_do": "Chưa có tháng nào có cả CPI Việt Nam và CPI Mỹ trong kho"}
