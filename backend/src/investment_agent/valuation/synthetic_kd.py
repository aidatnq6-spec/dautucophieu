"""Kd tổng hợp (CGBA buổi 6 phần 2, owner 19/12/2026): the cost of debt a lender would ask by the interest coverage rating, as in
Damodaran's model: Kd = Rf + country default spread + the firm's default spread, the firm's spread from EBIT ÷ interest expense over
the last four quarters (EBIT = profit before tax + interest expense) in Damodaran's table for large non-financial firms. The country
spread is Damodaran's rating-based default spread for Vietnam (owner). Shown next to the actual Kd, never replacing it. A missing
input gives a reason instead of a number.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

NOTE = ("Kd tổng hợp = Rf (TPCP 10 năm) + default spread quốc gia (Damodaran, theo hạng Moody's của Việt Nam) + spread doanh nghiệp theo hạng "
        "tổng hợp; hạng tra từ EBIT 4 quý ÷ chi phí lãi vay 4 quý (EBIT = lợi nhuận trước thuế + lãi vay) trong bảng Damodaran cho doanh nghiệp "
        "phi tài chính lớn. Là mức chủ nợ đòi theo khả năng trả lãi, để so với Kd thực tế; không thay Kd trong WACC.")


def _d(v) -> Decimal | None:
    try:
        d = Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return d if d.is_finite() else None


def _q(d: Decimal, places: str = "0.0001") -> str:
    return str(d.quantize(Decimal(places), ROUND_HALF_UP))


def synthetic_kd(quarters: dict | None, *, rf, country_spread, table: dict | None, kd_actual) -> dict:
    out = {"quy": None, "ebit_4_quy": None, "lai_vay_4_quy": None, "he_so": None, "hang": None, "spread_doanh_nghiep": None,
           "spread_quoc_gia": None, "rf": None, "kd": None, "kd_thuc_te": kd_actual, "chenh_lech": None, "ngay_bang": None, "ly_do": None,
           "luu_y": NOTE}
    rows = [(q, _d(v.get("pbt")), _d(v.get("interest"))) for q, v in sorted((quarters or {}).items())]
    rows = [r for r in rows if r[1] is not None and r[2] is not None][-4:]
    if len(rows) < 4:
        out["ly_do"] = "Chưa đủ 4 quý có lợi nhuận trước thuế và chi phí lãi vay"
        return out
    interest = sum(abs(r[2]) for r in rows)
    ebit = sum(r[1] for r in rows) + interest
    out.update(quy=rows[-1][0], ebit_4_quy=format(ebit.normalize(), "f"), lai_vay_4_quy=format(interest.normalize(), "f"))
    if interest == 0:
        out["ly_do"] = "Không có chi phí lãi vay 4 quý gần nhất: không xếp hạng theo khả năng trả lãi"
        return out
    for value, reason in ((table, "Chưa tải được bảng xếp hạng tổng hợp của Damodaran"), (_d(rf), "Chưa có lợi suất trái phiếu 10 năm"),
                          (_d(country_spread), "Chưa có default spread quốc gia của Damodaran")):
        if value is None or (isinstance(value, dict) and not value.get("bang")):
            out["ly_do"] = reason
            return out
    from investment_agent.market.synthetic_rating import lookup
    coverage = ebit / interest
    row = lookup(table["bang"], coverage)
    kd = _d(rf) / 100 + _d(country_spread) + Decimal(row["spread"])
    actual = _d(kd_actual)
    out.update(he_so=_q(coverage, "0.01"), hang=row["hang"], spread_doanh_nghiep=row["spread"], spread_quoc_gia=format(_d(country_spread).normalize(), "f"),
               rf=_q(_d(rf) / 100), kd=_q(kd), chenh_lech=_q(actual - kd) if actual is not None else None, ngay_bang=table.get("ngay_so_lieu"))
    return out
