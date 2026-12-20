"""Đồng hồ đầu tư (MAI buổi 5, owner 20/12/2026): the lesson's four phases beside what HOSE's sectors did in the years of each."""
from investment_agent.domain.investment_clock import PHASES, clock, year_returns
from investment_agent.domain.macro_shock import shocks


def years(*rows):
    return [{"nam": y, "gdp": g, "cpi": c} for y, g, c in rows]


def test_the_phase_is_the_direction_of_both_figures_and_a_small_move_only_leans():
    s = shocks(years((2020, "3", "3"), (2021, "5", "2"), (2022, "7", "4"), (2023, "5", "5"), (2024, "3", "4"), (2025, "4", "4.2"), (2026, "4", "5")),
               {"2026-Q2": {"gdp": "8.81", "cpi": "5.25"}, "2026-Q3": {"gdp": "9.95", "cpi": "4.8"}})
    got = clock(s, {}, {})
    assert [(r["ky"], r["pha"], r["nghieng"]) for r in got["nam"]] == [
        ("2021", "phục hồi", None), ("2022", "tăng nóng", None), ("2023", "đình lạm", None), ("2024", "suy thoái", None),
        ("2025", None, "tăng nóng"), ("2026", None, None)]  # 2026: GDP did not move at all
    now = got["hien_tai"]
    assert (now["ten"], now["pha"], now["nghieng"], now["ly_do"]) == ("quý III/2026", None, "phục hồi", "CPI đổi dưới 0,5 điểm")


def test_a_year_return_needs_both_december_closes():
    closes = [["2022-12-30", "10"], ["2023-06-01", "20"], ["2023-12-29", "15"], ["2024-11-29", "30"], ["2025-12-31", "60"]]
    assert year_returns(closes) == {2023: 0.5}  # 2024 ended without a December close, so neither 2024 nor 2025 has one


def test_each_sector_is_counted_against_the_market_in_the_years_of_a_phase():
    s = shocks(years((2020, "3", "3"), (2021, "5", "2"), (2022, "7", "1"), (2023, "7.1", "0")), {})  # recovery twice, then leaning to it
    up, flat = {2021: 0.5, 2022: -0.1, 2023: 0.3}, {2021: 0.1, 2022: 0.1, 2023: 0.1}
    returns = {**{f"B{i}": up for i in range(5)}, **{f"U{i}": flat for i in range(8)}, "X1": {2021: 9.0}}
    sectors = {**{f"B{i}": "Ngân hàng" for i in range(5)}, **{f"U{i}": "Y tế" for i in range(8)}, "X1": "Viễn thông"}
    got = clock(s, returns, sectors)
    bank = next(r for r in got["nganh"] if r["nganh"] == "Ngân hàng")["pha"]["phục hồi"]
    assert (bank["bai_neu"], bank["hon"], bank["so_nam"]) == (True, 2, 3)
    assert bank["nam"] == [{"nam": 2021, "chenh": "40.0", "ro": True}, {"nam": 2022, "chenh": "-20.0", "ro": True}, {"nam": 2023, "chenh": "20.0", "ro": False}]
    phone = next(r for r in got["nganh"] if r["nganh"] == "Viễn thông")["pha"]
    assert phone["phục hồi"]["so_nam"] == 0 and phone["suy thoái"]["bai_neu"] is True  # one ticker is no sector figure
    assert got["so_nam"]["phục hồi"] == {"ro": 2, "nghieng": 1}


def test_the_lesson_s_table_is_complete_and_an_empty_store_still_shows_it():
    got = clock(shocks([], {}), {}, {})
    assert list(got["cac_pha"]) == ["phục hồi", "tăng nóng", "đình lạm", "suy thoái"] == list(PHASES)
    assert got["cac_pha"]["phục hồi"]["tai_san"] == "Cổ phiếu" and "Ngân hàng" in got["cac_pha"]["phục hồi"]["nganh"]
    assert got["hien_tai"] is None and got["nganh"] == [] and "không dự báo" in got["luu_y"]
