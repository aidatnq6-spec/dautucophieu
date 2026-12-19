"""Bốn cú sốc cung – cầu (MAI buổi 3, owner 19/12/2026): GDP growth and inflation against the period before; a change under 0.5 point on either
is "không rõ". Made-up figures."""

from investment_agent.domain.macro_shock import shocks


def kind(gdp, cpi):
    out = shocks([], {"2026-Q1": {"gdp": "5", "cpi": "5"}, "2026-Q2": {"gdp": gdp, "cpi": cpi}})
    return out["quy"][-1]["loai"]


def test_the_two_directions_give_the_four_shocks():
    assert kind("5.5", "5.5") == "cầu tích cực" and kind("4.5", "4.5") == "cầu tiêu cực"
    assert kind("4.5", "5.5") == "cung tiêu cực" and kind("5.5", "4.5") == "cung tích cực"


def test_a_small_change_on_either_side_is_unclear_and_says_which():
    out = shocks([], {"2026-Q1": {"gdp": "5", "cpi": "5"}, "2026-Q2": {"gdp": "6", "cpi": "4.51"}, "2026-Q3": {"gdp": "6.1", "cpi": "4.4"}})["quy"]
    assert out[1]["loai"] == "không rõ" and out[1]["ly_do"] == "CPI đổi dưới 0,5 điểm" and (out[1]["doi_gdp"], out[1]["doi_cpi"]) == ("1", "-0.49")
    assert out[2]["ly_do"] == "GDP và CPI đổi dưới 0,5 điểm"


def test_only_the_period_right_before_is_compared():
    out = shocks([], {"2025-Q4": {"gdp": "5", "cpi": "5"}, "2026-Q1": {"gdp": "6", "cpi": "6"}, "2026-Q3": {"gdp": "9", "cpi": "9"}, "2026-Q4": {"gdp": "9"}})["quy"]
    assert out[0]["loai"] is None and out[0]["ly_do"] == "Chưa có số quý III/2025 để so"
    assert out[1]["loai"] == "cầu tích cực"
    assert out[2]["loai"] is None and out[2]["ly_do"] == "Chưa có số quý II/2026 để so"
    assert out[3]["loai"] is None and out[3]["ly_do"] == "Thiếu CPI quý IV/2026"


def test_years_come_from_the_golden_rule_rows_and_the_latest_labelled_is_given():
    years = [{"nam": 2021, "gdp": "2.5", "cpi": "1.8"}, {"nam": 2022, "gdp": "8.5", "cpi": "3.1"}, {"nam": 2023, "gdp": "5", "cpi": "3.2"}]
    out = shocks(years, {})
    assert [(r["ky"], r["loai"]) for r in out["nam"]] == [("2021", None), ("2022", "cầu tích cực"), ("2023", "không rõ")]
    assert out["quy"] == [] and out["hien_tai"] is None and out["ly_do_quy"] == "Chưa có GDP và CPI theo quý trong kho"
    now = shocks([], {"2026-Q1": {"gdp": "5", "cpi": "5"}, "2026-Q2": {"gdp": "6", "cpi": "6"}})
    assert now["hien_tai"]["ten"] == "quý II/2026" and "chi tiêu công" in now["cac_loai"]["cầu tích cực"]["phan_ung"]
    assert len(now["cac_loai"]) == 4
