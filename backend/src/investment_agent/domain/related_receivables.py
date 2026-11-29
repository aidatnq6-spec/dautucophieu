"""Sổ phải thu bên liên quan: what the owner copies from a company's notes each year (who owes it, how much, related or not,
secured, interest-bearing, the term promised for collection), set side by side so that what a later year stops naming shows.

Findings, year against the year entered before it: a related party named one year and no longer named the next ("vanished", with the
largest related group line at least half its size, where it may now sit); a balance promised within a term and at least half of it
still owed a year on ("not_collected"); and, in the latest year, related balances neither secured nor bearing interest
("unsecured_free"). Giá giao dịch: a related loan whose rate, as read from the text typed, is 1 point or more below what the company itself
pays to borrow that year ("cheap_to_related"), and long-term related loans charged less than the short-term ones of the same year
("long_below_short"). Amounts in tỷ đồng as typed from the notes; nothing is filled in. Public company figures the owner entered."""

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .balance_watch import LOAN_COST_FLOOR

MAX_ROWS, NAME_MAX, TERM_MAX, SOURCE_MAX = 40, 120, 60, 300
# which receivable a row is: phải thu khách hàng, trả trước cho người bán, phải thu khác, cho vay; None for rows saved before kinds
KINDS = ("customer", "prepay", "other", "loan")
TERMS = ("short", "long")  # ngắn hạn, dài hạn; None when not said, and for rows saved before terms (29/11/2026)
CHEAP_GAP = Decimal("0.01")  # a related loan 1 point or more below the company's own cost of borrowing (owner, 29/11/2026)
BILLION = Decimal(10) ** 9
_NUM = r"(\d{1,2}(?:[.,]\d{1,3})?)\s*%?"
_RATE = re.compile(rf"{_NUM}\s*(?:[-–—]\s*{_NUM})?")
_PER_YEAR = re.compile(r"\s*(?:/\s*|một\s+|mỗi\s+)?năm\s*$", re.IGNORECASE)


def parse_rate(text: str | None) -> tuple[Decimal, Decimal] | None:
    """A rate as written in the notes, read only when it is one percentage or a range of two ("4,8%/năm", "8%–8,6%/năm"), as fractions
    (low, high); anything else (a benchmark plus a margin, "theo hợp đồng") is not read."""
    if not text or "%" not in text:
        return None
    m = _RATE.fullmatch(_PER_YEAR.sub("", text.strip()).strip())
    if not m:
        return None
    low = Decimal(m.group(1).replace(",", ".")) / 100
    high = Decimal(m.group(2).replace(",", ".")) / 100 if m.group(2) else low
    return (low, high) if low <= high else None


def _line(year: dict, key: str) -> Decimal | None:
    try:
        return Decimal(str(year[key])) if year.get(key) not in (None, "") else None
    except InvalidOperation:
        return None


def borrowing_costs(annual: dict[str, dict]) -> dict[str, dict]:
    """What the company paid to borrow each year: the year's interest expense over the average borrowing (short plus long term) of the
    year end before and its own, from VNDirect's yearly statements (đồng). Not given without the prior year, from a missing figure or
    without borrowing; below 2% a year it is shown and not compared ("below_floor"): the interest may be capitalised into projects."""
    out = {}
    for y, now in annual.items():
        before = annual.get(str(int(y) - 1))
        empty = {"cost": None, "interest": None, "avg_debt": None}
        if before is None:
            out[y] = {**empty, "reason": "no_prior_year"}
            continue
        interest, *debts = (_line(now, "interest"), _line(now, "st_debt"), _line(now, "lt_debt"), _line(before, "st_debt"), _line(before, "lt_debt"))
        if interest is None or None in debts:
            out[y] = {**empty, "reason": "missing"}
            continue
        avg = sum(debts, Decimal(0)) / 2
        if avg <= 0:
            out[y] = {**empty, "reason": "no_debt"}
            continue
        cost = (interest / avg).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        out[y] = {"cost": _s(cost), "interest": _s((interest / BILLION).quantize(Decimal(1), ROUND_HALF_UP)),
                  "avg_debt": _s((avg / BILLION).quantize(Decimal(1), ROUND_HALF_UP)), "reason": "below_floor" if interest / avg < LOAN_COST_FLOOR else None}
    return out


class RelatedError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _key(name: str) -> str:
    return " ".join(name.split()).casefold()


def _amount(raw) -> str | None:
    text = str(raw or "").strip().replace(" ", "").replace(".", "").replace(",", ".")
    try:
        d = Decimal(text)
    except InvalidOperation:
        return None
    return format(d.normalize(), "f") if d.is_finite() and d >= 0 else None


def validate_year(source: str, rows: list[dict]) -> dict:
    source = (source or "").strip()
    if len(source) < 3 or len(source) > SOURCE_MAX:
        raise RelatedError("invalid_source", "Ghi nguồn của năm này (ví dụ: BCTC hợp nhất 2020, thuyết minh 38, kèm link nếu có).")
    if not rows:
        raise RelatedError("no_rows", "Nhập ít nhất một khoản phải thu.")
    if len(rows) > MAX_ROWS:
        raise RelatedError("too_many_rows", f"Tối đa {MAX_ROWS} dòng mỗi năm.")
    out, seen = [], set()
    for i, r in enumerate(rows, start=1):
        name, amount = " ".join(str(r.get("name") or "").split()), _amount(r.get("amount"))
        term = " ".join(str(r.get("collect_within") or "").split()) or None
        flags = [r.get(k) for k in ("secured", "interest")]
        kind, term = r.get("kind") or None, r.get("term") or None
        rate = " ".join(str(r.get("rate") or "").split()) or None
        accrued_raw = str(r.get("accrued_interest") or "").strip()
        accrued = _amount(accrued_raw) if accrued_raw else None
        if not name or len(name) > NAME_MAX or amount is None or (term and len(term) > TERM_MAX) or kind not in (None, *KINDS) or term not in (None, *TERMS) \
                or (rate and len(rate) > TERM_MAX) or (accrued_raw and accrued is None) \
                or not isinstance(r.get("grouped"), bool) or not isinstance(r.get("related"), bool) or any(f not in (True, False, None) for f in flags):
            raise RelatedError("invalid_row", f"Dòng {i}: cần tên đối tượng và số dư (tỷ đồng, không âm).")
        if _key(name) in seen:
            raise RelatedError("duplicate_name", f"Dòng {i}: {name} đã có trong năm này.")
        seen.add(_key(name))
        out.append({"name": name, "amount": amount, "grouped": r["grouped"], "related": r["related"], "secured": flags[0], "interest": flags[1],
                    "collect_within": term, "kind": kind, "rate": rate, "accrued_interest": accrued, "term": term})
    return {"source": source, "rows": out}


def _s(d: Decimal) -> str:
    return format(d.normalize(), "f") if d != 0 else "0"


def _rate_findings(y: str, rows: list[dict], cost: dict | None) -> list[dict]:
    """Giá giao dịch of one year: related loans 1 point or more below the company's cost of borrowing, and long-term related loans charged
    less than every short-term one."""
    found, read = [], [(r, parse_rate(r.get("rate"))) for r in rows if r["related"]]
    read = [(r, rate) for r, rate in read if rate is not None]
    usable = cost and cost["cost"] is not None and cost["reason"] is None
    if usable:
        found += [{"kind": "cheap_to_related", "year": y, "name": r["name"].strip(), "amount": r["amount"], "rate": r["rate"], "cost": cost["cost"]}
                  for r, (_, high) in read if Decimal(cost["cost"]) - high >= CHEAP_GAP]
    longs, shorts = [(r, v) for r, v in read if r.get("term") == "long"], [(r, v) for r, v in read if r.get("term") == "short"]
    if longs and shorts and max(v[1] for _, v in longs) < min(v[0] for _, v in shorts):
        found.append({"kind": "long_below_short", "year": y, "long": [{"name": r["name"].strip(), "rate": r["rate"]} for r, _ in longs],
                      "short": [{"name": r["name"].strip(), "rate": r["rate"]} for r, _ in shorts]})
    return found


def review(years: dict[str, dict], costs: dict[str, dict] | None = None) -> dict:
    order = sorted(years)
    findings = []
    for before_y, y in zip(order, order[1:]):
        before, now = years[before_y]["rows"], years[y]["rows"]
        named_now = {_key(r["name"]): r for r in now}
        groups = sorted((r for r in now if r["grouped"]), key=lambda r: -Decimal(r["amount"]))
        for r in before:
            amount, key, kind = Decimal(r["amount"]), _key(r["name"]), r.get("kind")
            # a related party, or a supplier named in the notes because it holds 10% or more of the prepayments
            if (r["related"] or kind == "prepay") and not r["grouped"] and amount > 0 and key not in named_now:
                fits = [g for g in groups if (r["related"] and g["related"]) or (kind and g.get("kind") == kind)]
                group = next((g for g in fits if Decimal(g["amount"]) * 2 >= amount), None)
                findings.append({"kind": "vanished", "year": y, "from_year": before_y, "name": r["name"].strip(), "amount": r["amount"],
                                 "row_kind": kind, "group": {"name": group["name"], "amount": group["amount"]} if group else None})
            # Lãi treo: interest accrued on a loan and not paid, grown by half or more in a year (profit booked, no cash)
            was, now_acc = r.get("accrued_interest"), (named_now.get(key) or {}).get("accrued_interest")
            if was and now_acc and Decimal(was) > 0 and Decimal(now_acc) * 2 >= Decimal(was) * 3:
                findings.append({"kind": "interest_piling", "year": y, "name": r["name"].strip(), "before": was, "now": now_acc,
                                 "rate": named_now[key].get("rate") or r.get("rate")})
            if r["collect_within"] and key in named_now and amount > 0 and Decimal(named_now[key]["amount"]) * 2 >= amount:
                findings.append({"kind": "not_collected", "year": y, "name": r["name"].strip(), "before": r["amount"], "now": named_now[key]["amount"],
                                 "promised": r["collect_within"]})
    if order:
        latest = order[-1]
        findings += [{"kind": "unsecured_free", "year": latest, "name": r["name"].strip(), "amount": r["amount"]}
                     for r in years[latest]["rows"] if r["related"] and r["secured"] is False and r["interest"] is False]
    for y in order:
        findings += _rate_findings(y, years[y]["rows"], (costs or {}).get(y))
    view = []
    for y in reversed(order):
        rows = years[y]["rows"]
        related = [Decimal(r["amount"]) for r in rows if r["related"]]
        named = [Decimal(r["amount"]) for r in rows if r["related"] and not r["grouped"]]
        accrued = [Decimal(r["accrued_interest"]) for r in rows if r.get("accrued_interest")]
        view.append({"year": y, "source": years[y]["source"], "rows": rows, "related_total": _s(sum(related, Decimal(0))),
                     "named_related": _s(sum(named, Decimal(0))), "accrued_interest": _s(sum(accrued, Decimal(0))) if accrued else None,
                     "borrowing_cost": (costs or {}).get(y),
                     "unread_rates": [r["name"].strip() for r in rows if r.get("rate") and parse_rate(r["rate"]) is None]})
    return {"years": view, "findings": findings}
