from datetime import date, datetime, timedelta
from decimal import Decimal

from investment_agent.valuation.index_reference import value_index
from investment_agent.valuation.reference import Settings

TODAY = date(2026, 10, 31)


def _daily(start: date, end: date, value) -> list[tuple[datetime, float]]:
    days = (end - start).days
    return [(datetime.combine(start + timedelta(days=i), datetime.min.time()), value(i) if callable(value) else value)
            for i in range(days + 1) if (start + timedelta(days=i)).weekday() < 5]


def test_fair_level_is_the_close_scaled_by_median_over_current_multiple():
    # Five years at P/E 15 then today 12; P/B 2 throughout then today 2. Close 1,800 points on the last day.
    pe = _daily(date(2021, 10, 1), date(2026, 10, 29), 15.0) + [(datetime(2026, 10, 30), 12.0)]
    pb = _daily(date(2021, 10, 1), date(2026, 10, 29), 2.0) + [(datetime(2026, 10, 30), 2.0)]
    closes = [(datetime(2026, 10, 29), 1810.0), (datetime(2026, 10, 30), 1800.0)]
    row = value_index("VNINDEX", pe=pe, pb=pb, closes=closes, settings=Settings(threshold=Decimal("0.2")), today=TODAY)
    methods = {m["method"]: m for m in row["methods"]}
    assert methods["pe_history"]["value"] == "2250.00"  # 1,800 × 15 / 12
    assert methods["pe_history"]["inputs"] == {"now": "12.00", "median": "15.00", "since": "2021-10-30", "points": len(
        [p for p in pe if p[0].date() > date(2021, 10, 30)])}
    assert methods["pb_history"]["value"] == "1800.00"
    assert row["close"] == "1800.00" and row["as_of"] == "2026-10-30"
    assert row["fair"] == "2025.00" and row["low"] == "1800.00" and row["high"] == "2250.00"
    assert row["gap"] == "-0.1111" and row["verdict"] == "fair"


def test_cheap_and_expensive_follow_the_owner_threshold():
    pe = _daily(date(2021, 1, 4), date(2026, 10, 29), 10.0) + [(datetime(2026, 10, 30), 15.0)]
    pb = _daily(date(2021, 1, 4), date(2026, 10, 29), 1.0) + [(datetime(2026, 10, 30), 1.5)]
    closes = [(datetime(2026, 10, 30), 1500.0)]
    row = value_index("VN30", pe=pe, pb=pb, closes=closes, settings=Settings(threshold=Decimal("0.3")), today=TODAY)
    assert row["fair"] == "1000.00" and row["gap"] == "0.5000" and row["verdict"] == "expensive"


def test_short_history_old_data_or_a_missing_close_give_reasons_not_numbers():
    recent = _daily(date(2024, 1, 2), date(2026, 10, 30), 12.0)
    closes = [(datetime(2026, 10, 30), 1800.0)]
    row = value_index("VNINDEX", pe=recent, pb=recent, closes=closes, settings=Settings(), today=TODAY)
    assert row["verdict"] == "insufficient" and row["fair"] is None
    assert {m["reason"] for m in row["methods"]} == {"Cần lịch sử ít nhất 4 năm"}
    assert row["reason"] == "Ít hơn 2 phương án đủ dữ liệu"

    old = _daily(date(2020, 1, 2), date(2026, 10, 9), 12.0)
    row = value_index("VNINDEX", pe=old, pb=old, closes=[(datetime(2026, 10, 9), 1700.0)], settings=Settings(), today=TODAY)
    assert {m["reason"] for m in row["methods"]} == {"Số liệu mới nhất ngày 09/10/2026, cũ hơn 10 ngày"}

    full = _daily(date(2020, 1, 2), date(2026, 10, 30), 12.0)
    row = value_index("VNINDEX", pe=full, pb=full, closes=[(datetime(2026, 10, 29), 1800.0)], settings=Settings(), today=TODAY)
    assert {m["reason"] for m in row["methods"]} == {"Chưa có điểm chỉ số ngày 30/10/2026"}

    row = value_index("VN30", pe=[], pb=[], closes=[], settings=Settings(), today=TODAY)
    assert row["verdict"] == "insufficient" and {m["reason"] for m in row["methods"]} == {"Chưa có số liệu"}


def test_monthly_chart_covers_the_whole_stored_history_with_its_daily_median_and_spread():
    from investment_agent.valuation.index_reference import index_monthly_multiples
    pe = _daily(date(2019, 1, 1), date(2026, 10, 29), lambda i: 10.0 + (i % 2) * 10) + [(datetime(2026, 10, 30), 12.0)]
    out = index_monthly_multiples("VNINDEX", pe=pe, pb=pe)
    assert out["kind"] == "index" and out["reason"] is None
    assert out["from"] == "2019-01" and out["to"] == "2026-10"  # every stored month, as the tickers' charts, not five years
    assert out["pe"]["points"][-1] == {"month": "2026-10", "value": "12.00", "year": None}
    assert out["pe"]["latest"] == "12.00" and out["pe"]["median"] is not None and out["pe"]["sd"] is not None
    assert index_monthly_multiples("VN30", pe=[], pb=[])["reason"] == "Chưa có số liệu P/E, P/B"


def test_a_worked_out_series_before_vndirect_s_first_day_is_put_in_front_and_marked():
    from investment_agent.valuation.index_reference import index_monthly_multiples
    pe = _daily(date(2017, 12, 15), date(2018, 3, 30), lambda i: 20.0)  # VNDirect's first day, as stored
    calc = _daily(date(2017, 10, 2), date(2017, 12, 29), lambda i: 10.0)  # what overlaps VNDirect is dropped
    check = {"pe": {"months": 98, "mean_abs": "0.0500"}, "pb": {"months": 98, "mean_abs": "0.0400"}, "tickers": 380}
    out = index_monthly_multiples("VNINDEX", pe=pe, pb=pe, calc={"pe": calc, "pb": calc, "check": check})
    months = [p["month"] for p in out["pe"]["points"]]
    assert months[:4] == ["2017-10", "2017-11", "2017-12", "2018-01"]
    assert out["pe"]["points"][0]["calc"] is True and out["pe"]["points"][2].get("calc") is None  # December ends on VNDirect's figure
    assert out["from"] == "2017-10" and out["calc"] == {"from": "2017-10", "to": "2017-11", "check": check}
    plain = index_monthly_multiples("VNINDEX", pe=pe, pb=pe)
    assert plain["calc"] is None and plain["from"] == "2017-12"


def test_each_index_multiple_says_the_day_of_its_latest_value():
    from datetime import datetime

    from investment_agent.valuation.index_reference import index_monthly_multiples
    out = index_monthly_multiples("VNINDEX", pe=[(datetime(2026, 12, 31), "10")], pb=[(datetime(2026, 12, 30), "2")])
    assert (out["pe"]["as_of"], out["pb"]["as_of"]) == ("2026-12-31", "2026-12-30")
    assert index_monthly_multiples("VNINDEX", pe=[(datetime(2026, 12, 31), "10")], pb=[])["pb"]["as_of"] is None
    assert index_monthly_multiples("VN30", pe=[], pb=[])["pe"]["as_of"] is None
