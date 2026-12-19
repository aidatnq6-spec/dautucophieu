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
    row = {"phien": n, "beta": None, "r2": None, "rieng": None, "so_phien": min(len(pairs), n), "ly_do": None}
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
    row.update(beta=_q(sxy / sxx), r2=_q(r2), rieng=_q(1 - r2))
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
    return {"khung": khung, "vn30": vn, "den_ngay": pairs[-1][0] if pairs else None, "luu_y": NOTE}


def liquidity(volumes: list[int]) -> dict:
    """Average matched volume over the last 20 sessions (oldest first in), flagged below the floor; no volume gives a reason."""
    last = volumes[-LIQUIDITY_SESSIONS:]
    if not last:
        return {"khop_binh_quan": None, "so_phien": 0, "nguong": LIQUIDITY_FLOOR, "kem_tin_cay": None, "ly_do": "Chưa có khối lượng khớp của mã"}
    avg = round(sum(last) / len(last))
    return {"khop_binh_quan": avg, "so_phien": len(last), "nguong": LIQUIDITY_FLOOR, "kem_tin_cay": avg < LIQUIDITY_FLOOR, "ly_do": None}
