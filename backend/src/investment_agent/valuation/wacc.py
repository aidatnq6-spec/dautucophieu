"""Chi phí vốn bình quân (WACC), CGBA Module 3 bài 3.2 (owner, 16/12/2026):

    WACC = D/(D+E) × Kd × (1 − T) + E/(D+E) × Ke,   β không đòn bẩy = β ÷ (1 + (1 − T) × D/E)

D is short- plus long-term borrowing and E the equity, both at book value in the latest quarter of the statements (as the lesson does:
HPG Q2/2020, 22.014 + 20.652 against 52.581 tỷ). Kd is four quarters of interest over the average borrowing of the latest quarter and
the one a year before, floored at Rf (the 10-year bond yield, the lesson's floor for a cost of debt): an actual cost below Rf mostly
means capitalised interest or very little debt. T is the 20% corporate tax of the lesson's examples. Ke is the CAPM hint. A missing
input gives a reason instead of a number; a hint shown next to the owner's required return, never applied to it.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

TAX = Decimal("0.2")
NOTE = ("WACC = D/(D+E) × Kd × (1 − T) + E/(D+E) × Ke (CGBA bài 3.2). D là vay ngắn và dài hạn, E là vốn chủ, theo sổ sách quý mới nhất; "
        "Kd là lãi vay 4 quý ÷ nợ vay bình quân (quý mới nhất và cùng kỳ năm trước), không thấp hơn Rf; T = 20% như ví dụ của bài. "
        "Chỉ để tham khảo, không đổi lợi suất yêu cầu.")


def _d(value) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return d if d.is_finite() else None


def _plain(d: Decimal | None) -> str | None:
    if d is None:
        return None
    s = format(d.quantize(Decimal("0.0001"), ROUND_HALF_UP).normalize(), "f")
    return "0" if s in ("-0", "0E-4") else s


def _end(quarter: str) -> str:
    year, n = quarter.split("-Q")
    return {"1": "31/03", "2": "30/06", "3": "30/09", "4": "31/12"}[n] + f"/{year}"


def _shift(quarter: str, back: int) -> str:
    year, n = quarter.split("-Q")
    index = int(year) * 4 + int(n) - 1 - back
    return f"{index // 4}-Q{index % 4 + 1}"


def unlevered_beta(beta: Decimal, debt: Decimal, equity: Decimal, tax: Decimal = TAX) -> Decimal:
    return beta / (1 + (1 - tax) * debt / equity)


def _debt(row: dict) -> Decimal:
    return (_d(row.get("st_debt")) or Decimal(0)) + (_d(row.get("lt_debt")) or Decimal(0))


def wacc(*, quarters: dict | None, rf, beta, ke) -> dict:
    """WACC with each of its parts; ratios as decimal strings (0.0861 for 8,61%), money in đồng."""
    out = {"quy": None, "no_vay": None, "von_chu": None, "lai_vay_4_quy": None, "kd_thuc_te": None, "kd": None, "kd_la_rf": False,
           "thue": _plain(TAX), "ty_le_no": None, "ty_le_von_chu": None, "ke": ke, "beta_khong_no": None, "wacc": None, "reason": None, "luu_y": NOTE}
    keys = sorted(quarters or {})
    if not keys:
        return {**out, "reason": "Chưa có báo cáo theo quý (chỉ doanh nghiệp thường)"}
    latest = keys[-1]
    row = quarters[latest]
    equity = _d(row.get("equity"))
    out["quy"] = latest
    if equity is None:
        return {**out, "reason": f"Quý {_end(latest)} chưa có vốn chủ"}
    if equity <= 0:
        return {**out, "reason": f"Vốn chủ quý {_end(latest)} âm: không tính được tỷ trọng"}
    before = quarters.get(_shift(latest, 4)) or {}
    if _d(before.get("equity")) is None:
        return {**out, "reason": f"Thiếu quý {_end(_shift(latest, 4))} để tính nợ vay bình quân"}
    debt = _debt(row)
    average = (debt + _debt(before)) / 2
    weight = debt / (debt + equity)
    out.update(no_vay=format(debt.normalize(), "f"), von_chu=format(equity.normalize(), "f"), ty_le_no=_plain(weight),
               ty_le_von_chu=_plain(1 - weight))
    kd = None
    if average > 0:
        interest = Decimal(0)
        for k in (_shift(latest, back) for back in (3, 2, 1, 0)):
            part = _d((quarters.get(k) or {}).get("interest"))
            if part is None:
                return {**out, "reason": f"Thiếu chi phí lãi vay quý {_end(k)}"}
            interest += part
        if interest <= 0:
            return {**out, "reason": "Chi phí lãi vay 4 quý không dương mà vẫn có vay"}
        actual = interest / average
        floor = _d(rf) / 100 if _d(rf) is not None else None
        kd = max(actual, floor) if floor is not None else actual
        out.update(lai_vay_4_quy=format(interest.normalize(), "f"), kd_thuc_te=_plain(actual), kd=_plain(kd),
                   kd_la_rf=floor is not None and floor > actual)
    b, k_e = _d(beta), _d(ke)
    if b is not None:
        out["beta_khong_no"] = _plain(unlevered_beta(b, debt, equity))
    if k_e is None:
        return {**out, "reason": "Chưa có Ke (thiếu Rf, beta hoặc ERP)"}
    cost = weight * (kd or Decimal(0)) * (1 - TAX) + (1 - weight) * k_e
    return {**out, "wacc": _plain(cost)}


# ROIC dưới WACC (owner, 16/12/2026; CGBA bài 3.2, threshold the lesson's own): a company earning less on its invested capital than the
# capital costs destroys value as it grows. ROIC is VNDirect's four-quarter average (ROIC_TR_AVG4Q), compared only in the quarter of the WACC.
ROIC = "ROIC_TR_AVG4Q"
SPREAD_NOTE = ("ROIC 4 quý (VNDirect) so với WACC cùng quý (CGBA bài 3.2): ROIC dưới WACC là hủy giá trị. WACC là ước tính từ beta, ERP và "
               "Kd nên chênh lệch nhỏ chỉ để tham khảo.")


def value_spread(w: dict, ratios: dict | None) -> dict:
    """ROIC − WACC and whether the company destroys value, or the reason it cannot be told."""
    out = {"quy": w.get("quy"), "roic": None, "wacc": w.get("wacc"), "chenh_lech": None, "huy_gia_tri": None, "cau": None, "ly_do": None,
           "luu_y": SPREAD_NOTE}
    if not w.get("wacc"):
        return {**out, "ly_do": f"Chưa có WACC: {w.get('reason') or 'thiếu số'}"}
    dated = sorted(k for k, row in (ratios or {}).items() if _d((row or {}).get(ROIC)) is not None)
    if not dated:
        return {**out, "ly_do": "Chưa có ROIC 4 quý (VNDirect)"}
    year, n = w["quy"].split("-Q")
    end = f"{year}-{('03-31', '06-30', '09-30', '12-31')[int(n) - 1]}"
    if dated[-1] != end:
        last = dated[-1]
        return {**out, "ly_do": f"ROIC mới tới quý {last[8:10]}/{last[5:7]}/{last[:4]}, WACC tính ở quý {_end(w['quy'])}"}
    roic, cost = _d(ratios[end][ROIC]), _d(w["wacc"])
    destroys = roic < cost
    return {**out, "roic": _plain(roic), "chenh_lech": _plain(roic - cost), "huy_gia_tri": destroys,
            "cau": "ROIC thấp hơn WACC: mỗi đồng vốn đầu tư thêm làm giảm giá trị doanh nghiệp." if destroys
            else "ROIC không thấp hơn WACC: doanh nghiệp tạo ra giá trị trên vốn đầu tư."}
