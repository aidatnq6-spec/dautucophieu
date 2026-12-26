from datetime import date

from investment_agent.domain.steadiness import index_months, levels, steadiness

TODAY = date(2026, 12, 26)
MONTHS = [f"{2023 + (i + 10) // 12}-{(i + 10) % 12 + 1:02d}" for i in range(38)]  # 11/2023 to 12/2026
INDEX = index_months([(date(int(m[:4]), int(m[5:]), d), 1000 + i) for i, m in enumerate(MONTHS) for d in (10, 28)], TODAY)


def closes(price, months=MONTHS[:37], day=28):
    return [[f"{m}-{day}", str(price(i))] for i, m in enumerate(months)]


def test_every_period_of_twelve_months_is_set_against_the_index():
    out = steadiness(closes(lambda i: 10 * 1.02 ** i), INDEX)
    assert out == {"beat": 25, "windows": 25, "fall": "0.0000", "from": "2023-11", "to": "2026-11"} and levels(out) == ("most", "mild")
    assert steadiness(closes(lambda i: 10), INDEX)["beat"] == 0  # flat while the index rises


def test_the_deepest_fall_is_from_the_highest_close_before_it():
    out = steadiness(closes(lambda i: {5: 20, 9: 9}.get(i, 10)), INDEX)
    assert out["fall"] == "0.5500" and levels(out)[1] == "deep"
    old_peak = [["2022-01-05", "100"], *closes(lambda i: 10)]
    assert steadiness(old_peak, INDEX)["fall"] == "0.0000"  # before the three years: not counted


def test_a_store_a_week_behind_uses_the_month_before():
    late = index_months([(date(int(m[:4]), int(m[5:]), 28), 1000) for m in ["2023-10", *MONTHS]], date(2027, 1, 2))
    out = steadiness(closes(lambda i: 10), late)
    assert out["to"] == "2026-11" and out["from"] == "2023-11"


def test_what_is_missing_is_said_never_filled():
    assert steadiness([], INDEX)["reason"] == "Chưa có giá dài hạn"
    assert steadiness(closes(lambda i: 10)[5:], INDEX)["reason"] == "Chưa đủ 3 năm giá (có từ 28/04/2024)"
    assert steadiness(closes(lambda i: 10)[:30], INDEX)["reason"] == "Giá dài hạn chỉ tới 28/04/2026"
    gap = closes(lambda i: 10)
    assert steadiness(gap[:12] + gap[13:], INDEX)["reason"] == "Không có giá tháng 11/2024"
    assert steadiness(gap, dict(list(INDEX.items())[:20]))["reason"] == "Chưa đủ 3 năm VN-Index"


def test_the_levels_change_at_the_limits():
    level = lambda beat, fall: levels({"beat": beat, "fall": fall})  # noqa: E731
    assert [level(b, "0")[0] for b in (18, 17, 15, 14)] == ["most", "half", "half", "few"]
    assert [level(0, f)[1] for f in ("0.2999", "0.3000", "0.5000", "0.5001")] == ["mild", "mid", "mid", "deep"]
