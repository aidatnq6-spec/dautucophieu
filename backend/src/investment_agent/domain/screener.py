"""Bộ lọc tín hiệu: the watched tickers narrowed by several stored signals at once. Within a criterion the chosen values are "or",
between criteria "and"; a ticker without data for a criterion in use never matches and is counted apart with the reason. Only a
narrower list to look at, never a recommendation."""

import uuid
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .steadiness import levels

FOREIGN_SESSIONS = 20
FRESH_DAYS = 7  # stored signals older than this are no longer today's
EVENT_DAYS = 14
EVENT_KINDS = ("dividend_cash", "issue", "meeting")
MAX_SCREENS = 20
FORENSIC = {"m_score": "m_score", "dechow_f": "dechow"}  # sign id in Chất lượng báo cáo → criterion value
# criterion: (label, values with labels)
CRITERIA = {
    "verdict": ("Định giá", {"cheap": "Rẻ", "fair": "Hợp lý", "expensive": "Đắt"}),
    "quality": ("Chất lượng", {"strong": "Mạnh", "medium": "Trung bình", "weak": "Yếu"}),
    "macd_d": ("MACD ngày", {"up": "Trên tín hiệu", "down": "Dưới tín hiệu"}),
    "macd_w": ("MACD tuần", {"up": "Trên tín hiệu", "down": "Dưới tín hiệu"}),
    "macd_w_cross_up": ("MACD tuần vừa cắt lên", {"yes": "Có", "no": "Không"}),
    "rsi_d": ("RSI ngày", {"oversold": "Quá bán (≤30)", "neutral": "Trung tính", "overbought": "Quá mua (≥70)"}),
    "chain": ("Chuỗi giá trị", {"tailwind": "Thuận", "neutral": "Trung tính", "headwind": "Ngược"}),
    "foreign20": ("Khối ngoại 20 phiên", {"buy": "Mua ròng", "sell": "Bán ròng"}),
    "event14": ("Sự kiện 14 ngày tới", {"yes": "Có", "no": "Không"}),
    "held": ("Đang nắm", {"yes": "Có", "no": "Không"}),
    # M-Score (Beneish) and F-Score (Dechow) of Chất lượng báo cáo (owner, 12/12/2026): the models flagged, or "none" when those computed are quiet
    "forensic": ("M-Score / F-Score Dechow", {"m_score": "M-Score bật", "dechow": "Dechow bật", "none": "Không bật"}),
    # CGBA buổi 4 on Theo dõi (owner, 15/12/2026): Ma trận BCG and Cấu trúc vốn of Định giá, Vốn ngắn hạn tài trợ tài sản dài hạn of
    # Chất lượng báo cáo
    "bcg": ("Ma trận BCG", {"star": "Ngôi sao", "question": "Dấu hỏi", "cow": "Bò sữa", "dog": "Con chó"}),
    "capital": ("Cấu trúc vốn", {"over_risk": "Vay quá mức, có nguy cơ phá sản", "over_dividend": "Vay quá mức mà vẫn chia cổ tức tiền",
                                 "over": "Vay quá mức, khác", "near": "Gần mức ngành", "room": "Còn dư địa đòn bẩy"}),
    "short_funds": ("Vốn ngắn hạn tài trợ dài hạn", {"yes": "Bật", "no": "Không bật"}),
    # ROIC dưới WACC (owner, 16/12/2026; CGBA bài 3.2): the ticker page's ROIC against its WACC
    "roic_wacc": ("ROIC so với WACC", {"destroy": "ROIC dưới WACC", "create": "ROIC từ WACC trở lên"}),
    # Bội số lệch ngành (owner, 16/12/2026; CGBA bài 4.1): VNDirect's P/E, P/B against the HOSE group's Tukey fences
    "pe_sector": ("P/E so với ngành", {"high": "Cao bất thường", "high_drop": "Cao vì lợi nhuận 4 quý giảm mạnh", "within": "Trong khoảng ngành",
                                       "low": "Thấp bất thường"}),  # high_drop: four quarters under half the 3-year average (16/12/2026)
    "pb_sector": ("P/B so với ngành", {"high": "Cao bất thường", "high_roe": "Cao vì ROE cao hơn ngành", "within": "Trong khoảng ngành",
                                       "low": "Thấp bất thường"}),  # high_roe: P/E within, implied ROE above the group's (16/12/2026)
    # DCF ngược (owner, 16/12/2026): the FCFF growth today's price implies against the owner's long-term growth
    "implied_growth": ("Tăng trưởng ngầm định", {"negative": "Âm", "low": "Từ 0 đến tăng trưởng dài hạn", "high": "Trên tăng trưởng dài hạn"}),
    # Cổ phiếu bền bỉ 3 năm (owner, 26/12/2026; WI buổi 4): domain.steadiness over the last 36 finished months
    "beat3y": ("Hơn VN-Index trong 3 năm (25 kỳ 12 tháng)", {"most": "Từ 18 kỳ", "half": "15–17 kỳ", "few": "Dưới 15 kỳ"}),
    "fall3y": ("Lần giảm sâu nhất 3 năm", {"mild": "Dưới 30%", "mid": "30–50%", "deep": "Trên 50%"}),
    # Vòng lọc quy mô và thanh khoản (owner, 26/12/2026; My Portfolio buổi 4)
    "cap": ("Vốn hóa", {"from": "Từ 1.500 tỷ", "under": "Dưới 1.500 tỷ"}),
    "volume15": ("Thanh khoản trung bình 15 phiên", {"from": "Từ 100.000 cp", "under": "Dưới 100.000 cp"}),
}
CAP_FLOOR, VOLUME_FLOOR, VOLUME_SESSIONS = Decimal(1_500_000_000_000), 100_000, 15
NO_VOLUME = "Chưa có khối lượng khớp lệnh trong kho"
NO_PEER_GROUP = "Chưa có nhóm cùng ngành trên HOSE"
BCG_CELLS = {"Ngôi sao": "star", "Dấu hỏi": "question", "Bò sữa": "cow", "Con chó": "dog"}
NO_SECTOR = "Chỉ xếp cho doanh nghiệp thường có So sánh ngành"


def _capital(c: dict) -> str | None:
    group = c.get("nhom") or ""
    if group.startswith("Vay quá mức, có nguy cơ"):
        return "over_risk"
    if group.startswith("Vay quá mức"):
        return "over_dividend" if c.get("canh_bao") else "over"
    return {"Gần mức của ngành": "near", "Còn dư địa đòn bẩy": "room"}.get(group)


def _strategy(view: dict | None, signs: list[dict]) -> tuple[dict, dict]:
    """The three CGBA buổi 4 criteria from the ticker's sector comparison (sector_compare.compare_sector) and its quality signs."""
    values, missing = {}, {}
    if view is None:
        values["bcg"] = values["capital"] = None
        missing["bcg"] = missing["capital"] = NO_SECTOR
    else:
        bcg = (view.get("thi_phan") or {}).get("bcg")
        values["bcg"] = BCG_CELLS.get((bcg or {}).get("o"))
        if values["bcg"] is None:
            missing["bcg"] = (bcg or {}).get("ly_do") or "Chưa có thị phần trong ngành để xếp ô"
        capital = view.get("cau_truc_von") or {}
        values["capital"] = _capital(capital)
        if values["capital"] is None:
            missing["capital"] = capital.get("ly_do") or "Chưa xếp được cấu trúc vốn"
    sign = next((x for x in signs if x.get("id") == "short_funds_long"), None)
    flag = (sign or {}).get("flag")
    values["short_funds"] = None if flag is None else "yes" if flag else "no"
    if flag is None:
        missing["short_funds"] = (sign or {}).get("detail") or "Chưa có báo cáo chi tiết để xét"
    return values, missing


class ScreenError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _macd(cell: dict | None) -> str | None:
    state = (cell or {}).get("macd")
    return state.split(",")[0] if state else None


def _dmy(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def average_volume(volumes: dict[date, int], sessions: list[date], *, today: date) -> dict:
    """The matched volume averaged over the last 15 of the market's sessions up to the ticker's newest bar; every one of them must be
    stored: {"average"} or {"reason"}."""
    if not volumes:
        return {"reason": NO_VOLUME}
    last = max(volumes)
    if last < today - timedelta(days=FRESH_DAYS):
        return {"reason": f"Khối lượng đã lưu chỉ tới {last:%d/%m/%Y}"}
    span = sorted(d for d in sessions if d <= last)[-VOLUME_SESSIONS:]
    if len(span) < VOLUME_SESSIONS:
        return {"reason": f"Chưa đủ {VOLUME_SESSIONS} phiên ({len(span)})"}
    gap = next((d for d in span if d not in volumes), None)
    if gap:
        return {"reason": f"Thiếu khối lượng phiên {gap:%d/%m}"}
    return {"average": int((Decimal(sum(volumes[d] for d in span)) / VOLUME_SESSIONS).quantize(Decimal(1), ROUND_HALF_UP))}


def build_rows(*, symbols: list[str], valuation: dict, trend: dict, trend_meta: dict, chains: dict | None, foreign: dict, events: list[dict],
               events_known: set[str], held: set[str], today: date, strategy: dict | None = None, costs: dict | None = None,
               steady: dict | None = None, caps: dict | None = None, volumes: dict | None = None) -> list[dict]:
    """Each ticker's value for every criterion (None with a reason when the data is missing or stale). `trend` holds the Xu hướng
    cells by frame and `trend_meta` that board's session and the one it was compared with; `foreign` the stored sessions (oldest
    first) and each ticker's net foreign value (billion đồng) per session; `events_known` the tickers whose events were read; `strategy`
    each general company's sector comparison (sector_compare.compare_sector), for Ma trận BCG and Cấu trúc vốn; `costs` each ticker's
    cost of capital (market.cost_of_capital), for ROIC so với WACC; `steady` each ticker's
    three years against VN-Index (domain.steadiness); `caps` VNDirect's market cap (đồng) with its day, `volumes` each average_volume."""
    fresh = (today - timedelta(days=FRESH_DAYS)).isoformat()
    trend_date = trend_meta.get("session_date")
    trend_stale = None if trend_date and trend_date >= fresh else f"Bảng Xu hướng chỉ tới {_dmy(trend_date)}" if trend_date else None
    sessions = foreign.get("sessions", [])[-FOREIGN_SESSIONS:]
    foreign_stale = f"Khối ngoại đã lưu chỉ tới {_dmy(sessions[-1])}" if sessions and sessions[-1] < fresh else None
    soon = {e["symbol"] for e in events if e.get("kind") in EVENT_KINDS and e.get("key_date")
            and today.isoformat() <= e["key_date"] <= (today + timedelta(days=EVENT_DAYS)).isoformat()}
    rows = []
    for s in symbols:
        values, missing = {}, {}
        v = valuation.get(s) or {}
        values["verdict"] = v.get("verdict") if v.get("verdict") in CRITERIA["verdict"][1] else None
        if values["verdict"] is None:
            missing["verdict"] = "Chưa đủ số liệu định giá"
        q = (v.get("quality") or {})
        values["quality"] = ((q.get("f_score") or {}).get("level"))
        if values["quality"] is None:
            missing["quality"] = q.get("reason") or "Chưa đủ tiêu chí để xếp mức chất lượng"
        cells = None if trend_stale else trend.get(s)
        d1, w = (cells or {}).get("D1"), (cells or {}).get("W")
        values["macd_d"], values["macd_w"] = _macd(d1), _macd(w)
        # Crossed up = below its signal on the previous board, above now (a sign change of the line alone is not a cross).
        crossed = values["macd_w"] == "up" and bool(w.get("macd_changed")) and _macd({"macd": w.get("previous_macd")}) == "down"
        values["macd_w_cross_up"] = None if values["macd_w"] is None or not trend_meta.get("previous_date") else "yes" if crossed else "no"
        values["rsi_d"] = (d1 or {}).get("zone")
        for key, cell in (("macd_d", d1), ("macd_w", w), ("macd_w_cross_up", w), ("rsi_d", d1)):
            if values[key] is None:
                missing[key] = trend_stale or ("Chưa có trên bảng Xu hướng" if cells is None else (cell or {}).get("reason")
                                               or ("Chưa có phiên trước để so" if key == "macd_w_cross_up" else "Chưa đủ lịch sử giá"))
        labels = None if chains is None else chains.get(s, [])
        values["chain"] = [lab for lab in labels if lab in CRITERIA["chain"][1]] if labels else None
        if not values["chain"]:
            values["chain"] = None
            missing["chain"] = "Chưa đọc được chuỗi giá trị" if chains is None else "Mã không thuộc chuỗi giá trị nào" if not labels \
                else "Chuỗi giá trị chưa duyệt hoặc thiếu dữ liệu"
        nets = foreign.get("values", {}).get(s, {})
        gap = next((d for d in sessions if nets.get(d) is None), None)
        total, values["foreign20"] = None, None
        if len(sessions) < FOREIGN_SESSIONS:
            missing["foreign20"] = f"Chưa đủ {FOREIGN_SESSIONS} phiên khối ngoại ({len(sessions)})"
        elif foreign_stale:
            missing["foreign20"] = foreign_stale
        elif gap:
            missing["foreign20"] = f"Thiếu khối ngoại phiên {gap[8:10]}/{gap[5:7]}"
        else:
            total = sum((Decimal(nets[d]) for d in sessions), Decimal(0))
            values["foreign20"] = "buy" if total > 0 else "sell" if total < 0 else None
            if values["foreign20"] is None:
                missing["foreign20"] = "Khối ngoại 20 phiên cân bằng"
        values["event14"] = None if s not in events_known else "yes" if s in soon else "no"
        if values["event14"] is None:
            missing["event14"] = "Chưa đọc Lịch sự kiện của mã"
        values["held"] = "yes" if s in held else "no"
        flags = {x["id"]: x.get("flag") for x in q.get("signs") or [] if x.get("id") in FORENSIC}
        values["forensic"] = [FORENSIC[k] for k in FORENSIC if flags.get(k)] or (["none"] if False in flags.values() else None)
        if values["forensic"] is None:
            missing["forensic"] = "Chưa tính được M-Score và F-Score Dechow"
        more, lacking = _strategy((strategy or {}).get(s), q.get("signs") or [])
        values.update(more)
        missing.update(lacking)
        spread = ((costs or {}).get(s) or {}).get("roic_wacc") or {}
        destroys = spread.get("huy_gia_tri")
        values["roic_wacc"] = None if destroys is None else "destroy" if destroys else "create"
        if destroys is None:
            missing["roic_wacc"] = spread.get("ly_do") or "Chưa tính được chi phí vốn"
        dcf = ((costs or {}).get(s) or {}).get("dcf") or {}
        implied, base = dcf.get("tang_truong_ngam_dinh"), dcf.get("tang_truong_goc")
        values["implied_growth"] = None if implied is None or base is None else \
            "negative" if Decimal(implied) < 0 else "low" if Decimal(implied) <= Decimal(base) else "high"
        if values["implied_growth"] is None:
            missing["implied_growth"] = dcf.get("reason") or ("Chưa có tăng trưởng dài hạn" if dcf else "Chưa tính được chi phí vốn")
        peer_gap = (valuation.get(s) or {}).get("peer_gap")
        for key in ("pe", "pb"):
            gap = (peer_gap or {}).get(key) or {}
            values[f"{key}_sector"] = gap.get("level")
            if values[f"{key}_sector"] is None:
                missing[f"{key}_sector"] = gap.get("reason") or NO_PEER_GROUP
        years = (steady or {}).get(s) or {"reason": "Chưa có giá dài hạn"}
        values["beat3y"], values["fall3y"] = levels(years) if "beat" in years else (None, None)
        if "beat" not in years:
            missing["beat3y"] = missing["fall3y"] = years["reason"]
        cap = (caps or {}).get(s)
        amount = None if cap is None or cap["date"] < fresh else Decimal(cap["value"])
        values["cap"] = None if amount is None else "from" if amount >= CAP_FLOOR else "under"
        if amount is None:
            missing["cap"] = "VNDirect chưa có vốn hóa của mã" if cap is None else f"Vốn hóa đã lưu chỉ tới {_dmy(cap['date'])}"
        traded = (volumes or {}).get(s) or {"reason": NO_VOLUME}
        average = traded.get("average")
        values["volume15"] = None if average is None else "from" if average >= VOLUME_FLOOR else "under"
        if average is None:
            missing["volume15"] = traded["reason"]
        rows.append({"symbol": s, "cap": None if amount is None else format(amount.quantize(Decimal(1)), "f"), "volume15": average, "values": values, "missing": missing, "steady": years if "beat" in years else None,
                     "foreign20_bn": None if total is None else format(total.quantize(Decimal("0.01"), ROUND_HALF_UP), "f")})
    return rows


def match(criteria: dict, row: dict) -> tuple[bool, list[str]]:
    """(matched, criteria without data). A criterion with no value for the ticker fails the match."""
    lacking, ok = [], True
    for key, wanted in criteria.items():
        value = row["values"].get(key)
        if value is None:
            lacking.append(key)
            ok = False
        elif not (set(value) & set(wanted) if isinstance(value, list) else value in wanted):
            ok = False
    return ok, lacking


def validate_screen(raw: dict) -> dict:
    name = str(raw.get("name") or "").strip()
    if not name or len(name) > 60:
        raise ScreenError("name_required", "Đặt tên bộ lọc (tối đa 60 ký tự).")
    criteria = raw.get("criteria") or {}
    if not criteria:
        raise ScreenError("criteria_required", "Chọn ít nhất một tiêu chí.")
    kept = {}
    for key, values in criteria.items():
        if key not in CRITERIA or not isinstance(values, list) or not values or any(v not in CRITERIA[key][1] for v in values):
            raise ScreenError("invalid_criteria", "Tiêu chí không hợp lệ.")
        kept[key] = [v for v in CRITERIA[key][1] if v in values]
    return {"id": str(raw.get("id") or uuid.uuid4().hex[:12])[:32], "name": name, "criteria": kept, "notify": bool(raw.get("notify"))}


def entered(previous: dict[str, list[str]], current: dict[str, list[str]]) -> dict[str, list[str]]:
    """Tickers new to each screen since the last check; a screen seen for the first time is only a baseline."""
    out = {}
    for sid, symbols in current.items():
        if sid in previous:
            new = [s for s in symbols if s not in set(previous[sid])]
            if new:
                out[sid] = new
    return out
