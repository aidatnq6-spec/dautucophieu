"""Xuất nhập khẩu theo tháng (Hải quan) on Vĩ mô (owner, 21/12/2026): each customs series by month, its three-month reading and the
chains that use it; nothing is estimated."""
import calendar
from datetime import date

from investment_agent.domain.customs_table import customs_table


def _months(start: tuple[int, int], values: list[str], url: str = "https://files.customs.gov.vn/x.pdf") -> list[dict]:
    y, m = start
    out = []
    for v in values:
        out.append({"date": date(y, m, calendar.monthrange(y, m)[1]).isoformat(), "value": v, "source_url": url})
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def test_each_series_shows_its_last_six_months_its_reading_and_its_chains():
    rubber = _months((2025, 9), ["100000"] * 12 + ["120000", "120000", "120000"])
    out = customs_table({"vn_export_rubber_qty": rubber}, {"vn_export_rubber_qty": ["Cao su tự nhiên"]}, today=date(2026, 12, 21))
    assert out["thang"] == ["2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31", "2026-11-30"]
    row = next(r for r in out["dong"] if r["id"] == "vn_export_rubber_qty")
    assert (row["bang"], row["ten"], row["don_vi"]) == ("Xuất khẩu", "Cao su", "tấn")
    assert row["so"] == ["100000", "100000", "100000", "120000", "120000", "120000"]
    assert row["ba_thang"] == {"thay_doi": "0.2", "tu": "2025-09-30", "den": "2026-11-30"}
    assert row["chuoi"] == ["Cao su tự nhiên"] and row["nguon"] == "https://files.customs.gov.vn/x.pdf" and row["ly_do"] is None


def test_every_customs_series_has_a_row_and_a_missing_one_says_why():
    out = customs_table({}, {}, today=date(2026, 12, 21))
    assert len(out["dong"]) == 9 and out["thang"] == []
    assert {r["ly_do"] for r in out["dong"]} == {"chưa có số trong kho"}
    assert all(r["ba_thang"] is None and r["so"] == [] for r in out["dong"])


def test_a_month_missing_in_either_window_gives_no_reading():
    gap = [p for p in _months((2025, 9), ["100"] * 15) if p["date"] != "2025-10-31"]
    row = next(r for r in customs_table({"vn_import_pharma": gap}, {}, today=date(2026, 12, 21))["dong"] if r["id"] == "vn_import_pharma")
    assert row["ba_thang"] is None and row["ly_do"] == "chưa có số cùng kỳ năm trước"


def test_a_month_one_series_lacks_reads_blank_not_zero():
    a = _months((2026, 6), ["1", "2", "3", "4", "5", "6"])
    b = [p for p in _months((2026, 6), ["1", "2", "3", "4", "5", "6"]) if p["date"] != "2026-09-30"]
    out = customs_table({"vn_import_pharma": a, "vn_export_garment": b}, {}, today=date(2026, 12, 21))
    assert next(r for r in out["dong"] if r["id"] == "vn_export_garment")["so"] == ["1", "2", "3", None, "5", "6"]


def test_each_month_says_which_release_its_figures_come_from_owner_21_12_2026():
    """Chính thức, điều chỉnh or sơ bộ; a figure stored before releases were told apart was read from the sơ bộ table."""
    a = _months((2026, 9), ["1", "2", "3"])
    b = _months((2026, 9), ["1", "2", "3"])
    a[0]["ban"] = b[0]["ban"] = "dieu_chinh"
    a[1]["ban"], b[1]["ban"] = "chinh_thuc", "so_bo"
    out = customs_table({"vn_import_pharma": a, "vn_export_garment": b}, {}, today=date(2026, 12, 21))
    assert out["ban_thang"] == ["điều chỉnh", "nhiều bản", "sơ bộ"]
    assert "chính thức" in out["luu_y"] and "điều chỉnh" in out["luu_y"] and "sơ bộ" in out["nguon"]
