"""Tương quan ngành với VN-Index (MAI buổi 5, owner 20/12/2026): each ICB level-2 sector's daily move, the plain average over HOSE's tickers,
against VN-Index over 250 and 500 sessions, and what the sector did on the sessions VN-Index fell 1% or more. The labels are the owner's.

A ticker's move is between two VN-Index sessions in a row, both with its adjusted close; a gap is never bridged. Prices are refreshed in turns,
so a session counts for a sector only when at least half its tickers have a move. Pure: no I/O, no recommendation."""

from __future__ import annotations

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

WINDOWS = (250, 500)
LABEL_WINDOW, HIGH, LOW, MIN_TICKERS = 250, 0.8, 0.6, 5  # owner 20/12/2026
FALL = -0.01
ATTACK, MIDDLE, DEFEND = "tấn công", "trung gian", "phòng thủ"
NOTE = ("Mỗi phiên, mức đổi của ngành là bình quân cộng các mã HOSE cùng ngành ICB cấp 2 (giá đã điều chỉnh, không theo vốn hóa). Tương quan đo mức đi cùng "
        "VN-Index, beta đo biên độ so với VN-Index. Nhãn theo ngưỡng bạn đặt, khung 250 phiên: tương quan từ 0,8 là tấn công, tối đa 0,6 là phòng thủ, còn lại "
        "trung gian; ngành dưới 5 mã không gắn nhãn. Ngành lớn như ngân hàng, bất động sản nằm nhiều trong chính VN-Index nên tương quan cao một phần vì vậy; mã ít "
        "giao dịch kéo tương quan và beta của ngành xuống. Mô tả quá khứ, không khuyến nghị.")


def _two(x: float) -> str:
    v = Decimal(repr(x)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return str(v if v else Decimal("0.00"))


def label_of(correlation: float) -> str:
    """On the figure as the table shows it, so that 0,80 is never called below 0,8."""
    correlation = float(_two(correlation))
    return ATTACK if correlation >= HIGH else DEFEND if correlation <= LOW else MIDDLE


def _moves(closes: dict[str, float], steps: list[tuple[str, str]]) -> dict[str, float]:
    return {b: closes[b] / closes[a] - 1 for a, b in steps if closes.get(a, 0) > 0 and closes.get(b, 0) > 0}


def _window(pairs: list[tuple[float, float]], n: int) -> tuple[dict, float | None]:
    row = {"phien": n, "tuong_quan": None, "beta": None, "ly_do": None}
    if len(pairs) < n:
        return {**row, "ly_do": f"Chưa đủ {n} phiên (có {len(pairs)})"}, None
    ys, xs = zip(*pairs[-n:])
    mx, my = sum(xs) / n, sum(ys) / n
    sxx, syy = sum((x - mx) ** 2 for x in xs), sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return {**row, "ly_do": "Giá không đổi trong khung này"}, None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    r = max(-1.0, min(1.0, sxy / (sxx * syy) ** 0.5))
    return {**row, "tuong_quan": _two(r), "beta": _two(sxy / sxx)}, r


def sector_board(closes: dict[str, dict[str, float]], sectors: dict[str, str], index: dict[str, float]) -> dict:
    """closes: ticker -> {ISO day: adjusted close}; sectors: ticker -> sector name; index: {ISO day: VN-Index close}."""
    if not index:
        return {"ly_do": "Chưa có chuỗi giá VN-Index trong kho"}
    groups: dict[str, list[str]] = defaultdict(list)
    for s in sorted(closes):
        if closes[s] and s in sectors:
            groups[sectors[s]].append(s)
    if not groups:
        return {"ly_do": "Chưa có giá của các mã HOSE trong kho"}
    days = sorted(index)
    steps = list(zip(days, days[1:]))
    market, rows = _moves(index, steps), []
    for name, tickers in groups.items():
        total, count = defaultdict(float), defaultdict(int)
        for s in tickers:
            for d, v in _moves(closes[s], steps).items():
                total[d] += v
                count[d] += 1
        valid = [d for d in days if d in market and count[d] and count[d] * 2 >= len(tickers)]
        pairs = [(total[d] / count[d], market[d]) for d in valid]
        windows, marks = zip(*(_window(pairs, n) for n in WINDOWS))
        r, short = marks[WINDOWS.index(LABEL_WINDOW)], windows[WINDOWS.index(LABEL_WINDOW)]["ly_do"]
        falls = [(a, b) for a, b in pairs[-LABEL_WINDOW:] if b <= FALL] if r is not None else []
        why = short or (f"Ngành chỉ có {len(tickers)} mã có giá, cần ít nhất {MIN_TICKERS}" if len(tickers) < MIN_TICKERS else None)
        rows.append((r, {"nganh": name, "so_ma": len(tickers), "khung": list(windows), "nhan": None if why else label_of(r), "ly_do_nhan": why,
                         "phien_giam": {"so_phien": len(falls), "nganh": _two(100 * sum(a for a, _ in falls) / len(falls)),
                                        "vn_index": _two(100 * sum(b for _, b in falls) / len(falls))} if falls else None,
                         "den_ngay": valid[-1] if valid else None}))
    rows.sort(key=lambda p: (p[0] is None, -(p[0] or 0), p[1]["nganh"]))
    return {"nganh": [row for _, row in rows], "den_ngay": days[-1], "luu_y": NOTE}
