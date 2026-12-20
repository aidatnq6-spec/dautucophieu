"""Nợ công (spec 2026-12-20, owner 20/12/2026): the Ministry of Finance's yearly figures (% GDP) as published, each with its status and source, the
distance to the National Assembly's ceiling of the year's own period, and the World Bank's external public debt as a part of it. An estimate
given as a range keeps both ends. No verdict, nothing filled in. Pure: no I/O."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

FIELDS = ("no_cong", "chinh_phu", "bao_lanh", "dia_phuong", "nuoc_ngoai")
ESTIMATE = "uoc_tinh"
DUE_MONTH = 10  # the latest decision (2823/QĐ-BTC) gave 2024's figures on 14/08/2025
ROWS = 10
NOTE = ("Số của Bộ Tài chính giữ nguyên như công bố; trong biểu của Bộ, ba phần Chính phủ, bảo lãnh và địa phương cộng lại lớn hơn tổng nợ công. Số ước "
        "tính là khoảng thì hiện cả hai đầu. Trần và ngưỡng cảnh báo theo nghị quyết của Quốc hội cho từng giai đoạn. Chỉ mô tả, không khuyến nghị.")
NOTE_EXTERNAL = ("Nợ nước ngoài dài hạn của khu vực công và được bảo lãnh theo World Bank, chia cho GDP danh nghĩa cùng năm. Đây là một phần của nợ công, "
                 "không thay cho tổng nợ công, và khác nợ nước ngoài của quốc gia (gồm cả doanh nghiệp tự vay).")


def _ends(value) -> list[str] | None:
    return None if value is None else [value] if isinstance(value, str) else list(value)


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def _tenth(value: Decimal) -> str:
    return _plain(value.quantize(Decimal("0.1"), ROUND_HALF_UP))


def _year(row: dict, limits: list[dict], sources: dict) -> dict:
    debt = _ends(row["no_cong"])
    limit = next((x for x in limits if x["tu"] <= row["nam"] <= x["den"]), None)
    return {"nam": row["nam"], "trang_thai": row["trang_thai"], "nguon": sources[row["nguon"]], **{f: _ends(row.get(f)) for f in FIELDS},
            "tran": limit["no_cong"] if limit else None, "cach_tran": sorted((_plain(Decimal(limit["no_cong"]) - Decimal(v)) for v in debt), key=Decimal) if limit else None,
            "vuot_canh_bao": max(map(Decimal, debt)) >= Decimal(limit["canh_bao"]) if limit else None,
            "ly_do_tran": None if limit else f"Chưa có trần đã kiểm tra cho năm {row['nam']}"}


def _external(saved: dict) -> dict:
    rows = [{"nam": y["year"], "ty_usd": _tenth(Decimal(y["debt"]) / 10**9), "gdp": _tenth(Decimal(y["debt"]) / Decimal(y["gdp"]) * 100) if y.get("gdp") else None}
            for y in (saved.get("years") or [])[-ROWS:]]
    return {"nam": rows, "cap_nhat": saved.get("lastupdated"), "loi": bool(saved.get("errors")), "nguon": saved.get("source"), "luu_y": NOTE_EXTERNAL,
            "ly_do": None if rows else "Chưa đọc được nợ nước ngoài của khu vực công từ World Bank"}


def public_debt_view(official: dict, external: dict, *, today: date) -> dict:
    """official: config/public-debt.json; external: the stored World Bank years. nhac: last year's published figure is missing from October on."""
    sources, limits = official["nguon"], official["tran"]
    years = [_year(r, limits, sources) for r in sorted(official["nam"], key=lambda r: r["nam"])]
    published = max((y["nam"] for y in years if y["trang_thai"] != ESTIMATE), default=None)
    due = today.year - (1 if today.month >= DUE_MONTH else 2)
    remind = None
    if published is None or published < due:
        remind = f"Chưa có số nợ công chính thức năm {due}" + (f"; số chính thức mới nhất là năm {published}" if published else "")
    return {"nam": years, "tran": [{**x, "nguon": sources[x["nguon"]]} for x in limits], "nhac": remind, "luu_y": NOTE, "nuoc_ngoai_khu_vuc_cong": _external(external)}
