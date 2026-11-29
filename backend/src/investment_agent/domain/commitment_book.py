"""Sổ cam kết và nợ tiềm tàng (owner, 29/11/2026; docs/superpowers/specs/2026-11-29-so-cam-ket-design.md): what the owner copies from a
company's indirect notes each year (capital commitments, minimum lease payments to make and to receive by term, contingent liabilities,
sales to and purchases from related parties), and what follows from those figures alone: each lease schedule's total, receipts less
payments by term, the change in capital commitments, related sales over the year's net revenue. Amounts in tỷ đồng as typed; nothing
is filled in. Public company figures the owner entered, kept in the owner's store."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

TERMS = ("lt1", "1to5", "gt5")
SCHEDULES = {"lease_pay": "Tiền thuê phải trả", "lease_recv": "Tiền thuê sẽ thu"}
FIELDS = ("capital", "capital_prior", *(f"{s}_{t}" for s in SCHEDULES for t in (*TERMS, "total")), "related_sales", "related_purchases")
MAX_CONTINGENT, TEXT_MAX, SOURCE_MAX = 10, 300, 400
_Q4 = Decimal("0.0001")


class CommitmentError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _amount(raw) -> Decimal | None:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    try:
        d = Decimal(str(raw).strip().replace(",", "."))
    except InvalidOperation:
        raise CommitmentError("invalid_amount", f"Số không đọc được: {raw}. Nhập tỷ đồng, dùng dấu phẩy hoặc chấm cho phần lẻ.") from None
    if not d.is_finite() or d < 0:
        raise CommitmentError("invalid_amount", f"Số không đọc được: {raw}. Nhập tỷ đồng, không âm.")
    return d


def _s(d: Decimal) -> str:
    return format(d.normalize(), "f") if d != d.to_integral_value() else str(int(d))


def _ty(d: Decimal) -> str:
    whole = d.quantize(Decimal(1), ROUND_HALF_UP)
    return f"{int(whole):,}".replace(",", ".")


def validate_year(source: str, fields: dict, contingent: list[dict]) -> dict:
    source = " ".join((source or "").split())
    if not source or len(source) > SOURCE_MAX:
        raise CommitmentError("invalid_source", "Ghi nguồn của năm này (ví dụ: BCTC hợp nhất 2021, thuyết minh 39).")
    unknown = set(fields) - set(FIELDS)
    if unknown:
        raise CommitmentError("invalid_field", f"Ô không có trong sổ: {', '.join(sorted(unknown))}.")
    values = {k: v for k in FIELDS if (v := _amount(fields.get(k))) is not None}
    if len(contingent) > MAX_CONTINGENT:
        raise CommitmentError("too_many_contingent", f"Tối đa {MAX_CONTINGENT} dòng nợ tiềm tàng mỗi năm.")
    rows = []
    for i, c in enumerate(contingent, 1):
        text = " ".join(str(c.get("text") or "").split())
        if not text or len(text) > TEXT_MAX:
            raise CommitmentError("invalid_contingent", f"Dòng nợ tiềm tàng {i}: cần mô tả (tối đa {TEXT_MAX} ký tự).")
        amount = _amount(c.get("amount"))
        rows.append({"text": text, "amount": None if amount is None else _s(amount)})
    if not values and not rows:
        raise CommitmentError("nothing_entered", "Nhập ít nhất một số hoặc một dòng nợ tiềm tàng.")
    for s, name in SCHEDULES.items():
        parts = [values.get(f"{s}_{t}") for t in TERMS]
        total = values.get(f"{s}_total")
        if total is not None and None not in parts:
            added = sum(parts, Decimal(0))
            if abs(added - total) > max(Decimal(1), total * Decimal("0.005")):
                raise CommitmentError("lease_not_total", f"{name}: dưới 1 năm + 1–5 năm + trên 5 năm = {_ty(added)} tỷ, khác tổng {_ty(total)} tỷ đã nhập.")
    return {"source": source, **{k: _s(v) for k, v in values.items()}, "contingent": rows}


def _d(entry: dict, key: str) -> Decimal | None:
    return Decimal(entry[key]) if entry.get(key) is not None else None


def _schedule(entry: dict, s: str) -> dict:
    parts = {t: _d(entry, f"{s}_{t}") for t in TERMS}
    total = _d(entry, f"{s}_total")
    if total is None and None not in parts.values():
        total = sum(parts.values(), Decimal(0))
    return {**parts, "total": total}


def review(years: dict[str, dict], *, revenue: dict[str, str]) -> dict:
    """revenue: the year's net revenue in tỷ đồng from the stored VNDirect statements, where there is one."""
    out = []
    keys = sorted(years)
    for i, year in enumerate(keys):
        e = years[year]
        pay, recv = _schedule(e, "lease_pay"), _schedule(e, "lease_recv")
        gap = {k: _s(recv[k] - pay[k]) if recv[k] is not None and pay[k] is not None else None for k in (*TERMS, "total")}
        capital, change = _d(e, "capital"), None
        if capital is not None:
            prior, against = _d(e, "capital_prior"), "đầu năm (cùng thuyết minh)"
            if prior is None and i > 0 and _d(years[keys[i - 1]], "capital") is not None:
                prior, against = _d(years[keys[i - 1]], "capital"), f"năm {keys[i - 1]} đã nhập"
            if prior is not None and prior > 0:
                change = {"pct": str((capital / prior - 1).quantize(_Q4, ROUND_HALF_UP)), "against": against, "before": _s(prior)}
        sales, share = _d(e, "related_sales"), None
        if sales is not None:
            rev = Decimal(revenue[year]) if revenue.get(year) else None
            share = {"pct": str((sales / rev).quantize(_Q4, ROUND_HALF_UP)), "revenue": _s(rev)} if rev and rev > 0 else \
                {"pct": None, "revenue": None, "reason": f"Chưa có doanh thu thuần năm {year} trong báo cáo VNDirect đã lưu"}
        out.append({"year": year, "source": e["source"], "capital": e.get("capital"), "capital_prior": e.get("capital_prior"),
                    "capital_change": change,
                    "lease_pay": {k: None if v is None else _s(v) for k, v in pay.items()},
                    "lease_recv": {k: None if v is None else _s(v) for k, v in recv.items()}, "lease_gap": gap,
                    "related_sales": e.get("related_sales"), "related_purchases": e.get("related_purchases"), "related_sales_share": share,
                    "contingent": e.get("contingent", [])})
    return {"years": sorted(out, key=lambda y: y["year"], reverse=True)}
