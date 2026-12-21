import calendar
from datetime import date, timedelta
from decimal import Decimal

import pytest

from investment_agent.domain.value_chain import factor_status, label, read_indicator, score, weight_for_share

TODAY = date(2026, 10, 30)


def series(*pairs):
    return [(date.fromisoformat(d), Decimal(v)) for d, v in pairs]


@pytest.mark.parametrize("share, weight", [("0.0999", "small"), ("0.10", "minor"), ("0.2499", "minor"), ("0.25", "major"), ("0.35-0.40", "major"),
                                           ("0.05-0.15", "minor")])
def test_weight_follows_the_reported_share(share, weight):
    assert weight_for_share(share) == weight


def test_relative_move_over_a_month():
    r = read_indicator("wti", series(("2026-09-25", "60"), ("2026-10-28", "63.6")), today=TODAY, max_age_days=7)
    assert (r["direction"], r["change"], r["kind"], r["from"], r["date"], r["stale"]) == ("up", "0.06", "ratio", "2026-09-25", "2026-10-28", False)
    flat = read_indicator("wti", series(("2026-09-25", "60"), ("2026-10-28", "62")), today=TODAY, max_age_days=7)
    assert flat["direction"] == "flat"


def test_rates_move_in_percentage_points():
    r = read_indicator("vn_interbank_on", series(("2026-09-28", "4.5"), ("2026-10-29", "4.6")), today=TODAY, max_age_days=7)
    assert (r["direction"], r["change"], r["kind"]) == ("flat", "0.10", "points")
    r = read_indicator("vn_interbank_on", series(("2026-09-28", "4.5"), ("2026-10-29", "4.8")), today=TODAY, max_age_days=7)
    assert r["direction"] == "up"


def test_foreign_flows_read_the_sign_of_twenty_sessions():
    days = [(TODAY - timedelta(days=i)).isoformat() for i in range(25, 0, -1)]
    r = read_indicator("foreign_net", series(*[(d, "500" if i < 5 else "-100") for i, d in enumerate(days)]), today=TODAY, max_age_days=4)
    assert (r["direction"], r["change"], r["kind"]) == ("down", "-2000", "net")  # the five early buying days are outside the 20 sessions


@pytest.mark.parametrize("indicator", ["vn_retail_yoy", "vn_public_invest_yoy", "vn_fdi_disbursed_yoy"])
def test_growth_rates_move_in_points_with_a_one_point_band(indicator):
    read = lambda a, b: read_indicator(indicator, [(date(2026, 9, 30), Decimal(a)), (date(2026, 10, 31), Decimal(b))],  # noqa: E731
                                       today=date(2026, 11, 10), max_age_days=75)
    assert (read("14.1", "14.7")["direction"], read("14.1", "14.7")["change"], read("14.1", "14.7")["kind"]) == ("flat", "0.60", "points")
    assert read("12", "13.5")["direction"] == "up" and read("-2", "-3.5")["direction"] == "down"


def test_pmi_reads_its_level_against_fifty():
    assert read_indicator("vn_pmi", series(("2026-08-31", "50.5"), ("2026-09-30", "51.2")), today=TODAY, max_age_days=35)["direction"] == "up"
    assert read_indicator("vn_pmi", series(("2026-08-31", "49.5"), ("2026-09-30", "48.1")), today=TODAY, max_age_days=35)["direction"] == "down"
    assert read_indicator("vn_pmi", series(("2026-08-31", "52"), ("2026-09-30", "50.4")), today=TODAY, max_age_days=35)["direction"] == "flat"


def test_old_or_missing_series():
    assert read_indicator("wti", [], today=TODAY, max_age_days=7) is None
    assert read_indicator("wti", series(("2026-09-01", "60"), ("2026-10-10", "70")), today=TODAY, max_age_days=7)["stale"] is True
    assert read_indicator("com_coal", series(("2026-08-01", "150"), ("2026-09-01", "160")), today=TODAY, max_age_days=75)["direction"] == "up"


def test_factor_status_turns_a_direction_into_good_or_bad():
    up = {"direction": "up", "stale": False}
    assert factor_status("bad", up) == "bad" and factor_status("good", up) == "good"
    assert factor_status("bad", {"direction": "down", "stale": False}) == "good"
    assert factor_status("bad", {"direction": "flat", "stale": False}) == "neutral"
    assert factor_status("bad", None) == "unknown" and factor_status("bad", {**up, "stale": True}) == "unknown"
    assert factor_status("bad", {"direction": None, "stale": False}) == "unknown"


def test_score_weights_major_minor_small():
    s = score([("major", "good"), ("minor", "bad"), ("small", "unknown")])
    assert s == {"good": "0.5000", "bad": "0.3333", "neutral": "0.0000", "unknown": "0.1667"}


@pytest.mark.parametrize("shares, approved, expected", [
    ({"good": "0.5", "bad": "0.3", "neutral": "0", "unknown": "0.2"}, True, "tailwind"),
    ({"good": "0.2", "bad": "0.4", "neutral": "0", "unknown": "0.4"}, True, "headwind"),
    ({"good": "0.4", "bad": "0.3", "neutral": "0.3", "unknown": "0"}, True, "neutral"),
    ({"good": "0.45", "bad": "0", "neutral": "0", "unknown": "0.55"}, True, "insufficient"),
    ({"good": "0.9", "bad": "0", "neutral": "0", "unknown": "0.1"}, False, None),
])
def test_label(shares, approved, expected):
    assert label(shares, approved=approved) == expected


def test_trading_value_compares_twenty_session_averages_not_one_session():
    """One block-deal day must not flip the securities card: vnindex_value reads 20-session averages a month apart."""
    days = [TODAY - timedelta(days=i) for i in range(70, 0, -1)]
    values = ["20000"] * len(days)
    values[-1] = "40000"  # a single block-deal session doubles turnover
    r = read_indicator("vnindex_value", [(d, Decimal(v)) for d, v in zip(days, values)], today=TODAY, max_age_days=4)
    assert r["direction"] == "flat" and r["change"] == "0.05"  # (19×20,000 + 40,000)/20 = 21,000 against 20,000


def test_hydro_inflow_reads_its_week_against_the_same_days_a_year_before():
    """Inflow follows the seasons, so it is read against the same days a year before (the stored % per day), averaged over a week,
    with a ten-point band: more water than last year is up."""
    days = lambda *v: [(date(2026, 11, 14 + i), Decimal(x)) for i, x in enumerate(v)]  # noqa: E731
    r = read_indicator("vn_hydro_inflow_yoy", days("30", "10", "20", "5", "15", "25", "-5"), today=date(2026, 11, 20), max_age_days=7)
    assert (r["direction"], r["change"], r["kind"], r["from"], r["date"]) == ("up", "14.29", "yoy", "2026-11-14", "2026-11-20")
    assert read_indicator("vn_hydro_inflow_yoy", days("-12", "-14"), today=date(2026, 11, 20), max_age_days=7)["direction"] == "down"
    assert read_indicator("vn_hydro_inflow_yoy", days("8"), today=date(2026, 11, 20), max_age_days=7)["direction"] == "flat"  # one day reads


def test_port_throughput_reads_its_level_against_a_year_before():
    """VPA gives the month against a year before; more than two points above is up, more than two below is down (owner, 20/11/2026)."""
    read = lambda *v: read_indicator("port_container_yoy", [(date(2026, 9 + i, 30 if i == 0 else 31), Decimal(x)) for i, x in enumerate(v)],  # noqa: E731
                                     today=date(2026, 11, 20), max_age_days=75)
    r = read("8.4")
    assert (r["direction"], r["change"], r["kind"], r["from"], r["date"]) == ("up", "8.40", "yoy_month", "2026-09-30", "2026-09-30")
    assert read("9", "-3")["direction"] == "down" and read("-3", "1.5")["direction"] == "flat"


def test_us_software_investment_reads_quarter_on_quarter_with_a_one_percent_band():
    read = lambda a, b: read_indicator("us_software_invest", [(date(2026, 4, 1), Decimal(a)), (date(2026, 7, 1), Decimal(b))],  # noqa: E731
                                       today=date(2026, 11, 20), max_age_days=220)
    assert (read("1000", "1015")["direction"], read("1000", "1015")["change"]) == ("up", "0.015")
    assert read("1000", "1008")["direction"] == "flat" and read("1000", "985")["direction"] == "down"


def _months(start: date, values: list[str]) -> list[tuple[date, Decimal]]:
    out, y, m = [], start.year, start.month
    for v in values:
        out.append((date(y, m, calendar.monthrange(y, m)[1]), Decimal(v)))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def test_customs_imports_read_three_months_against_the_same_three_a_year_before():
    """Nhập khẩu dược theo Hải quan: the last three months' sum against the same three months a year before, a five per cent band
    (owner, 21/12/2026). Customs figures for 09–11/2025 and 09–11/2026."""
    inputs = _months(date(2025, 9, 1), ["33340942", "41428201", "40189652"] + ["1"] * 9 + ["33273517", "33850543", "35673408"])
    r = read_indicator("vn_import_pharma_inputs", inputs, today=date(2026, 12, 21), max_age_days=75)
    assert (r["direction"], r["change"], r["kind"], r["from"], r["date"]) == ("down", "-0.1058", "yoy_3m", "2025-09-30", "2026-11-30")
    drugs = _months(date(2025, 9, 1), ["414509461", "350015400", "283655298"] + ["1"] * 9 + ["380777773", "352886647", "438400786"])
    assert read_indicator("vn_import_pharma", drugs, today=date(2026, 12, 21), max_age_days=75)["direction"] == "up"
    flat = _months(date(2025, 9, 1), ["100", "100", "100"] + ["1"] * 9 + ["104", "100", "100"])
    assert read_indicator("vn_import_pharma", flat, today=date(2026, 12, 21), max_age_days=75)["direction"] == "flat"


def test_customs_imports_say_nothing_without_every_month_on_both_sides():
    """A month missing in either window (here November 2025) gives no direction, so the factor says the year before is missing."""
    gap = [p for p in _months(date(2025, 9, 1), ["100"] * 15) if p[0] != date(2025, 11, 30)]
    r = read_indicator("vn_import_pharma", gap, today=date(2026, 12, 21), max_age_days=75)
    assert (r["direction"], r["change"], r["kind"], r["from"]) == (None, None, "yoy_3m", None)
    recent_gap = [p for p in _months(date(2025, 9, 1), ["100"] * 15) if p[0] != date(2026, 10, 31)]
    assert read_indicator("vn_import_pharma", recent_gap, today=date(2026, 12, 21), max_age_days=75)["direction"] is None
