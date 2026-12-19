"""Cấu trúc vốn tối ưu (CGBA buổi 6 phần 2, owner 19/12/2026): Damodaran's cost of capital approach as in the lesson's HPG model.
Firm value V = debt + market cap is held; at each debt ratio D/(D+E) from 0% to 90% the beta is relevered from the unlevered beta
(Hamada, market D/E), Ke = Rf + β × ERP, the interest D × Kd gives the coverage EBIT ÷ interest, its rating gives Kd = Rf + country
spread + rating spread (iterated until the rating holds), the tax shield is capped at EBIT when interest exceeds it, and
WACC = D/V × Kd × (1 − t) + E/V × Ke. The lowest WACC is the optimum; the current ratio sits left of it (room to borrow) or right
(too much debt). The same at today's price ±20% shows how the optimum moves with the price. EBIT is the last four quarters'.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

TAX = Decimal("0.2")
LEVELS = [Decimal(i) / 10 for i in range(10)]
PRICE_SHIFTS = (Decimal("-0.2"), Decimal(0), Decimal("0.2"))
NEAR = Decimal("0.05")
FLAT = Decimal("0.001")  # today's WACC within 0,1 point of the lowest: too close to call
NOTE = ("Mô hình chi phí vốn của Damodaran (CGBA buổi 6 phần 2): giữ tổng giá trị nợ vay + vốn hóa, thử tỷ lệ nợ 0–90%; mỗi mức tái đòn bẩy "
        "beta không nợ ra Ke, lãi vay giả định ra hạng tổng hợp và Kd, lá chắn thuế giới hạn ở EBIT; WACC thấp nhất là cấu trúc vốn tối ưu. "
        "Kd neo theo Kd thực tế của mã: phần bù trên Rf ngoài spread của hạng hiện tại giữ nguyên, chỉ spread đổi theo hạng; không thấp hơn Rf. "
        "EBIT 4 quý giữ nguyên ở mọi mức nợ; đường thường rất phẳng quanh đáy nên chênh lệch WACC dưới 0,1 điểm không đủ kết luận; "
        "mô hình, không phải khuyến nghị vay hay trả nợ.")


def _d(v) -> Decimal | None:
    try:
        d = Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return d if d.is_finite() else None


def _q(d: Decimal | None, places: str = "0.0001") -> str | None:
    return str(d.quantize(Decimal(places), ROUND_HALF_UP)) if d is not None else None


def _rate(rows: list[dict], coverage: Decimal) -> dict:
    hit = [r for r in rows if Decimal(r["tu"]) <= coverage]
    return hit[-1] if hit else rows[0]


def _level(w: Decimal, *, value: Decimal, ebit: Decimal, beta_u: Decimal, rf: Decimal, erp: Decimal, cs: Decimal, rows: list[dict]) -> dict:
    debt, equity = w * value, (1 - w) * value
    beta = beta_u * (1 + (1 - TAX) * debt / equity)
    ke = rf + beta * erp
    row = {"ty_le_no": _q(w, "0.01"), "beta": _q(beta), "ke": _q(ke), "he_so": None, "hang": None, "kd": None, "thue": _q(TAX), "wacc": _q(ke)}
    if debt == 0:
        return {**row, "_wacc": ke}
    kd = max(rf + cs + Decimal(rows[-1]["spread"]), rf)  # start at the best rating, then follow the coverage; never below Rf
    seen: list[Decimal] = []
    for _ in range(20):
        coverage = ebit / (debt * kd)
        rated = _rate(rows, coverage)
        new = max(rf + cs + Decimal(rated["spread"]), rf)
        if new == kd:
            break
        if new in seen:  # two ratings in turn: keep the dearer one
            new = max(new, kd)
            rated = _rate(rows, ebit / (debt * new))
            kd = new
            break
        seen.append(kd)
        kd = new
    interest = debt * kd
    tax = TAX if ebit >= interest else TAX * max(ebit, Decimal(0)) / interest
    wacc = w * kd * (1 - tax) + (1 - w) * ke
    return {**row, "he_so": _q(ebit / interest, "0.01"), "hang": rated["hang"], "kd": _q(kd), "thue": _q(tax), "wacc": _q(wacc), "_wacc": wacc}


def _side(current: Decimal, best: Decimal) -> str:
    return "gan_toi_uu" if abs(current - best) <= NEAR else "trai" if current < best else "phai"


def _curve(*, debt: Decimal, cap: Decimal, ebit: Decimal, beta: Decimal, rf: Decimal, erp: Decimal, cs: Decimal, rows: list[dict]) -> dict:
    value = debt + cap
    beta_u = beta / (1 + (1 - TAX) * debt / cap)
    kw = dict(value=value, ebit=ebit, beta_u=beta_u, rf=rf, erp=erp, cs=cs, rows=rows)
    levels = [_level(w, **kw) for w in LEVELS]
    best = min(levels, key=lambda r: r["_wacc"])
    w_now = debt / value
    now = _level(w_now, **kw)
    return {"beta_khong_no": _q(beta_u), "ty_le_no_hien_tai": _q(w_now), "wacc_hien_tai": now["wacc"], "hang_hien_tai": now["hang"],
            "ty_le_no_toi_uu": best["ty_le_no"], "wacc_toi_thieu": best["wacc"], "chenh_wacc": _q(max(now["_wacc"] - best["_wacc"], Decimal(0))),  # today's ratio may sit between two levels, a hair below both
            "nhanh": _side(w_now, Decimal(best["ty_le_no"])),
            "duong": [{k: v for k, v in r.items() if k != "_wacc"} for r in levels]}


def _pct(x) -> str:
    return f"{Decimal(x) * 100:.2f}".replace(".", ",").replace("-", "−")


def _edge_note(curve: dict, anchor: dict) -> str | None:
    """Why the lowest WACC sits at 90%, the last level tried (owner, 19/12/2026): the model's limit, not room to borrow."""
    if curve["ty_le_no_toi_uu"] != _q(LEVELS[-1], "0.01"):
        return None
    top = curve["duong"][-1]
    premium = (f"; Kd neo theo Kd thực tế nên phần bù trên Rf ngoài spread của hạng là {_pct(anchor['phan_bu'])} điểm"
               if anchor and anchor.get("cach") == "kd_thuc_te" else "")
    return (f"Đường WACC còn đi xuống tới mức nợ 90%, biên của mô hình: EBIT 4 quý giữ nguyên ở mọi mức nợ nên ở 90% hạng vẫn là "
            f"{top['hang']}, Kd mô hình {_pct(top['kd'])}% vẫn thấp xa Ke {_pct(top['ke'])}%{premium}. Mô hình không tính chi phí kiệt quệ "
            "tài chính ngoài spread của hạng, nên mức 90% là giới hạn của mô hình, không phải dư địa vay thật")


def optimal_structure(*, quarters: dict | None, debt, market_cap, beta, rf, erp, country_spread, table: dict | None, kd_actual=None) -> dict:
    """rf and erp in percent, country_spread a ratio; the curve at today's price, and the current and optimal ratios at price ±20%.
    Kd is anchored on the actual cost of debt when there is one (owner, cách C): the premium over Rf beyond today's rating spread
    (Kd thực tế − Rf − spread of the rating its actual coverage earns) stands in for the country spread at every level."""
    out = {"quy": None, "ebit_4_quy": None, "no_vay": None, "von_hoa": None, "ngay_bang": (table or {}).get("ngay_so_lieu"), "do_nhay": [],
           "moc_kd": None, "phang": None, "bien": None, "giai_thich_bien": None,
           "duong": [], "ly_do": None, "luu_y": NOTE}
    keys = sorted(quarters or {})[-4:]
    parts = [((quarters or {})[k].get("pbt"), (quarters or {})[k].get("interest")) for k in keys]
    if len(keys) < 4 or any(_d(p) is None or _d(i) is None for p, i in parts):
        return {**out, "ly_do": "Chưa đủ 4 quý có lợi nhuận trước thuế và chi phí lãi vay"}
    ebit = sum(_d(p) + abs(_d(i)) for p, i in parts)
    out.update(quy=keys[-1], ebit_4_quy=format(ebit.normalize(), "f"))
    d, cap, b = _d(debt), _d(market_cap), _d(beta)
    r, e, cs = _d(rf), _d(erp), _d(country_spread)
    for value, reason in ((d, "Chưa có nợ vay quý gần nhất"), (cap, "Chưa có vốn hóa VNDirect"), (b, "Chưa có beta của mã"),
                          (r, "Chưa có lợi suất trái phiếu 10 năm"), (e, "Chưa có ERP"), (cs, "Chưa có default spread quốc gia của Damodaran"),
                          ((table or {}).get("bang"), "Chưa tải được bảng xếp hạng tổng hợp của Damodaran")):
        if value is None:
            return {**out, "ly_do": reason}
    if cap <= 0:
        return {**out, "ly_do": "Vốn hóa không dương"}
    if ebit <= 0:
        return {**out, "ly_do": "EBIT 4 quý không dương: vay thêm không có lá chắn thuế, mô hình không chỉ ra mức nợ tối ưu"}
    rows = sorted(table["bang"], key=lambda x: Decimal(x["tu"]))
    interest = sum(abs(_d(i)) for _, i in parts)
    actual = _d(kd_actual)
    if actual is not None and interest > 0:
        today = _rate(rows, ebit / interest)
        cs = actual - r / 100 - Decimal(today["spread"])
        out["moc_kd"] = {"cach": "kd_thuc_te", "phan_bu": _q(cs), "hang_thuc_te": today["hang"]}
    else:
        out["moc_kd"] = {"cach": "spread_quoc_gia", "phan_bu": _q(cs), "hang_thuc_te": None}
    args = dict(debt=d, ebit=ebit, beta=b, rf=r / 100, erp=e / 100, cs=cs, rows=rows)
    base = _curve(cap=cap, **args)
    out.update(no_vay=format(d.normalize(), "f"), von_hoa=format(cap.normalize(), "f"), phang=Decimal(base["chenh_wacc"]) < FLAT, **base)
    out.update(bien=base["ty_le_no_toi_uu"] == _q(LEVELS[-1], "0.01"), giai_thich_bien=_edge_note(base, out["moc_kd"]))
    for shift in PRICE_SHIFTS:
        c = base if shift == 0 else _curve(cap=cap * (1 + shift), **args)
        out["do_nhay"].append({"gia": _q(shift, "0.01"), "ty_le_no_hien_tai": c["ty_le_no_hien_tai"], "ty_le_no_toi_uu": c["ty_le_no_toi_uu"],
                               "wacc_toi_thieu": c["wacc_toi_thieu"], "nhanh": c["nhanh"]})
    return out
