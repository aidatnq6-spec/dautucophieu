"""Beta theo nhiều khung (CGBA buổi 6, owner 19/12/2026): β = Cov(Ri, Rm) / Var(Rm) on daily returns of the stored closes
over the last 100, 250 and 500 sessions against VN-Index, and 250 sessions against VN30. R² is the share of the ticker's
daily moves that the market explains (systematic risk); 1 − R² is the company's own (unsystematic) share. VNDirect's BETA
matches the 250-session beta against VN-Index (median gap 0,008 on the watchlist, 19/12/2026).

Returns pair only the sessions both series hold: a session one of them lacks is skipped, never filled. A window short of
its sessions gives a reason instead of a beta.
"""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

WINDOWS = (100, 250, 500)
VN30_WINDOW = 250
LIQUIDITY_SESSIONS = 20
T_SIGNIFICANT = Decimal(-2)  # beta âm có ý nghĩa thống kê: t ≤ −2 (owner 19/12/2026)
LIQUIDITY_FLOOR = 100_000  # cp/phiên: below it the beta is marked unreliable (CGBA buổi 6, owner 19/12/2026); Ke keeps the ticker's beta
NOTE = ("β = hiệp phương sai lợi suất ngày của mã với chỉ số ÷ phương sai lợi suất chỉ số. BETA của VNDirect tương ứng khung 250 phiên "
        "so với VN-Index. R² là phần biến động do thị trường (rủi ro hệ thống); 1 − R² là phần riêng của công ty, đa dạng hóa giảm được.")

Series = list[tuple[datetime, float]]


def paired_returns(stock: Series, index: Series) -> list[tuple[str, float, float]]:
    """(date, stock return, index return) over consecutive sessions both series hold, oldest first."""
    a = {t.date(): v for t, v in stock}
    b = {t.date(): v for t, v in index}
    days = sorted(set(a) & set(b))
    out = []
    for d0, d1 in zip(days, days[1:]):
        if a[d0] > 0 and a[d1] > 0 and b[d0] > 0 and b[d1] > 0:
            out.append((d1.isoformat(), a[d1] / a[d0] - 1, b[d1] / b[d0] - 1))
    return out


def _q(x: float) -> str:
    return str(Decimal(repr(x)).quantize(Decimal("0.0001"), ROUND_HALF_UP))


def window_beta(pairs: list[tuple[str, float, float]], n: int, name: str) -> dict:
    row = {"phien": n, "beta": None, "r2": None, "rieng": None, "t": None, "so_phien": min(len(pairs), n), "ly_do": None}
    if len(pairs) < n:
        row["ly_do"] = f"Chưa đủ {n} phiên chung với {name} (có {len(pairs)})"
        return row
    xs = [p[2] for p in pairs[-n:]]
    ys = [p[1] for p in pairs[-n:]]
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx == 0:
        row["ly_do"] = f"{name} không biến động trong khung này"
        return row
    r2 = min(1.0, sxy * sxy / (sxx * syy)) if syy else 0.0
    beta = sxy / sxx
    # t = β ÷ sai số chuẩn của β (hồi quy một biến); residuals of an exact line give no noise: t stays None
    resid = max(0.0, syy - beta * sxy)
    t = beta / ((resid / (n - 2)) / sxx) ** 0.5 if resid > 0 and n > 2 else None
    row.update(beta=_q(beta), r2=_q(r2), rieng=_q(1 - r2), t=_q(t) if t is not None else None)
    return row


def beta_profile(stock: Series, vnindex: Series, vn30: Series) -> dict:
    """Beta, R² and 1 − R² per window, each with its reason when missing; den_ngay is the last session paired with VN-Index."""
    pairs = paired_returns(stock, vnindex)
    if not stock:
        missing = "Chưa có chuỗi giá ngày của mã"
        khung = [{"phien": n, "beta": None, "r2": None, "rieng": None, "so_phien": 0, "ly_do": missing} for n in WINDOWS]
    elif not vnindex:
        khung = [{"phien": n, "beta": None, "r2": None, "rieng": None, "so_phien": 0, "ly_do": "Chưa có chuỗi giá VN-Index"} for n in WINDOWS]
    else:
        khung = [window_beta(pairs, n, "VN-Index") for n in WINDOWS]
    if not vn30:
        vn = {"phien": VN30_WINDOW, "beta": None, "r2": None, "rieng": None, "so_phien": 0, "ly_do": "Chưa có chuỗi giá VN30"}
    else:
        vn = window_beta(paired_returns(stock, vn30), VN30_WINDOW, "VN30")
    # Beta âm (CGBA buổi 6 phần 2, owner 19/12/2026): rare for a listed stock, so the data is checked first, but only when the beta is
    # below zero by two standard errors or more (t ≤ −2); a small negative one inside the noise reads as near zero (owner, 19/12/2026)
    rows = [(k, "VN-Index") for k in khung] + [(vn, "VN30")]
    below = [(row, name) for row, name in rows if row["beta"] is not None and Decimal(row["beta"]) < 0]
    negative = [f"{row['phien']} phiên {name}" for row, name in below if row["t"] is None or Decimal(row["t"]) <= T_SIGNIFICANT]
    near = [f"{row['phien']} phiên {name}" for row, name in below if row["t"] is not None and Decimal(row["t"]) > T_SIGNIFICANT]
    warning = f"Beta âm ở khung {', '.join(negative)}: kiểm tra dữ liệu (giá đã điều chỉnh, phiên thiếu) trước khi dùng" if negative else None
    note = (f"Beta ở khung {', '.join(near)} âm nhưng không khác 0 có ý nghĩa thống kê (|t| < 2): mã gần như không đi theo thị trường "
            "trong khung này") if near else None
    return {"khung": khung, "vn30": vn, "den_ngay": pairs[-1][0] if pairs else None, "beta_am": negative, "canh_bao": warning,
            "gan_0": near, "ghi_chu": note, "luu_y": NOTE}


def liquidity(volumes: list[int]) -> dict:
    """Average matched volume over the last 20 sessions (oldest first in), flagged below the floor; no volume gives a reason."""
    last = volumes[-LIQUIDITY_SESSIONS:]
    if not last:
        return {"khop_binh_quan": None, "so_phien": 0, "nguong": LIQUIDITY_FLOOR, "kem_tin_cay": None, "ly_do": "Chưa có khối lượng khớp của mã"}
    avg = round(sum(last) / len(last))
    return {"khop_binh_quan": avg, "so_phien": len(last), "nguong": LIQUIDITY_FLOOR, "kem_tin_cay": avg < LIQUIDITY_FLOOR, "ly_do": None}


DLOM = Decimal("0.01")  # chiết khấu thiếu thanh khoản (CGBA buổi 6 phần 2, owner 19/12/2026): 1 điểm % on Ke, reference only


def with_dlom(flow: dict, ke) -> dict:
    """The liquidity check with Ke + 1 point beside it when the beta is marked unreliable; Ke itself is never changed."""
    k = Decimal(str(ke)) if ke not in (None, "") else None
    plus = str((k + DLOM).quantize(Decimal("0.0001"), ROUND_HALF_UP)) if flow.get("kem_tin_cay") is True and k is not None else None
    return {**flow, "dlom": str(DLOM), "ke_dlom": plus}
