"""Áp lực tỷ giá (MAI buổi 4, owner 20/12/2026). Leading: interbank đồng rates less SOFR (a gap below zero pays to hold dollars) and the room left
under the band's ceiling. Confirming, a quarter or more late: the balance of payments, whose label says whether the pressure comes from the
current and financial accounts or from money outside the statistics. Labels and thresholds are the owner's. Pure: no I/O, no recommendation."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

Points = list[tuple[date, str]]
SESSIONS, PRESSURE_FROM = 20, 10  # owner 20/12/2026: the one-week gap below zero on 10 of the last 20 sessions
SOFR_AGE = 5  # days: a long American weekend
WEAK, HOARD, SURPLUS = "nền tảng yếu", "nghi găm giữ, vốn chảy ngầm", "thặng dư"
WHY = {WEAK: "nền tảng yếu", HOARD: "nghi găm giữ", SURPLUS: "cán cân thặng dư"}
ROMAN = ("I", "II", "III", "IV")
LINES = ("vang_lai", "hang_hoa", "dich_vu", "thu_nhap_dau_tu", "chuyen_giao", "von", "tai_chinh", "truc_tiep", "gian_tiep", "khac", "loi_sai_sot", "tong_the")
BOP_NOTE = ("Nền tảng là vãng lai cộng vốn và tài chính. Nền tảng âm: nền tảng yếu. Nền tảng dương mà tổng thể vẫn âm: nghi găm giữ, vốn chảy ngầm. "
            "Còn lại: thặng dư. Lỗi và sai sót của Việt Nam âm ở hầu hết các quý, nên so với mức thường thấy chứ không chỉ nhìn dấu. Nhãn mô tả số đã "
            "công bố, không chứng minh có đầu cơ.")
GAP_NOTE = ("Lãi suất liên ngân hàng trừ SOFR, tính bằng điểm %. Số âm nghĩa là giữ USD có lợi hơn giữ VND. Nhãn theo ngưỡng bạn đặt: kỳ hạn 1 tuần âm từ "
            "10 trong 20 phiên gần nhất.")


def _plain(v: Decimal) -> str:
    return "0" if v == 0 else format(v.normalize(), "f")


def _billions(millions: str | Decimal) -> str:
    return _plain(Decimal(millions) / 1000)


def quarter_name(q: str) -> str:
    return f"quý {ROMAN[int(q[-1]) - 1]}/{q[:4]}"


def _base(q: dict) -> Decimal:
    return Decimal(q["vang_lai"]) + Decimal(q["von"]) + Decimal(q["tai_chinh"])


def _label(q: dict) -> str:
    return WEAK if _base(q) < 0 else HOARD if Decimal(q["tong_the"]) < 0 else SURPLUS


def _reserves(months: dict[str, str], quarters: dict[str, dict]) -> dict | None:
    if not months:
        return None
    last, *before = sorted(months, reverse=True)
    year, month = int(last[:4]), int(last[5:7])
    whole = f"{year}-Q{month // 3}" if month >= 3 else f"{year - 1}-Q4"  # the last quarter ended by that month
    imports = Decimal(quarters[whole]["nhap_khau"]) / 3 if whole in quarters else None
    return {"thang": last, "ty_usd": _billions(months[last]), "thang_truoc": before[0] if before else None,
            "doi": _billions(Decimal(months[last]) - Decimal(months[before[0]])) if before else None,
            "thang_nhap_khau": str((Decimal(months[last]) / imports).quantize(Decimal("0.1"), ROUND_HALF_UP)) if imports else None,
            "quy_nhap_khau": whole if imports else None,
            "cac_thang": [{"thang": m, "ty_usd": _billions(months[m])} for m in sorted(months, reverse=True)[:13]]}


def bop_view(quarters: dict[str, dict], reserves: dict[str, str]) -> dict:
    """quarters, reserves: as stored in data/bop.json, in millions of dollars; given back in billions, newest first."""
    if not quarters:
        return {"ly_do": "Chưa có cán cân thanh toán trong kho"}
    order = sorted(quarters, reverse=True)
    rows = [{"ky": q, "ten": quarter_name(q), **{k: _billions(quarters[q][k]) for k in LINES}, "nen_tang": _billions(_base(quarters[q])),
             "von_tai_chinh": _billions(Decimal(quarters[q]["von"]) + Decimal(quarters[q]["tai_chinh"])),
             "nhan": _label(quarters[q]), "nguon": quarters[q]["nguon"]} for q in order]
    eo = [Decimal(quarters[q]["loi_sai_sot"]) for q in order]
    return {"quy": rows, "so_quy_theo_nhan": {name: sum(r["nhan"] == name for r in rows) for name in (WEAK, HOARD, SURPLUS)},
            "loi_sai_sot": {"moi_nhat": _billions(eo[0]), "trung_vi_truoc": _billions(median(eo[1:])) if len(eo) > 1 else None, "so_quy_truoc": len(eo) - 1,
                            "so_quy_am": sum(v < 0 for v in eo), "so_quy": len(eo)},
            "du_tru": _reserves(reserves, quarters), "luu_y": BOP_NOTE}


def _gaps(points: Points, sofr: Points) -> list[dict]:
    known, rows = sorted(sofr), []
    for d, v in sorted(points):
        near = [(s, r) for s, r in known if d - timedelta(days=SOFR_AGE) <= s <= d]
        if near:
            rows.append({"ngay": d.isoformat(), "lai_suat": v, "sofr": near[-1][1], "ngay_sofr": near[-1][0].isoformat(),
                         "chenh": _plain(Decimal(v) - Decimal(near[-1][1]))})
    return rows


def _below(rows: list[dict]) -> int:
    return sum(Decimal(r["chenh"]) < 0 for r in rows)


def rate_gap(*, on: Points, w1: Points, m1: Points, sofr: Points) -> dict:
    week = _gaps(w1, sofr)[-SESSIONS:]
    terms = []
    for name, points in (("Qua đêm", on), ("1 tuần", w1), ("1 tháng", m1)):
        last = _gaps(points, sofr)[-SESSIONS:]
        if last:
            terms.append({"ky_han": name, **{k: last[-1][k] for k in ("ngay", "lai_suat", "sofr", "chenh")}, "so_phien": len(last), "so_phien_am": _below(last)})
    enough = len(week) == SESSIONS
    return {"nhan": ("áp lực tỷ giá" if _below(week) >= PRESSURE_FROM else "chưa có áp lực") if enough else None,
            "ly_do_nhan": None if enough else f"Cần {SESSIONS} phiên có cả lãi suất 1 tuần và SOFR, kho có {len(week)}",
            "so_phien_am": _below(week), "so_phien": len(week), "cac_ky_han": terms, "cac_phien": week, "nguong": PRESSURE_FROM, "luu_y": GAP_NOTE}


def fx_pressure(gap: dict, band: dict, bop: dict) -> dict:
    """gap: rate_gap(); band: central_view() of Thanh khoản và tỷ giá; bop: bop_view(). Either leading sign is pressure; calm needs both known."""
    signs = []
    if gap["nhan"] == "áp lực tỷ giá":
        signs.append(f"lãi suất 1 tuần thấp hơn SOFR {gap['so_phien_am']}/{gap['so_phien']} phiên")
    if band["near_ceiling"]:
        signs.append("tỷ giá Vietcombank cách trần dưới 1%")
    reason = None
    if not signs:
        reason = gap["ly_do_nhan"] or ("Chưa tính được khoảng cách từ tỷ giá Vietcombank tới trần" if band["near_ceiling"] is None else None)
    quarter = (bop.get("quy") or [None])[0]
    label = None if reason else "áp lực" + (f", {WHY[quarter['nhan']]}" if quarter else "") if signs else "chưa có áp lực"
    week, bank = gap["cac_phien"][-1] if gap["cac_phien"] else None, band["vcb"]
    return {"nhan": label, "canh_bao": bool(signs), "dau_hieu": signs, "ly_do": reason, "ngay": week["ngay"] if week else bank["date"] if bank else None,
            "chenh_1_tuan": {"chenh": week["chenh"], "so_phien_am": gap["so_phien_am"], "so_phien": gap["so_phien"]} if week else None,
            "cach_tran": _plain(Decimal(band["room"]) * 100) if band["room"] is not None else None,
            "can_can": {k: quarter[k] for k in ("ten", "tong_the", "nhan")} if quarter else None}
