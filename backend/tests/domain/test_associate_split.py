from decimal import Decimal

from investment_agent.domain.associate_split import associate_split


def q(parent, associates, minority=0, **extra):
    return {"npat": str(parent + minority), "npat_parent": str(parent), "associates": str(associates), **extra}


def quarter(base, now):
    return associate_split({"2025-Q3": base, "2026-Q3": now}, "quarter")


def test_the_three_parts_add_up_to_the_change_in_parent_profit():
    # FPT quý 3/2026 (tỷ): parent 2435 → 2723, associates 131 → 797, minority 467 → 6
    s = quarter(q(2435, 131, 467), q(2723, 797, 6))
    assert s["status"] == "ok" and s["quarter"] == "2026-Q3" and s["reading"] == "only_associates"
    assert s["change"] == {"parent": "288", "associates": "666", "own": "-839", "minority": "461"}
    c = {k: Decimal(v) for k, v in s["change"].items()}
    assert c["associates"] + c["own"] + c["minority"] == c["parent"]
    assert s["growth"] == "0.1183" and s["part_of_rise"] is None and s["part_of_profit"] == "0.2920"


def test_each_reading():
    assert quarter(q(100, 10), q(150, 30))["reading"] == "partly" and quarter(q(100, 10), q(150, 30))["part_of_rise"] == "0.4000"
    assert quarter(q(100, 10), q(150, 60))["reading"] == "only_associates"  # without it, flat: no rise of its own
    assert quarter(q(100, 10), q(150, 5))["reading"] == "own"
    assert quarter(q(100, 10), q(80, 30))["reading"] == "cushioned"
    assert quarter(q(100, 10), q(80, 5))["reading"] == "dragged"
    assert quarter(q(100, 10), q(100, 30))["reading"] == "flat"


def test_a_loss_the_year_before_has_no_growth_and_a_loss_now_no_share():
    s = quarter(q(-50, 10), q(100, 20))
    assert s["growth"] is None and s["reading"] == "partly"
    assert quarter(q(100, 10), q(-50, 20))["part_of_profit"] is None


def test_what_cannot_be_split_says_why_and_a_missing_quarter_is_not_filled_in():
    assert quarter(q(1, 0), q(2, 0))["status"] == "none"
    assert associate_split({"2026-Q3": {"npat": "1", "npat_parent": "1"}}, "quarter")["status"] == "no_line"
    assert associate_split({"2026-Q3": q(1, 1)}, "quarter")["status"] == "missing"
    assert associate_split({}, "year") == {"status": "missing", "quarter": None}
    eight = {f"{y}-Q{i}": q(10, 1 if y == 2025 else 3) for y in (2025, 2026) for i in (1, 2, 3, 4)}
    s = associate_split(eight, "year")
    assert s["status"] == "ok" and s["change"]["associates"] == "8" and s["now"]["parent"] == "40"
    del eight["2025-Q2"]
    assert associate_split(eight, "year")["status"] == "missing"


def test_an_insurer_on_the_older_line_is_read_from_it():
    s = quarter(q(100, 0, associates_before="10"), q(120, 0, associates_before="15"))
    assert s["change"]["associates"] == "5"
