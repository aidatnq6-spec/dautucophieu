"""xuat_nhap_khau for Claude (owner, 21/12/2026): the Vĩ mô customs table, from the store and the committed chains."""
import calendar
from datetime import date

from investment_agent.market.leading import MacroStore
from investment_agent.public_tools import PublicData


def test_claude_reads_each_customs_series_by_month_with_its_three_month_change_and_chains(tmp_path):
    points = []
    y, m = 2025, 9
    for i in range(15):
        points.append((date(y, m, calendar.monthrange(y, m)[1]), "120000" if i >= 12 else "100000"))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    MacroStore(tmp_path).upsert("vn_export_rubber_qty", points, entry="auto", source_url="https://files.customs.gov.vn/x.pdf")
    out = PublicData(tmp_path).xuat_nhap_khau(today=date(2026, 12, 21))
    assert out["thang"] == ["2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30"]
    row = next(r for r in out["dong"] if r["id"] == "vn_export_rubber_qty")
    assert row["ba_thang"]["thay_doi"] == "0.2" and row["chuoi"] == ["Cao su tự nhiên"] and row["don_vi"] == "tấn"
    assert len(out["dong"]) == 9 and out["ngay"] == "2026-12-21" and "luu_y" in out and "nguon" in out
    assert len(PublicData(tmp_path).xuat_nhap_khau(12, today=date(2026, 12, 21))["thang"]) == 12
    assert len(PublicData(tmp_path).xuat_nhap_khau(999, today=date(2026, 12, 21))["thang"]) == 15  # at most what is stored (and 24)


def test_an_empty_store_says_the_customs_figures_are_missing(tmp_path):
    out = PublicData(tmp_path).xuat_nhap_khau(today=date(2026, 12, 21))
    assert out["thieu"] is True and "Hải quan" in out["ly_do"]
