import json

from investment_agent.market.gold_chart import SJC_LONG, gold_view

RING = "Ngọc Thịnh: Vàng 9999 (nhẫn tròn)"


def write(root, name, payload):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def stored(root):
    write(root, "gold-price.json", {"source": "Phú Quý", "as_of": "2026-12-29T15:32:00+07:00",
                                    "kinds": {"Vàng miếng SJC": {"buy": "13020000", "sell": "13440000"}, "Vàng 999.9 phi SJC": {"buy": "11600000", "sell": None}}})
    write(root, "gold-price-ngoc-thinh.json", {"source": "Ngọc Thịnh", "as_of": "2026-12-29T15:56:00+07:00", "kinds": {RING: {"buy": "11680000", "sell": "11800000"}}})
    write(root, "gold-price-history.json", {RING: {"2026-12-27": "11700000", "2026-12-29": "11680000"}, "Vàng miếng SJC": {"2026-12-29": "13020000"}})
    write(root, "gold-price-sell-history.json", {RING: {"2026-12-29": "11800000"}})
    write(root, "macro/sjc-daily.json", {"days": {"2025-02-08": {"sell": "90300000", "buy": "86800000"}, "2026-12-29": {"sell": "134400000", "buy": "130400000"}}})


def test_each_kind_shows_its_spread_and_its_change_from_the_day_kept_before(tmp_path):
    stored(tmp_path)
    rows = {r["kind"]: r for r in gold_view(tmp_path)["rows"]}
    assert rows[RING] == {"kind": RING, "shop": "Ngọc Thịnh", "buy": "11680000", "sell": "11800000", "spread": "120000", "spread_ratio": "0.010",
                          "as_of": "2026-12-29T15:56:00+07:00", "before": {"date": "2026-12-27", "buy": "-20000"}}
    assert rows["Vàng miếng SJC"]["spread_ratio"] == "0.032"  # 420.000 ÷ 13.020.000 = 3,226%, rounded to the one decimal shown
    assert (rows["Vàng 999.9 phi SJC"]["spread"], rows["Vàng 999.9 phi SJC"]["spread_ratio"], rows["Vàng 999.9 phi SJC"]["before"]) == (None, None, None)
    assert rows["Vàng miếng SJC"]["before"] is None  # one day kept: nothing to compare with


def test_the_series_hold_only_days_that_were_read_and_sjc_is_per_chi_like_the_others(tmp_path):
    stored(tmp_path)
    series = {s["kind"]: s for s in gold_view(tmp_path)["series"]}
    assert list(series)[0] == SJC_LONG and series[SJC_LONG]["days"] == [["2025-02-08", "8680000", "9030000"], ["2026-12-29", "13040000", "13440000"]]
    assert series[RING]["days"] == [["2026-12-27", "11700000", None], ["2026-12-29", "11680000", "11800000"]]  # no selling price was kept before


def test_nothing_stored_is_nothing_shown(tmp_path):
    assert gold_view(tmp_path) == {"rows": [], "series": [], "break_even": []}


def test_the_wait_to_break_even_counts_only_days_whose_later_day_was_read(tmp_path):
    from datetime import date, timedelta

    from investment_agent.market.gold_chart import break_even
    start = date(2026, 1, 1)
    days = {(start + timedelta(n)).isoformat(): {"sell": str(1000 + n), "buy": str(970 + n)} for n in range(100)}  # rises 1 a day, spread 30
    del days[(start + timedelta(95)).isoformat()]
    out = {r["days"]: r for r in break_even(days, spans=(30, 20, 90, 365))}
    assert (out[30]["bought"], out[30]["recovered"], out[30]["apart"]) == (69, 69, 3)  # bought at 1000 + n, sold at 970 + n + 30: exactly even
    assert (out[20]["bought"], out[20]["recovered"]) == (79, 0) and out[20]["median"].startswith("-0.0")  # 80 days have one 20 days later, but day 95 was not read
    assert out[90]["bought"] == 9 and out[365] == {"days": 365, "bought": 0, "recovered": 0, "apart": 0, "median": None}


def test_the_view_carries_the_wait_only_with_the_long_series(tmp_path):
    stored(tmp_path)
    assert [r["days"] for r in gold_view(tmp_path)["break_even"]] == [30, 90, 180, 365]
