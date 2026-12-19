"""Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, owner 19/12/2026). The 10-year government bond yield against the
overnight and one-month interbank rates on the days all three are stored (an inverted curve when the short rate is above the long one),
and the direction of M2, interbank rates and OMO injections. The loosening or tightening label follows only the owner's threshold: the
one-month interbank rate moving 0.5 point or more against 20 sessions before. Net OMO needs the maturities of earlier sessions, so it waits
until the stored sessions reach back the longest term. Descriptive, pure: no I/O, no recommendation."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

LABEL_BAND = Decimal("0.5")  # owner 19/12/2026: one-month interbank ±0.5 point over 20 sessions
SESSIONS = 20
OMO_WINDOW = 5
MAX_TERM = timedelta(days=91)
# NHNN's note under its M2 table (read 19/12/2026): from the October 2025 report sectors are regrouped and papers bought by other domestic
# credit institutions are left out, so an earlier month (September 2025: 19.981.000 tỷ, October: 18.728.084) is on another method.
M2_METHOD = (2025, 10)
NOTE = ("Mô tả hướng đi, không khuyến nghị. Nhãn chỉ theo ngưỡng bạn đặt: lãi suất liên ngân hàng 1 tháng giảm từ 0,5 điểm % trở lên so với "
        "20 phiên trước là nới lỏng, tăng từ 0,5 điểm trở lên là thắt chặt, còn lại trung tính. M2 và OMO chỉ hiện hướng, không quyết định nhãn.")


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def _dmy(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _direction(change: Decimal) -> str:
    return "tang" if change > 0 else "giam" if change < 0 else "ngang"


def rate_spread(vn10y: list[tuple[date, str]], on: list[tuple[date, str]], m1: list[tuple[date, str]]) -> dict:
    on_at, m1_at = dict(on), dict(m1)
    rows = []
    for d, long in sorted(vn10y):
        if d not in on_at or d not in m1_at:
            continue
        gap_on, gap_m1 = Decimal(long) - Decimal(on_at[d]), Decimal(long) - Decimal(m1_at[d])
        rows.append({"ngay": d.isoformat(), "tpcp_10y": long, "qua_dem": on_at[d], "mot_thang": m1_at[d], "chenh_qua_dem": _plain(gap_on),
                     "chenh_mot_thang": _plain(gap_m1), "dao_nguoc_qua_dem": gap_on < 0, "dao_nguoc_mot_thang": gap_m1 < 0})

    def run_start(key: str) -> str | None:
        start = None
        for r in reversed(rows):
            if not r[key]:
                break
            start = r["ngay"]
        return start
    since = {"mot_thang": run_start("dao_nguoc_mot_thang"), "qua_dem": run_start("dao_nguoc_qua_dem")}
    warn = []
    if since["mot_thang"]:
        warn.append(("1 tháng", since["mot_thang"]))
    if since["qua_dem"]:
        warn.append(("qua đêm", since["qua_dem"]))
    text = "; ".join(f"Lãi suất liên ngân hàng {name} cao hơn lợi suất TPCP 10 năm từ {_dmy(date.fromisoformat(d))}" for name, d in warn)
    return {"ngay": rows, "moi_nhat": rows[-1] if rows else None, "so_ngay": len(rows),
            "so_ngay_dao_nguoc_mot_thang": sum(r["dao_nguoc_mot_thang"] for r in rows),
            "so_ngay_dao_nguoc_qua_dem": sum(r["dao_nguoc_qua_dem"] for r in rows), "dao_nguoc_tu": since,
            "canh_bao": f"{text}: đường lãi suất đảo ngược" if text else None,
            "ly_do": None if rows else "Chưa có ngày nào đủ cả TPCP 10 năm, liên ngân hàng qua đêm và 1 tháng trong kho"}


def _rate_move(points: list[tuple[date, str]]) -> dict:
    points = sorted(points)
    if not points:
        return {"ngay": None, "gia_tri": None, "ngay_so_sanh": None, "so_sanh": None, "thay_doi": None, "huong": None}
    d, v = points[-1]
    if len(points) <= SESSIONS:
        return {"ngay": d.isoformat(), "gia_tri": v, "ngay_so_sanh": None, "so_sanh": None, "thay_doi": None, "huong": None}
    then_d, then_v = points[-1 - SESSIONS]
    change = Decimal(v) - Decimal(then_v)
    return {"ngay": d.isoformat(), "gia_tri": v, "ngay_so_sanh": then_d.isoformat(), "so_sanh": then_v, "thay_doi": _plain(change),
            "huong": _direction(change)}


def _change(now: str, then: str) -> str:
    return _plain(((Decimal(now) / Decimal(then) - 1) * 100).quantize(Decimal("0.01")))


def _m2(points: list[tuple[date, str]]) -> dict:
    """The latest month against the last year end and against the same month a year before, only between months on one method."""
    by_month = {(d.year, d.month): (d, v) for d, v in sorted(points)}
    if not by_month:
        return {"ly_do": "Chưa có M2 trong kho"}

    def like(year: int, month: int) -> tuple[date, str] | None:
        return by_month.get((year, month)) if (year, month) >= M2_METHOD else None

    def yoy(year: int, month: int) -> str | None:
        base = like(year - 1, month)
        return _change(by_month[(year, month)][1], base[1]) if base else None
    y, m = latest = max(by_month)
    d, value = by_month[latest]
    earlier = max((k for k in by_month if k < latest), default=None)
    base, grow, before = like(y - 1, m), yoy(y, m), yoy(*earlier) if earlier else None
    end = like(y - 1, 12)
    reason = None
    if base is None:
        reason = (f"Chưa so được với cùng tháng năm trước: NHNN đổi phương pháp thống kê từ kỳ tháng {M2_METHOD[1]}/{M2_METHOD[0]}, số trước đó không "
                  f"so được; so được từ số tháng {M2_METHOD[1]}/{M2_METHOD[0] + 1}") if (y - 1, m) < M2_METHOD \
            else f"Chưa có M2 tháng {m:02d}/{y - 1} trong kho"
    return {"thang": d.isoformat(), "gia_tri": value, "cung_ky": base[1] if base else None, "tang_so_cung_ky": grow, "ly_do_cung_ky": reason,
            "truoc": before if grow is not None else None,
            "huong": _direction(Decimal(grow) - Decimal(before)) if grow is not None and before is not None else None,
            "cuoi_nam": end[0].isoformat() if end else None, "gia_tri_cuoi_nam": end[1] if end else None,
            "tang_so_cuoi_nam": _change(value, end[1]) if end else None}


def _omo(sessions: list[dict]) -> dict:
    sessions = sorted((s for s in sessions if s.get("date")), key=lambda s: s["date"])
    if not sessions:
        return {"ly_do": "Chưa có phiên OMO nào trong kho"}

    def injected(group):
        return sum((Decimal(r["volume"]) for s in group for r in s.get("rows", []) if r.get("kind") == "repo"), Decimal(0))
    last, prior = sessions[-OMO_WINDOW:], sessions[-2 * OMO_WINDOW:-OMO_WINDOW]
    now = injected(last)
    before = injected(prior) if len(prior) == OMO_WINDOW else None
    start, end = date.fromisoformat(last[0]["date"]), date.fromisoformat(last[-1]["date"])
    first = date.fromisoformat(sessions[0]["date"])
    out = {"tu_ngay": start.isoformat(), "den_ngay": end.isoformat(), "bom_5_phien": _plain(now),
           "bom_5_phien_truoc": _plain(before) if before is not None else None,
           "huong": _direction(now - before) if before is not None else None, "rong": None, "dao_han": None, "ly_do_rong": None}
    if start - MAX_TERM < first:
        out["ly_do_rong"] = (f"Chưa tính được bơm ròng: khoản đáo hạn của các phiên trước {_dmy(first)} không có trong kho (kỳ hạn dài nhất 91 ngày, "
                             f"đủ từ {_dmy(first + MAX_TERM)}); kho chỉ có các phiên mua kỳ hạn, không có tín phiếu hút về")
        return out
    due = sum((Decimal(r["volume"]) for s in sessions for r in s.get("rows", []) if r.get("kind") == "repo" and r.get("term_days")
               and start <= date.fromisoformat(s["date"]) + timedelta(days=int(r["term_days"])) <= end), Decimal(0))
    out.update({"dao_han": _plain(due), "rong": _plain(now - due),
                "ly_do_rong": "Bơm ròng chỉ gồm mua kỳ hạn trừ khoản đáo hạn; kho không có tín phiếu hút về"})
    return out


def transmission(*, m2: list[tuple[date, str]], on: list[tuple[date, str]], m1: list[tuple[date, str]], omo: list[dict], today: date) -> dict:
    on = [p for p in on if p[0] <= today]
    m1 = [p for p in m1 if p[0] <= today]
    one = _rate_move(m1)
    label, reason = None, None
    if one["thay_doi"] is None:
        reason = f"Cần {SESSIONS + 1} phiên lãi suất liên ngân hàng 1 tháng, kho có {len(m1)}"
    else:
        change = Decimal(one["thay_doi"])
        label = "nới lỏng" if change <= -LABEL_BAND else "thắt chặt" if change >= LABEL_BAND else "trung tính"
    return {"m2": _m2(m2), "lien_ngan_hang": {"qua_dem": _rate_move(on), "mot_thang": one}, "omo": _omo(omo), "nhan": label,
            "ly_do_nhan": reason, "nguong": _plain(LABEL_BAND), "so_phien": SESSIONS, "luu_y": NOTE}
