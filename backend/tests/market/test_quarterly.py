"""GDP và CPI bình quân theo quý (MAI buổi 3, owner 19/12/2026) from Cục Thống kê's quarter reports. Made-up figures in the reports' wordings."""

import json
from datetime import datetime, timedelta

import pytest

from investment_agent.market.leading import VN, MacroError
from investment_agent.market.quarterly import QuarterStore, parse_quarters, quarterly_sync


def report(title, body):
    return {"date": "2026-10-03T09:00:00", "title": {"rendered": title}, "content": {"rendered": f"<p>{body}</p>"}}


Q3 = report("Báo cáo tình hình kinh tế &#8211; xã hội quý III và 9 tháng năm 2026",
            "Tổng sản phẩm trong nước (GDP) quý III/2026 ước tính tăng 7,95% so với cùng kỳ năm trước, cao hơn mức tăng 6,15% của quý I và 6,81% [6] của "
            "quý II. Trong đó, khu vực dịch vụ tăng 9,54%. GDP chín tháng năm 2026 ước tăng 7,01% so với cùng kỳ năm trước. CPI bình quân quý III/2026 "
            "tăng 4,20% so với quý III/2025. Bình quân chín tháng năm 2026, CPI tăng 4,52% so với cùng kỳ năm trước.")
Q2 = report("Báo cáo tình hình kinh tế – xã hội Quý II và sáu tháng đầu năm 2026",
            "Tổng sản phẩm trong nước (GDP) quý II/2026 đạt mức tăng trưởng khá, với tốc độ tăng ước đạt 6,39% so với cùng kỳ năm trước [1] . "
            "CPI bình quân quý II/2026 tăng 5,05% so với quý II/2025.")
Q1 = report("Báo cáo tình hình kinh tế – xã hội quý I năm 2026",
            "Tổng sản phẩm trong nước (GDP) quý I/2026 ước giảm 0,83% [8] so với cùng kỳ năm trước (quý I/2025 tăng 7,07%). "
            "Tính chung quý I/2026, CPI tăng 3,11% so với cùng kỳ năm trước; lạm phát cơ bản tăng 3,63%.")
OCTOBER = report("Báo cáo tình hình kinh tế – xã hội tháng Mười và 10 tháng năm 2026", Q3["content"]["rendered"])


def test_a_later_report_s_revised_gdp_replaces_the_first_estimate():
    assert parse_quarters(json.dumps([OCTOBER, Q3, Q2, Q1])) == {"2026-Q1": {"gdp": "6.15", "cpi": "3.11"}, "2026-Q2": {"gdp": "6.81", "cpi": "5.05"},
                                                                 "2026-Q3": {"gdp": "7.95", "cpi": "4.2"}}


def test_a_report_alone_gives_its_own_quarter_and_a_fall_is_negative():
    assert parse_quarters(json.dumps([Q2])) == {"2026-Q2": {"gdp": "6.39", "cpi": "5.05"}}
    assert parse_quarters(json.dumps([Q1]))["2026-Q1"] == {"gdp": "-0.83", "cpi": "3.11"}
    with pytest.raises(MacroError):
        parse_quarters(json.dumps([OCTOBER]))


def test_quarters_are_kept_and_read_once_a_day(tmp_path):
    store, today, asked = QuarterStore(tmp_path), datetime.now(VN).date(), []

    def get(url):
        asked.append(url)
        return json.dumps([Q2, Q1] if len(asked) == 1 else [Q3])
    assert quarterly_sync(store, get=get, today=today) == quarterly_sync(store, get=get, today=today) == "ok" and len(asked) == 1
    assert store.quarters()["2026-Q2"]["gdp"] == "6.39"
    quarterly_sync(store, get=get, today=today + timedelta(days=1))
    assert store.quarters()["2026-Q2"] == {"gdp": "6.81", "cpi": "5.05"} and sorted(store.quarters()) == ["2026-Q1", "2026-Q2", "2026-Q3"]
    assert quarterly_sync(QuarterStore(tmp_path / "x"), get=lambda u: "[]", today=today) == "error:MacroError"


def test_one_download_of_the_report_serves_the_budget_and_the_quarters(tmp_path, monkeypatch):
    from investment_agent import cli
    from investment_agent.market.leading import NSO_REPORT
    asked = []

    def get(url):
        asked.append(url)
        if url == NSO_REPORT:
            return json.dumps([Q3])
        raise OSError("offline")
    results = {}
    cli._macro_extras(tmp_path, results, get=get, get_bytes=None, sleep=lambda s: None)
    assert asked.count(NSO_REPORT) == 1 and results["quarterly"] == "ok"
    assert cli._macro_late(tmp_path, {"quarterly": "error:ConnectError"}, [])[1] in ([], ["quarterly"])
    assert cli._macro_late(tmp_path / "none", {"quarterly": "error:ConnectError"}, []) == ([], ["quarterly"])
