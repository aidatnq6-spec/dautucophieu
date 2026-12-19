"""Đường thị trường chứng khoán, SML (CGBA buổi 6, owner 19/12/2026): each watched ticker's 250-session return against the
CAPM line E(R) = Rf + β × (Rm − Rf), with β its own 250-session beta against VN-Index (beta_profile), Rm the VN-Index return
over the last 250 sessions and Rf the 10-year government bond yield. Above the line is a positive alpha. β < 1 is phòng thủ,
β > 1 tấn công (owner, no neutral band). Returns are on the stored adjusted closes. A ticker without the inputs carries a
reason, never a filled number.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from investment_agent.valuation.beta_profile import Series, paired_returns, window_beta

SESSIONS = 250
NOTE = ("Lợi suất 250 phiên trên giá đã điều chỉnh; kỳ vọng theo CAPM = Rf + β × (Rm − Rf), với β 250 phiên so với VN-Index, "
        "Rm là lợi suất VN-Index cùng 250 phiên, Rf là lợi suất TPCP 10 năm. Trên đường là alpha dương trong quá khứ, không phải dự báo.")


def _q(x: float) -> str:
    return str(Decimal(repr(x)).quantize(Decimal("0.0001"), ROUND_HALF_UP))


def _kind(beta: float) -> str:
    return "phong_thu" if beta < 1 else "tan_cong" if beta > 1 else "bang_thi_truong"


def sml_board(closes: dict[str, Series], vnindex: Series, *, rf: dict | None) -> dict:
    """rf is {"value": percent string, "date"}; the board's rf goes out as a ratio string."""
    out = {"phien": SESSIONS, "rf": None, "rm": None, "tu_ngay": None, "den_ngay": None, "rows": [], "ly_do": None, "luu_y": NOTE}
    try:
        rf_ratio = float(Decimal(str(rf["value"])) / 100) if rf else None
    except (InvalidOperation, KeyError):
        rf_ratio = None
    if rf_ratio is None:
        out["ly_do"] = "Chưa có lợi suất trái phiếu Chính phủ 10 năm"
        return out
    index = [(t, v) for t, v in vnindex if v > 0]
    if len(index) <= SESSIONS:
        out["ly_do"] = f"Chưa đủ {SESSIONS} phiên VN-Index"
        return out
    rm = index[-1][1] / index[-SESSIONS - 1][1] - 1
    last = index[-1][0].date().isoformat()
    out.update(rf={"value": _q(rf_ratio), "date": rf.get("date")}, rm=_q(rm), tu_ngay=index[-SESSIONS - 1][0].date().isoformat(), den_ngay=last)
    for symbol in sorted(closes):
        pairs = paired_returns(closes[symbol], vnindex)
        w = window_beta(pairs, SESSIONS, "VN-Index")
        row = {"symbol": symbol, "beta": w["beta"], "loai": None, "loi_suat": None, "ky_vong": None, "alpha": None, "tren_duong": None,
               "ly_do": w["ly_do"] if closes[symbol] else "Chưa có chuỗi giá ngày của mã"}
        if w["beta"] is not None:
            beta = float(w["beta"])
            row["loai"] = _kind(beta)
            if pairs[-1][0] != last:
                row["ly_do"] = f"Giá của mã dừng ở {pairs[-1][0]}, VN-Index đến {last}"
            else:
                growth = 1.0
                for _, r, _ in pairs[-SESSIONS:]:
                    growth *= 1 + r
                expected = rf_ratio + beta * (rm - rf_ratio)
                row.update(loi_suat=_q(growth - 1), ky_vong=_q(expected), alpha=_q(growth - 1 - expected), tren_duong=growth - 1 > expected)
        out["rows"].append(row)
    return out
