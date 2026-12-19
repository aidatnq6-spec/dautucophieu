"""DCF ngược theo FCFE (CGBA buổi 6 phần 2, owner 19/12/2026), beside DCF ngược theo FCFF/WACC:

    FCFE = lưu chuyển tiền HĐKD − capex + (tiền vay nhận được − tiền trả nợ gốc vay)

the lesson's formula (CFO under Vietnamese standards already has the interest paid taken out). The three-year average, discounted at Ke:
vốn chủ hợp nhất (VNDirect's market cap + non-controlling interests, since the flows are consolidated) = FCFE × (1 + g) ÷ (Ke − g), so
g = (E × Ke − FCFE) ÷ (E + FCFE). A year VNDirect left without its annual lines takes the sum of its four quarters, as DCF ngược theo FCFF
does. The grid gives the equity value over today's market cap at Ke ± 1 point and growth ± 1 point. Reference only.
"""

from decimal import ROUND_HALF_UP, Decimal

from investment_agent.valuation.wacc import DCF_YEARS, STEP, _d, _plain

FCFE_LINES = (("cfo", "lưu chuyển tiền HĐKD"), ("capex", "tiền chi mua sắm TSCĐ"), ("borrow_in", "tiền vay nhận được"),
              ("borrow_out", "tiền trả nợ gốc vay"))
NOTE = ("DCF ngược theo FCFE (CGBA buổi 6 phần 2): FCFE = lưu chuyển tiền HĐKD − capex + vay ròng (tiền vay nhận được − tiền trả nợ gốc), "
        "bình quân 3 năm, chiết khấu bằng Ke. Vốn chủ thị trường = vốn hóa VNDirect + cổ đông không kiểm soát quý mới nhất (dòng tiền hợp nhất). "
        "Tăng trưởng ngầm định là mức FCFE phải tăng đều mãi mãi để giá hôm nay đúng bằng giá trị DCF. Vay ròng một năm có thể rất lớn hoặc âm "
        "(trả nợ), nên FCFE dao động mạnh hơn FCFF. Năm thiếu dòng trong báo cáo năm mà đủ 4 quý (nam_cong_quy) lấy tổng 4 quý (chưa kiểm toán). "
        "Chỉ để tham khảo.")


def _gap(year: dict) -> bool:
    return any(_d(year.get(key)) is None for key, _ in FCFE_LINES)


def _quarter_sum(quarters: dict, year: str) -> dict | None:
    rows = [quarters.get(f"{year}-Q{i}") or {} for i in (1, 2, 3, 4)]
    values = {key: [_d(r.get(key)) for r in rows] for key, _ in FCFE_LINES}
    if any(None in v for v in values.values()):
        return None
    return {key: str(sum(v)) for key, v in values.items()}


def _whole(d: Decimal) -> str:
    return format(d.quantize(Decimal(1), ROUND_HALF_UP), "f")


def reverse_dcf_fcfe(*, years: dict, quarters: dict, ke, market_cap, growth) -> dict:
    out = {"nam": [], "nam_cong_quy": [], "theo_nam": [], "fcfe_binh_quan": None, "ke": _plain(_d(ke)) if _d(ke) is not None else None,
           "von_chu_thi_truong": None, "tang_truong_ngam_dinh": None, "do_nhay": [],
           "tang_truong_goc": _plain(_d(growth)) if _d(growth) is not None else None, "reason": None, "luu_y": NOTE}
    keys = sorted(k for k in (years or {}) if k.isdigit())[-DCF_YEARS:]
    if len(keys) < DCF_YEARS:
        return {**out, "reason": f"Cần FCFE của {DCF_YEARS} năm gần nhất: mới có báo cáo của {len(keys)} năm"}
    summed = {k: _quarter_sum(quarters or {}, k) for k in keys if _gap(years[k])}
    summed = {k: v for k, v in summed.items() if v is not None}
    rows = {k: summed.get(k) or years[k] for k in keys}
    gaps = [k for k in keys if _gap(rows[k])]
    if gaps:
        text = "; ".join(f"năm {k} báo cáo năm thiếu " + ", ".join(label for key, label in FCFE_LINES if _d(years[k].get(key)) is None)
                         for k in gaps)
        return {**out, "nam": keys, "reason": f"Cần FCFE của {DCF_YEARS} năm gần nhất: {text}"}
    flows = []
    for k in keys:
        cfo, capex, b_in, b_out = (_d(rows[k][key]) for key, _ in FCFE_LINES)
        fcfe = cfo + capex + b_in + b_out  # capex and repayments are stored negative
        flows.append(fcfe)
        out["theo_nam"].append({"nam": k, "cfo": _whole(cfo), "capex": _whole(capex), "vay_rong": _whole(b_in + b_out), "fcfe": _whole(fcfe)})
    fcfe = sum(flows) / DCF_YEARS
    out.update(nam=keys, nam_cong_quy=sorted(summed), fcfe_binh_quan=_whole(fcfe))
    if fcfe <= 0:
        return {**out, "reason": "FCFE bình quân 3 năm không dương: DCF theo FCFE không áp dụng"}
    k_e, cap, g0 = _d(ke), _d(market_cap), _d(growth)
    if k_e is None:
        return {**out, "reason": "Chưa có Ke"}
    if cap is None or cap <= 0:
        return {**out, "reason": "Chưa có vốn hóa VNDirect"}
    latest = (quarters or {}).get(max(quarters)) if quarters else None
    minority = _d((latest or {}).get("minority_equity")) or Decimal(0)
    equity = cap + minority
    out.update(von_chu_thi_truong=format(equity.normalize(), "f"), tang_truong_ngam_dinh=_plain((equity * k_e - fcfe) / (equity + fcfe)))
    if g0 is not None:
        for dk in (-STEP, 0, STEP):
            for dg in (-STEP, 0, STEP):
                rate, g = k_e + dk, g0 + dg
                value = (fcfe * (1 + g) / (rate - g) - minority) / cap if rate > g else None
                out["do_nhay"].append({"ke": _plain(rate), "tang_truong": _plain(g), "lan_von_hoa": _plain(value) if value is not None else None})
    return out
