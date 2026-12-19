"""Hành lang lãi suất điều hành (MAI buổi 3, owner 19/12/2026). The ceiling is the refinancing rate in force on each session; the floor is the
rate of NHNN's last bill sale in the stored OMO sessions. Overnight money above the ceiling on 10 of the last 20 sessions is "căng thẳng"
(the owner's threshold). The lesson calls the ceiling hard, yet stored rates cross it often, so it is a measure of strain, not a signal.
Pure: no I/O, no recommendation."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

Points = list[tuple[date, str]]
SESSIONS = 20
TIGHT_FROM = 10  # owner 19/12/2026
NOTE = ("Trần là lãi suất tái cấp vốn đang áp dụng trong từng phiên. Bài MAI buổi 3 coi đây là trần cứng, nhưng lãi suất liên ngân hàng thực tế vẫn vượt, "
        "nên số phiên vượt trần chỉ mô tả mức căng của thanh khoản. Nhãn theo ngưỡng bạn đặt: lãi suất qua đêm vượt trần từ 10 trong 20 phiên gần nhất "
        "là căng thẳng. Không khuyến nghị.")


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def _since(record: dict) -> str:
    """The day a rate counts from: NHNN's page gives 19/03/2023 for a decision of 16/06/2023, and no rate applies before it is decided."""
    return max(record["applied"], record["decided"])


def _ceiling(records: list[dict], day: date) -> str | None:
    in_force = [r for r in records if _since(r) <= day.isoformat()]
    return max(in_force, key=_since)["value"] if in_force else None


def _sessions(points: Points, records: list[dict]) -> list[dict]:
    rows = []
    for d, v in sorted(points):
        top = _ceiling(records, d)
        if top is not None:
            gap = Decimal(v) - Decimal(top)
            rows.append({"ngay": d.isoformat(), "lai_suat": v, "tran": top, "chenh": _plain(gap), "vuot": gap > 0})
    return rows


def _omo_rate(sessions: list[dict], kind: str) -> dict | None:
    for s in sorted(sessions, key=lambda s: s["date"], reverse=True):
        rates = [Decimal(r["rate"]) for r in s.get("rows", []) if r.get("kind") == kind and Decimal(r["volume"]) > 0]
        if rates:
            return {"ngay": s["date"], "lai_suat": _plain(max(rates) if kind == "repo" else min(rates))}
    return None


def _rate(records: list[dict]) -> dict | None:
    last = max(records, key=_since) if records else None
    return {**last, "ngay_lech": last["applied"] < last["decided"]} if last else None


def corridor(*, refinancing: list[dict], discount: list[dict], reserve: list[dict], on: Points, w1: Points, m1: Points, omo: list[dict]) -> dict:
    if not refinancing:
        return {"ly_do": "Chưa có lãi suất tái cấp vốn trong kho"}
    night = _sessions(on, refinancing)
    last = night[-SESSIONS:]
    over = sum(r["vuot"] for r in last)
    enough = len(last) == SESSIONS
    terms = []
    for name, points in (("Qua đêm", on), ("1 tuần", w1), ("1 tháng", m1)):
        rows = _sessions(points, refinancing)
        if rows:
            terms.append({"ky_han": name, **{k: rows[-1][k] for k in ("ngay", "lai_suat", "chenh")}, "so_phien": len(rows),
                          "so_phien_vuot": sum(r["vuot"] for r in rows)})
    floor = _omo_rate(omo, "bill")
    first = min((s["date"] for s in omo), default=None)
    no_floor = None if floor else "Chưa có phiên OMO nào trong kho" if first is None else \
        f"Kho OMO từ {date.fromisoformat(first).strftime('%d/%m/%Y')} không có phiên bán tín phiếu nào nên chưa có sàn"
    return {"tran": _rate(refinancing), "tai_chiet_khau": _rate(discount), "omo": _omo_rate(omo, "repo"), "san": floor, "ly_do_san": no_floor,
            "cac_phien": last, "so_phien": len(last), "so_phien_vuot": over,
            "nhan": ("căng thẳng" if over >= TIGHT_FROM else "chưa căng thẳng") if enough else None,
            "ly_do_nhan": None if enough else f"Cần {SESSIONS} phiên có cả lãi suất qua đêm và trần, kho có {len(last)}",
            "cac_ky_han": terms, "du_tru_bat_buoc": reserve[-1] if reserve else None, "nguong": TIGHT_FROM, "luu_y": NOTE}
