from datetime import date

from investment_agent.domain.floor_returns import floor_years


def inputs(**over):
    base = {"deposit": {2022: "6.6", 2023: "6.9", 2024: "4.89"}, "gold": {2022: "67000000", 2023: "73700000", 2024: "84200000"},
            "funds": {"A": {"2022": {"nav": "100"}, "2023": {"nav": "110"}, "2024": {"nav": "121"}}, "B": {"2022": {"nav": "100"}, "2023": {"nav": "106"}},
                      "C": {"2022": {"nav": "100"}, "2023": {"nav": "130"}}},
            "index": [(date(2022, 12, 30), 1000.0), (date(2023, 12, 29), 1100.0), (date(2024, 12, 31), 990.0), (date(2025, 3, 3), 1300.0)], "cpi": {2023: "3.25"}}
    return {**base, **over}


def test_each_layer_earns_from_one_year_end_to_the_next():
    out = floor_years(**inputs(), today=date(2025, 3, 4))
    a, b = out["years"]
    assert (a["year"], a["deposit"], a["gold"], a["stocks"], a["bond"], a["funds"]) == (2023, "0.0660", "0.1000", "0.1000", "0.1000", 3)  # the deposit made at the end of 2022
    assert (b["year"], b["bond"], b["funds"], b["stocks"], b["cpi"]) == (2024, "0.1000", 1, "-0.1000", None) and a["cpi"] == "0.0325"
    assert out["missing"] == []


def test_a_gap_ends_the_span_and_the_running_year_is_left_out():
    out = floor_years(**inputs(gold={2022: "1", 2024: "2"}), today=date(2025, 3, 4))
    assert out["years"] == [] and out["missing"] == [{"year": 2024, "layers": ["gold"]}]
    out = floor_years(**inputs(deposit={2023: "6.9"}), today=date(2025, 3, 4))
    assert [y["year"] for y in out["years"]] == [2024]
    out = floor_years(**inputs(), today=date(2026, 1, 9))  # 2025 is over and nothing has its figures yet
    assert [y["year"] for y in out["years"]] == [2023, 2024] and out["missing"] == [{"year": 2025, "layers": ["bond", "gold", "stocks"]}]
