from datetime import date, datetime

from investment_agent.domain.market_phase import market_phase


def d(y, m, day):
    return datetime(y, m, day)


CLOSES = [(d(2025, 12, 30), 1780.0), (d(2025, 12, 31), 1784.49), (d(2026, 5, 18), 1927.94), (d(2026, 11, 26), 1629.68),
          (d(2026, 12, 11), 1660.1)]


def test_it_gives_the_year_s_change_the_fall_from_the_peak_and_the_deepest_since():
    out = market_phase(CLOSES, cycle={"basis": "vietnam", "phase": "flat", "series": []}, today=date(2026, 12, 11))
    assert out["year"] == {"base_date": "2025-12-31", "base": "1784.49", "date": "2026-12-11", "close": "1660.1", "change": "-0.0697"}
    assert out["peak"] == {"date": "2026-05-18", "close": "1927.94"}
    assert out["now"] == "-0.1389"  # 1660.1 / 1927.94 - 1
    assert out["deepest"] == {"date": "2026-11-26", "close": "1629.68", "depth": "-0.1547"}
    assert out["band"] == "correction"  # the deepest fall since the peak: 10% to under 20%
    assert out["rates"] == {"basis": "vietnam", "phase": "flat"}


def test_the_bands_follow_the_usual_ten_and_twenty_percent_marks():
    def band(low):
        return market_phase([(d(2026, 1, 2), 100.0), (d(2026, 2, 2), low)], cycle={}, today=date(2026, 2, 2))["band"]
    assert band(95.0) == "dip" and band(90.0) == "correction" and band(80.5) == "correction" and band(80.0) == "bear"


def test_the_peak_is_the_highest_close_of_the_last_year():
    closes = [(d(2024, 3, 1), 2000.0), (d(2025, 12, 31), 1500.0), (d(2026, 6, 1), 1600.0), (d(2026, 12, 11), 1580.0)]
    out = market_phase(closes, cycle={}, today=date(2026, 12, 11))
    assert out["peak"] == {"date": "2026-06-01", "close": "1600.0"} and out["band"] == "dip"


def test_no_closes_or_no_year_end_says_what_is_missing():
    assert market_phase([], cycle={}, today=date(2026, 12, 11)) == {"status": "missing"}
    out = market_phase([(d(2026, 6, 1), 1600.0), (d(2026, 12, 11), 1580.0)], cycle={"basis": None, "phase": None}, today=date(2026, 12, 11))
    assert out["year"] is None and out["rates"] == {"basis": None, "phase": None}
