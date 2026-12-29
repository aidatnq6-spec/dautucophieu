"""Sổ phải thu bên liên quan: what the owner copies from a company's notes each year (who owes it, how much, related or not,
secured, interest-bearing, the term promised for collection), set side by side so that what a later year stops naming shows.

Findings, year against the year entered before it: a related party named one year and no longer named the next ("vanished", with the
largest related group line at least half its size, where it may now sit); a balance promised within a term and at least half of it
still owed a year on ("not_collected"); and, in the latest year, related balances neither secured nor bearing interest
("unsecured_free"). Giá giao dịch: a related loan whose rate, as read from the text typed, is 1 point or more below what the company itself
pays to borrow that year ("cheap_to_related"), and long-term related loans charged less than the short-term ones of the same year
("long_below_short"). Tỷ trọng: each related part (kind and term) against its line on VNDirect's balance sheet of the year, a part
larger than its line called a typing or period mismatch ("over_line"), and related loans from 30% of equity ("related_lending_high"). Giao dịch trong năm: what the notes say was sold to, bought from, lent
to and collected from related parties, set against net revenue, cost of goods sold and the cash lent and collected, with the interest on
related loans the owner entered in Doanh thu tài chính theo loại against financial income; selling or buying from 10% is found
("related_trade_high"). Amounts in tỷ đồng as typed from the notes; nothing is filled in. Public company figures the owner entered."""

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .balance_watch import LOAN_COST_FLOOR

MAX_ROWS, NAME_MAX, TERM_MAX, SOURCE_MAX = 40, 120, 60, 300
# which receivable a row is: phải thu khách hàng, trả trước cho người bán, phải thu khác, cho vay; None for rows saved before kinds
KINDS = ("customer", "prepay", "other", "loan")
TERMS = ("short", "long")  # ngắn hạn, dài hạn; None when not said, and for rows saved before terms (29/11/2026)
CHEAP_GAP = Decimal("0.01")  # a related loan 1 point or more below the company's own cost of borrowing (owner, 29/11/2026)
BILLION = Decimal(10) ** 9
RELATED_LENDING_HIGH = Decimal("0.30")  # related loans against equity, as Cho vay lớn so với vốn chủ (owner, 29/11/2026)
RELATED_TRADE_HIGH = Decimal("0.10")  # sold to or bought from related parties against revenue or cost of sales (owner, 29/11/2026)
# what a dealing with a related party in the year is: sold, bought, lent (cho vay, cho mượn), collected, assets bought or sold, other; and
# what the company owes them at the year end
DEAL_TYPES = ("sale", "purchase", "lend", "collect", "buy_asset", "sell_asset", "other", "payable")
# the VNDirect line each kind is set against (cash flows as a positive amount)
DEAL_BASES = {"sale": "revenue", "purchase": "cogs", "lend": "lend_out", "collect": "lend_back"}
ROUNDING_PER_ROW = Decimal("0.5")  # figures typed in whole tỷ from the notes: each row may be off by half a tỷ
# the balance-sheet line each related part sits in (VNDirect keys of data/statements); a long-term prepayment has none
LINES = {("loan", "short"): "st_loans_receivable", ("loan", "long"): "lt_loans_receivable", ("other", "short"): "other_receivables",
         ("other", "long"): "other_receivables_lt", ("customer", "short"): "ar_customers", ("customer", "long"): "ar_customers_lt",
         ("prepay", "short"): "prepay_suppliers", ("prepay", "long"): None}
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


def _dealings(raw: list[dict]) -> list[dict]:
    out = []
    for i, d in enumerate(raw, start=1):
        name, amount, kind = " ".join(str(d.get("name") or "").split()), _amount(d.get("amount")), d.get("type")
        if not name or len(name) > NAME_MAX or amount is None or kind not in DEAL_TYPES:
            raise RelatedError("invalid_dealing", f"Giao dịch {i}: cần tên bên liên quan, loại giao dịch và số tiền (tỷ đồng, không âm).")
        out.append({"name": name, "type": kind, "amount": amount})
    return out


def validate_year(source: str, rows: list[dict], dealings: list[dict] | None = None) -> dict:
    source = (source or "").strip()
    if len(source) < 3 or len(source) > SOURCE_MAX:
        raise RelatedError("invalid_source", "Ghi nguồn của năm này (ví dụ: BCTC hợp nhất 2020, thuyết minh 38, kèm link nếu có).")
    if not rows and not dealings:
        raise RelatedError("no_rows", "Nhập ít nhất một khoản phải thu hoặc một giao dịch.")
    if len(dealings or []) > MAX_ROWS:
        raise RelatedError("too_many_rows", f"Tối đa {MAX_ROWS} giao dịch mỗi năm.")
    kept_dealings = _dealings(dealings or [])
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
    return {"source": source, "rows": out, **({"dealings": kept_dealings} if kept_dealings else {})}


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


def _ty(v: Decimal | None) -> Decimal | None:
    return None if v is None else v / BILLION


def _share(part: Decimal, whole: Decimal | None) -> str | None:
    return _s((part / whole).quantize(Decimal("0.0001"), ROUND_HALF_UP)) if whole is not None and whole > 0 else None


def _line_shares(y: str, rows: list[dict], sheet: dict | None) -> tuple[list[dict], list[str], dict | None, list[dict]]:
    """The related parts of one year by kind and term against their balance-sheet lines, the related rows that cannot be placed,
    related loans against equity, and what is found. From 2026 (Thông tư 99) the source does not split the loans line out (it sits in the
    investments held to maturity): not_split, with no line to set the related loans against."""
    related = [r for r in rows if r["related"]]
    unsplit = {t for t in ("short", "long") if sheet is not None and int(y) >= 2026 and _line(sheet, LINES[("loan", t)]) is None}
    groups: dict[tuple[str, str], list[dict]] = {}
    unplaced = []
    for r in related:
        kind, term = r.get("kind"), r.get("term")
        if not kind or not term:
            unplaced.append(r["name"].strip())
            continue
        groups.setdefault((kind, term), []).append(r)
    lines, found = [], []
    for key in (k for k in LINES if k in groups):
        part = sum((Decimal(r["amount"]) for r in groups[key]), Decimal(0))
        line = _ty(_line(sheet, LINES[key])) if sheet is not None and LINES[key] else None
        over = line is not None and part - line > ROUNDING_PER_ROW * len(groups[key])
        lines.append({"row_kind": key[0], "term": key[1], "related": _s(part), "line": _s(line.quantize(Decimal(1), ROUND_HALF_UP)) if line is not None else None,
                      "share": _share(part, line), "not_split": key[0] == "loan" and key[1] in unsplit, "over": over})
        if over:
            found.append({"kind": "over_line", "year": y, "row_kind": key[0], "term": key[1], "related": _s(part), "line": lines[-1]["line"]})
    loans = [Decimal(r["amount"]) for r in related if r.get("kind") == "loan"]
    lending = None
    if loans:
        amount, equity = sum(loans, Decimal(0)), _ty(_line(sheet or {}, "equity"))
        lending = {"amount": _s(amount), "equity": _s(equity.quantize(Decimal(1), ROUND_HALF_UP)) if equity is not None else None, "share": _share(amount, equity)}
        if lending["share"] is not None and Decimal(lending["share"]) >= RELATED_LENDING_HIGH:
            found.append({"kind": "related_lending_high", "year": y, **lending})
    return lines, unplaced, lending, found


def _dealings_view(y: str, year: dict, sheet: dict | None, related_interest: str | None) -> tuple[dict | None, list[dict]]:
    """The year's dealings by kind against their VNDirect lines, the interest on related loans against financial income, and what the
    company owes related parties set off against what they owe it."""
    dealings = year.get("dealings") or []
    if not dealings:
        return None, []
    total = {k: sum((Decimal(d["amount"]) for d in dealings if d["type"] == k), Decimal(0)) for k in DEAL_TYPES}
    present = {d["type"] for d in dealings}

    def against(amount: Decimal, key: str) -> dict:
        base = _ty(_line(sheet or {}, key))
        base = abs(base) if base is not None else None
        return {"amount": _s(amount), "base": _s(base.quantize(Decimal(1), ROUND_HALF_UP)) if base is not None else None, "share": _share(amount, base)}

    view = {k: against(total[k], key) if k in present else None for k, key in DEAL_BASES.items()}
    view["interest"] = against(Decimal(related_interest), "fin_income") if related_interest else None
    view.update({k: _s(total[k]) if k in present else None for k in ("buy_asset", "sell_asset", "other", "payable")})
    receivable = sum((Decimal(r["amount"]) for r in year["rows"] if r["related"]), Decimal(0))
    view["net_receivable"] = _s(receivable - total["payable"]) if "payable" in present else None
    found = [{"kind": "related_trade_high", "year": y, "type": k, **view[k]} for k in ("sale", "purchase")
             if view[k] and view[k]["share"] is not None and Decimal(view[k]["share"]) >= RELATED_TRADE_HIGH]
    return view, found


def review(years: dict[str, dict], costs: dict[str, dict] | None = None, annual: dict[str, dict] | None = None,
           related_interest: dict[str, str] | None = None) -> dict:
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
    shares = {}
    for y in order:
        findings += _rate_findings(y, years[y]["rows"], (costs or {}).get(y))
        shares[y] = _line_shares(y, years[y]["rows"], (annual or {}).get(y))
        findings += shares[y][3]
        dealt = _dealings_view(y, years[y], (annual or {}).get(y), (related_interest or {}).get(y))
        shares[y] = (*shares[y], dealt[0])
        findings += dealt[1]
    view = []
    for y in reversed(order):
        rows = years[y]["rows"]
        related = [Decimal(r["amount"]) for r in rows if r["related"]]
        named = [Decimal(r["amount"]) for r in rows if r["related"] and not r["grouped"]]
        accrued = [Decimal(r["accrued_interest"]) for r in rows if r.get("accrued_interest")]
        view.append({"year": y, "source": years[y]["source"], "rows": rows, "related_total": _s(sum(related, Decimal(0))),
                     "named_related": _s(sum(named, Decimal(0))), "accrued_interest": _s(sum(accrued, Decimal(0))) if accrued else None,
                     "borrowing_cost": (costs or {}).get(y),
                     "unread_rates": [r["name"].strip() for r in rows if r.get("rate") and parse_rate(r["rate"]) is None],
                     "lines": shares[y][0], "unplaced": shares[y][1], "related_lending": shares[y][2],
                     "dealings": years[y].get("dealings") or [], "dealings_view": shares[y][4]})
    return {"years": view, "findings": findings}
