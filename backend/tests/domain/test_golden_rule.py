"""Nguyên tắc vàng (MAI buổi 1, owner 19/12/2026): real GDP growth against the year's average CPI, year by year."""

from datetime import date

from investment_agent.domain.golden_rule import golden_rule


def _year(y, value):
    return [(date(y, m, 28), value) for m in range(1, 13)]


GDP = [{"year": 2019, "value": "7.36"}, {"year": 2020, "value": "2.87"}, {"year": 2021, "value": "2.55"}]
CPI = _year(2020, "3.23") + _year(2021, "1.83") + [(date(2022, m, 28), "2.0") for m in range(1, 8)]


def test_each_full_year_compares_gdp_with_the_average_cpi_and_flags_eroded_income():
    out = golden_rule(GDP, CPI)
    rows = {r["nam"]: r for r in out["nam"]}
    assert set(rows) == {2020, 2021}  # 2019 has no CPI here; 2022 has 7 months only
    assert rows[2020] == {"nam": 2020, "gdp": "2.87", "cpi": "3.23", "chenh": "-0.36", "bao_mon": True}
    assert rows[2021]["chenh"] == "0.72" and rows[2021]["bao_mon"] is False
    assert out["so_nam"] == 2 and out["so_nam_bao_mon"] == 1 and out["nam_bao_mon"] == [2020]
    assert out["nam_chua_du"] == {"nam": 2022, "so_thang": 7, "cpi": "2"}
    assert "World Bank" in out["luu_y"]


def test_no_data_gives_a_reason():
    out = golden_rule([], [])
    assert out["nam"] == [] and out["ly_do"] == "Chưa có năm nào đủ cả GDP và 12 tháng CPI trong kho"
