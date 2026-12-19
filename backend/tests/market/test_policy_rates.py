"""Lãi suất điều hành và dự trữ bắt buộc (MAI buổi 3, owner 19/12/2026) from NHNN's two pages. Made-up figures in the pages' own shape."""

from datetime import datetime, timedelta, timezone

import pytest

from investment_agent.market.leading import VN, MacroError
from investment_agent.market.policy_rates import SBV_RATES, SBV_RESERVE, PolicyRateStore, parse_policy_rates, parse_reserve, policy_rates_sync

RATES = """<h3>Các mức lãi suất do Ngân hàng Nhà nước quy định</h3><table><thead><tr><th>Loại lãi suất</th><th>Giá trị</th><th>Văn bản quyết định</th>
<th>Ngày áp dụng</th></tr></thead><tbody><tr><td>Lãi suất tái chiết khấu</td><td class="c">3,250%</td><td>11/QĐ-NHNN ngày 16/06/2025</td><td>19/03/2025</td></tr>
<tr><td>Lãi suất tái cấp vốn</td><td class="c">4,750%</td><td>11/QĐ-NHNN ngày 16/06/2025</td><td>19/06/2025</td></tr></tbody></table>
<table><tr><td>Qua đêm</td><td>2,16</td><td>842.672,0</td></tr></table>"""
RESERVE = """<p>Theo văn bản số 22/QĐ-NHNN ngày 29/05/2024</p><p>Áp dụng từ ngày 01/06/2024</p><table><tr><td rowspan="2">Loại TCTD</td><td>Tiền gửi VND</td></tr>
<tr><td>Không kỳ hạn và có kỳ hạn dưới 12 tháng</td><td>Kỳ hạn từ 12 tháng trở lên</td></tr>
<tr><td>1 . Quỹ tín dụng nhân dân</td><td>0%</td><td>0%</td><td>0%</td><td>0%</td><td>0%</td></tr>
<tr><td>4 . Tổ chức tín dụng khác</td><td>3,5%</td><td>1%</td><td>1%</td><td>8%</td><td>6%</td></tr></table>"""


def test_the_two_policy_rates_come_with_their_decision_and_date():
    got = parse_policy_rates(RATES)
    assert got["refinancing"] == {"value": "4.75", "decision": "11/QĐ-NHNN ngày 16/06/2025", "decided": "2025-06-16", "applied": "2025-06-19"}
    assert got["discount"]["value"] == "3.25" and got["discount"]["applied"] == "2025-03-19"  # as NHNN typed it
    for bad in ("<p></p>", RATES.replace("4,750%", "475%"), RATES.replace("Lãi suất tái cấp vốn", "Khác")):
        with pytest.raises(MacroError):
            parse_policy_rates(bad)


def test_the_reserve_table_is_kept_as_published():
    got = parse_reserve(RESERVE)
    assert got["decision"] == "22/QĐ-NHNN ngày 29/05/2024" and got["applied"] == "2024-06-01"
    assert got["rows"] == [{"nhom": "Quỹ tín dụng nhân dân", "vnd_duoi_12_thang": "0%", "vnd_tu_12_thang": "0%"},
                           {"nhom": "Tổ chức tín dụng khác", "vnd_duoi_12_thang": "3,5%", "vnd_tu_12_thang": "1%"}]
    with pytest.raises(MacroError):
        parse_reserve("<table></table>")


def test_rates_are_read_once_a_day_the_reserve_once_a_week_and_a_new_decision_is_added(tmp_path):
    store, asked, pages = PolicyRateStore(tmp_path), [], {SBV_RATES: RATES, SBV_RESERVE: RESERVE}

    def get(url):
        asked.append(url)
        return pages[url]
    today = datetime.now(VN).date()
    assert policy_rates_sync(store, get=get, today=today) == policy_rates_sync(store, get=get, today=today) == "ok"
    assert asked == [SBV_RATES, SBV_RESERVE]
    pages[SBV_RATES] = RATES.replace("4,750%", "4,000%").replace("19/06/2025", "20/12/2026")
    policy_rates_sync(store, get=get, today=today + timedelta(days=1))
    assert asked[2:] == [SBV_RATES]
    assert [r["value"] for r in store.read()["refinancing"]] == ["4.75", "4"] and len(store.read()["discount"]) == 1
    policy_rates_sync(store, get=get, today=today + timedelta(days=7))
    assert asked[3:] == [SBV_RATES, SBV_RESERVE] and len(store.read()["reserve"]) == 1


def test_one_page_failing_keeps_the_other_and_is_reported(tmp_path):
    store = PolicyRateStore(tmp_path)
    assert policy_rates_sync(store, get=lambda u: RATES if u == SBV_RATES else "", today=datetime.now(VN).date()) == "error:MacroError"
    assert store.read()["refinancing"] and "reserve" not in store.read()


def test_a_failed_read_is_late_while_the_last_one_is_within_a_week(tmp_path):
    import json

    from investment_agent import cli
    assert cli._macro_late(tmp_path, {"policy_rates": "error:ConnectError"}, []) == ([], ["policy_rates"])
    old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    (tmp_path / "policy-rates.json").write_text(json.dumps({"rates_read_at": old}), encoding="utf-8")
    assert cli._macro_late(tmp_path, {"policy_rates": "error:ConnectError"}, []) == (["policy_rates"], [])
