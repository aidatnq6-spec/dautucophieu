"""Chi phí vốn bình quân (WACC), CGBA Module 3 bài 3.2 (owner, 16/12/2026):

    WACC = D/(D+E) × Kd × (1 − T) + E/(D+E) × Ke,   β không đòn bẩy = β ÷ (1 + (1 − T) × D/E)

D is the interest-bearing debt at book value in the latest quarter of the statements; E is the market value of equity (VNDirect's market
cap), as CGBA buổi 5 mục 4.2 requires (owner, 18/12/2026): book weights, which bài 3.2 used (HPG Q2/2020, 22.014 + 20.652 against
52.581 tỷ), are kept beside it as wacc_so_sach. Kd is four quarters of interest over the average borrowing of the latest quarter and
the one a year before, floored at Rf (the 10-year bond yield, the lesson's floor for a cost of debt): an actual cost below Rf mostly
means capitalised interest or very little debt. T is the 20% corporate tax of the lesson's examples. Ke is the CAPM hint. A missing
input gives a reason instead of a number; a hint shown next to the owner's required return, never applied to it.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

TAX = Decimal("0.2")
NOTE = ("WACC = D/(D+E) × Kd × (1 − T) + E/(D+E) × Ke (CGBA bài 3.2). D là nợ chịu lãi: vay ngắn và dài hạn, trái phiếu chuyển đổi, cổ phiếu ưu đãi phải mua lại (CGBA buổi 5); E là vốn chủ, theo sổ sách quý mới nhất; "
        "E theo giá thị trường (vốn hóa VNDirect, CGBA buổi 5), D theo sổ sách vì nợ chưa có giá giao dịch; WACC theo vốn chủ sổ sách ghi bên cạnh để so. "
        "Kd là lãi vay 4 quý (lớn hơn giữa chi phí lãi vay và tiền lãi đã trả) ÷ nợ vay bình quân (quý mới nhất và cùng kỳ năm trước), không thấp hơn Rf; T = 20% như ví dụ của bài. "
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


# Nợ chịu lãi (CGBA buổi 5, owner 18/12/2026): beside borrowing, convertible bonds and preferred shares the company must buy back, which
# VNDirect keeps outside long-term borrowing; a line a record does not carry yet counts as none.
DEBT_LINES = ("st_debt", "lt_debt", "convertible_bonds", "redeemable_preferred")


def _debt(row: dict) -> Decimal:
    return sum((_d(row.get(k)) or Decimal(0) for k in DEBT_LINES), Decimal(0))


def wacc(*, quarters: dict | None, rf, beta, ke, market_cap=None, base_rate=None, base_date=None) -> dict:
    """WACC with each of its parts; ratios as decimal strings (0.0861 for 8,61%), money in đồng."""
    out = {"quy": None, "no_vay": None, "von_chu": None, "lai_vay_4_quy": None, "kd_thuc_te": None, "kd": None, "kd_la_rf": False, "vay_moi": False,
           "thue": _plain(TAX), "ty_le_no": None, "ty_le_von_chu": None, "ke": ke, "beta_khong_no": None, "wacc": None, "reason": None, "luu_y": NOTE,
           "von_hoa": None, "ty_le_no_so_sach": None, "wacc_so_sach": None, "lai_suat_nen": None, "ngay_lai_suat_nen": None, "spread_ngam_dinh": None,
           "lai_vay_da_tra_4_quy": None, "kd_chi_phi": None, "kd_tien_tra": None, "kd_theo_tien_tra": False,
           "ty_le_vay_ngan_han": None}
    # Lãi suất nền (CGBA buổi 5 mục 5.1, owner 18/12/2026): lãi suất vay = tiền gửi bình quân 12 tháng + spread, so the base is the
    # stored 12-month VND deposit rate (percent, with its date); the actual Kd less it is the company's spread, negative when it borrows
    # below the base (HPG's 4% in the lesson). Shown only: the floor of Kd stays Rf.
    rate = _d(base_rate)
    base = rate / 100 if rate is not None else None
    out.update(lai_suat_nen=_plain(base), ngay_lai_suat_nen=base_date if base is not None else None)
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
    book = debt / (debt + equity)
    cap = _d(market_cap)
    weight = debt / (debt + cap) if cap is not None and cap > 0 else None
    out.update(no_vay=format(debt.normalize(), "f"), von_chu=format(equity.normalize(), "f"), ty_le_no_so_sach=_plain(book),
               von_hoa=format(cap.normalize(), "f") if weight is not None else None,
               ty_le_no=_plain(weight) if weight is not None else None, ty_le_von_chu=_plain(1 - weight) if weight is not None else None)
    # Tỷ trọng vay ngắn hạn (owner, 18/12/2026): short-term loans are priced below the 12-month deposit rate more often than not (14 of 41
    # companies borrow below it, their debt a median 98% short-term against 46% for the rest), so the share is shown beside the base rate.
    if debt > 0:
        out["ty_le_vay_ngan_han"] = _plain((_d(row.get("st_debt")) or Decimal(0)) / debt)
    kd = None
    if average > 0:
        interest = Decimal(0)
        for k in (_shift(latest, back) for back in (3, 2, 1, 0)):
            part = _d((quarters.get(k) or {}).get("interest"))
            if part is None:
                return {**out, "reason": f"Thiếu chi phí lãi vay quý {_end(k)}"}
            interest += part
        floor = _d(rf) / 100 if _d(rf) is not None else None
        if interest <= 0 and _debt(before) == 0:  # a first loan within the year: no interest yet, Kd = Rf (owner, 16/12/2026)
            if floor is None:
                return {**out, "reason": "Vay mới trong năm, chưa có lãi vay và chưa có Rf để lấy làm Kd"}
            kd = floor
            out.update(lai_vay_4_quy=format(interest.normalize(), "f"), kd=_plain(kd), kd_la_rf=True, vay_moi=True)
        elif interest <= 0:
            return {**out, "reason": "Chi phí lãi vay 4 quý không dương mà vẫn có vay"}
    if average > 0 and not out["vay_moi"]:
        # Kd thực tế (owner, 18/12/2026): the larger of interest expensed and interest paid in cash over the four quarters. Interest
        # capitalised into construction is paid but not expensed; interest accrued and not yet paid is expensed only. A quarter without
        # the cash line leaves the expense alone.
        paid_parts = [_d((quarters.get(_shift(latest, back)) or {}).get("interest_paid")) for back in (3, 2, 1, 0)]
        paid = sum((abs(p) for p in paid_parts), Decimal(0)) if None not in paid_parts else None
        expensed = interest / average
        by_cash = paid / average if paid is not None else None
        actual = max(expensed, by_cash) if by_cash is not None else expensed
        out.update(lai_vay_da_tra_4_quy=format(paid.normalize(), "f") if paid is not None else None, kd_chi_phi=_plain(expensed),
                   kd_tien_tra=_plain(by_cash), kd_theo_tien_tra=by_cash is not None and by_cash > expensed)
        kd = max(actual, floor) if floor is not None else actual
        out.update(lai_vay_4_quy=format(interest.normalize(), "f"), kd_thuc_te=_plain(actual), kd=_plain(kd),
                   kd_la_rf=floor is not None and floor > actual, spread_ngam_dinh=_plain(actual - base) if base is not None else None)
    b, k_e = _d(beta), _d(ke)
    if b is not None:
        out["beta_khong_no"] = _plain(unlevered_beta(b, debt, equity))
    if k_e is None:
        return {**out, "reason": "Chưa có Ke (thiếu Rf, beta hoặc ERP)"}
    def cost(w: Decimal) -> Decimal:
        return w * (kd or Decimal(0)) * (1 - TAX) + (1 - w) * k_e
    out["wacc_so_sach"] = _plain(cost(book))
    if weight is None:
        return {**out, "reason": "Chưa có vốn hóa VNDirect để tính tỷ trọng theo giá thị trường"}
    return {**out, "wacc": _plain(cost(weight))}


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


# DCF ngược (owner, 16/12/2026; CGBA bài 4.1.2): a DCF of the company's own figures is too sensitive to stand as a fair value (the
# lesson's warning on the discount rate), so the page asks instead what growth today's price implies. FCFF is the average of the last
# three years (Bảng số tài chính: CFO + lãi vay × (1 − thuế/LNTT) + capex); EV the VNDirect market cap plus the latest quarter's net debt
# and non-controlling interests; Gordon: EV = FCFF × (1 + g) ÷ (WACC − g), so g = (EV × WACC − FCFF) ÷ (EV + FCFF). The grid gives the
# DCF equity value over today's market cap at WACC ± 1 point and growth ± 1 point around the long-term growth of Cài đặt.
DCF_YEARS, STEP = 3, Decimal("0.01")
DCF_NOTE = ("DCF ngược (CGBA bài 4.1.2): FCFF bình quân 3 năm, EV = vốn hóa VNDirect + nợ ròng + cổ đông không kiểm soát quý mới nhất; "
            "tăng trưởng ngầm định là mức FCFF phải tăng đều mãi mãi để giá hôm nay đúng bằng giá trị DCF với WACC. Bảng độ nhạy: giá trị "
            "vốn chủ theo DCF chia vốn hóa hiện tại (trên 1 là giá thấp hơn DCF). Năm lỗ trước thuế (nam_lo) tính FCFF với thuế suất 0%. Năm VNDirect thiếu dòng trong báo cáo năm mà đủ 4 quý (nam_cong_quy) lấy tổng 4 quý (chưa kiểm toán). Kết quả rất nhạy với WACC và tăng trưởng; chỉ để tham khảo.")


FCFF_LINES = (("cfo", "lưu chuyển tiền HĐKD"), ("capex", "tiền chi mua sắm TSCĐ"), ("interest", "chi phí lãi vay"),
              ("tax", "thuế TNDN"), ("pbt", "LNTT"))


def _annual_gap(year: dict) -> bool:
    return any(_d(year.get(key)) is None for key, _ in FCFF_LINES)


def _quarter_sum(quarters: dict, year: str) -> dict | None:
    """The FCFF lines of a year added up from its four published quarters, only when every quarter holds every line (owner, 16/12/2026:
    a year VNDirect left without its annual lines); None otherwise. Addition of published figures, nothing estimated."""
    rows = [quarters.get(f"{year}-Q{i}") or {} for i in (1, 2, 3, 4)]
    values = {key: [_d(r.get(key)) for r in rows] for key, _ in FCFF_LINES}
    if any(None in v for v in values.values()):
        return None
    return {key: str(sum(v)) for key, v in values.items()}


def _fcff_gap(year: dict) -> str:
    """Why a year has no FCFF, said as the year's own lines stand; nothing is filled in from the quarters (owner, 16/12/2026)."""
    loss = (_d(year.get("pbt")) or Decimal(1)) <= 0  # a loss year needs no tax line: its rate is 0%
    missing = [label for key, label in FCFF_LINES if _d(year.get(key)) is None and not (loss and key == "tax")]
    if missing:
        return "báo cáo năm thiếu " + ", ".join(missing)
    return "thuế TNDN ÷ LNTT ngoài khoảng 0–100%"


def reverse_dcf(*, years: dict, quarters: dict, wacc, market_cap, growth) -> dict:
    from investment_agent.valuation.statement_table import _derived
    out = {"nam": [], "nam_lo": [], "nam_cong_quy": [], "fcff_binh_quan": None, "ev_thi_truong": None, "no_rong": None, "tang_truong_ngam_dinh": None, "do_nhay": [],
           "tang_truong_goc": _plain(_d(growth)) if _d(growth) is not None else None, "reason": None, "luu_y": DCF_NOTE}
    keys = sorted(k for k in (years or {}) if k.isdigit())[-DCF_YEARS:]
    summed = {k: _quarter_sum(quarters or {}, k) for k in keys if _annual_gap(years[k])}  # owner, 16/12/2026
    summed = {k: v for k, v in summed.items() if v is not None}
    flows = [_derived(summed.get(k) or years[k]).get("fcff") for k in keys]
    if len(keys) < DCF_YEARS:
        return {**out, "reason": f"Cần FCFF của {DCF_YEARS} năm gần nhất: mới có báo cáo của {len(keys)} năm"}
    if None in flows:
        gaps = "; ".join(f"năm {k} {_fcff_gap(years[k])}" for k, f in zip(keys, flows) if f is None)
        return {**out, "nam": keys, "reason": f"Cần FCFF của {DCF_YEARS} năm gần nhất: {gaps}"}
    fcff = sum(flows) / DCF_YEARS
    out.update(nam=keys, nam_cong_quy=sorted(summed),
               nam_lo=[k for k in keys if (_d((summed.get(k) or years[k]).get("pbt")) or Decimal(1)) <= 0], fcff_binh_quan=format(fcff.quantize(Decimal(1), ROUND_HALF_UP), "f"))
    if fcff <= 0:
        return {**out, "reason": "FCFF bình quân 3 năm không dương: DCF không áp dụng"}
    w, cap, g0 = _d(wacc), _d(market_cap), _d(growth)
    if w is None:
        return {**out, "reason": "Chưa có WACC"}
    if cap is None or cap <= 0:
        return {**out, "reason": "Chưa có vốn hóa VNDirect"}
    latest = (quarters or {}).get(max(quarters)) if quarters else None
    parts = [_d((latest or {}).get(k)) for k in ("st_debt", "lt_debt", "cash", "st_investments")]
    if None in parts:
        return {**out, "reason": "Thiếu vay hoặc tiền quý mới nhất để tính nợ ròng"}
    net = _debt(latest) - parts[2] - parts[3]
    minority = _d((latest or {}).get("minority_equity")) or Decimal(0)
    ev = cap + net + minority
    out.update(no_rong=format(net.normalize(), "f"), ev_thi_truong=format(ev.normalize(), "f"),
               tang_truong_ngam_dinh=_plain((ev * w - fcff) / (ev + fcff)))
    if g0 is not None:
        for dw in (-STEP, 0, STEP):
            for dg in (-STEP, 0, STEP):
                rate, g = w + dw, g0 + dg
                value = (fcff * (1 + g) / (rate - g) - net - minority) / cap if rate > g else None
                out["do_nhay"].append({"wacc": _plain(rate), "tang_truong": _plain(g), "lan_von_hoa": _plain(value) if value is not None else None})
    return out
