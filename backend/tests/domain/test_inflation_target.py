"""CPI bình quân so với chỉ tiêu (MAI buổi 1, owner 19/12/2026): Cục Thống kê's year-to-date average CPI and core inflation against the
inflation target the owner types with its source. No target, no verdict."""

from datetime import date

from investment_agent.domain.inflation_target import inflation_vs_target

AVG = [(date(2025, 11, 30), "3.29"), (date(2025, 12, 31), "3.31"), (date(2026, 6, 30), "4.38"), (date(2026, 11, 30), "4.44")]
CORE = [(date(2025, 12, 31), "3.21"), (date(2026, 11, 30), "4.19")]


def _target(year, value, published="2025-11-13", id_="t1"):
    return {"id": id_, "indicator": "cpi_target", "year": year, "value": value, "source_name": "Nghị quyết Quốc hội", "source_url": None,
            "published": published}


def test_each_year_shows_its_latest_average_against_the_target():
    out = inflation_vs_target(AVG, CORE, [_target(2026, "4.5"), _target(2026, "4.0", published="2025-01-01", id_="t0")])
    rows = {r["nam"]: r for r in out["nam"]}
    assert rows[2026] == {"nam": 2026, "so_thang": 11, "ngay": "2026-11-30", "cpi_binh_quan": "4.44", "lam_phat_co_ban": "4.19",
                          "chi_tieu": "4.5", "nguon_chi_tieu": "Nghị quyết Quốc hội", "link_chi_tieu": None, "ngay_chi_tieu": "2025-11-13",
                          "chenh": "-0.06", "vuot": False, "ly_do": None}
    assert out["nam"][0]["nam"] == 2026  # newest first
    assert rows[2025]["so_thang"] == 12 and rows[2025]["lam_phat_co_ban"] == "3.21"
    assert rows[2025]["chi_tieu"] is None and rows[2025]["vuot"] is None and rows[2025]["chenh"] is None
    assert rows[2025]["ly_do"] == "Chưa nhập chỉ tiêu lạm phát năm 2025 (kèm nguồn)"


def test_an_average_above_the_target_is_flagged():
    out = inflation_vs_target([(date(2026, 3, 31), "4.6")], [], [_target(2026, "4.5")])
    row = out["nam"][0]
    assert row["vuot"] is True and row["chenh"] == "0.1" and row["lam_phat_co_ban"] is None and row["so_thang"] == 3


def test_core_inflation_of_a_month_without_the_average_is_not_paired():
    out = inflation_vs_target([(date(2026, 6, 30), "4.38")], [(date(2026, 7, 31), "4.19")], [])
    assert out["nam"][0]["lam_phat_co_ban"] is None


def test_no_average_gives_a_reason():
    out = inflation_vs_target([], [], [_target(2026, "4.5")])
    assert out["nam"] == [] and out["ly_do"] == "Chưa có CPI bình quân từ đầu năm của Cục Thống kê trong kho"
    assert "Cục Thống kê" in out["luu_y"]
