"""The fundamentals record (market/fundamentals.py) built from VNDirect's public API, after Vnstock 6.0.0 (11/2026) dropped the
free statements it came from. Same shape and signs as before, so the valuation, Chất lượng báo cáo and dividends read it unchanged:

- years: parent profit, basic EPS (VNDirect line 23001) and equity; quarters: parent profit and equity, from the stored VNDirect
  statements (data/statements, or data/statements-financial for banks, securities firms and insurers);
- annual: the lines of Chất lượng báo cáo, costs (selling, admin) negative as Vnstock served them;
- dividends (cash per share), issues (stock dividends and bonus shares) and share_issues (with rights and placements as "raise"),
  from VNDirect's events, dated on their ex-rights day;
- shares_outstanding: VNDirect ratio 51004.

A line VNDirect lacks is left out; nothing is filled in.
"""

import json
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

from .financial_ratios import kind_of
from .providers.vndirect_data import BASE, default_get, events as vndirect_events, is_english_twin
from .sectors import load_sectors
from .statements import StatementStore

SHARES_URL = BASE + "ratios/latest?filter=itemCode:51004&where=code:{symbol}&order=reportDate&fields=itemCode,value,reportDate"
ANNUAL = {"revenue": "revenue", "gross_profit": "gross_profit", "selling": "selling", "admin": "admin", "npat": "profit", "total_assets": "total_assets",
          "current_assets": "current_assets", "current_liabilities": "current_liabilities", "long_liabilities": "long_liabilities",
          "receivables": "receivables", "cfo": "cfo", "cfi": "cfi", "cff": "cff",  # cfi, cff: Sống nhờ tài trợ bên ngoài (22/12/2026)
          "cogs": "cogs", "payables_st": "payables_st",  # Kéo dài trả người bán khi thiếu tiền (22/12/2026)
           "fin_income": "fin_income", "fin_expense": "fin_expense", "pbt": "pbt",
          "other_receivables": "other_receivables", "other_receivables_lt": "other_receivables_lt",
          "prepay_suppliers": "prepay_suppliers", "st_loans_receivable": "st_loans_receivable", "lt_loans_receivable": "lt_loans_receivable",
          "interest_received": "interest_received",
          "invest_gain": "invest_gain", "associates": "associates",  # Lãi bán khoản đầu tư một lần lớn (19/12/2026)
          # XDCB dở dang phình kéo dài, vừa kết chuyển (25/11/2026): construction in progress, net and gross tangible assets, depreciation
          "cip": "cip", "ppe_net": "ppe_net", "ppe_gross": "ppe_gross", "depreciation": "depreciation",
          "prepaid_st": "prepaid_st", "prepaid_lt": "prepaid_lt",  # Chi phí trả trước tăng nhanh hơn doanh thu (25/11/2026)
          "other_long_item": "other_long_item",  # holds goodwill from 2026 (Thông tư 99, 29/12/2026)
          "goodwill": "goodwill", "equity": "equity", "minority_equity": "minority_equity",  # Lợi thế thương mại lớn (25/11/2026)
          "interest": "interest",  # Khả năng trả lãi thấp (25/11/2026)
          # Vốn chủ thay đổi ngoài lợi nhuận; Lỗ lũy kế, vốn chủ dưới vốn góp (25/11/2026)
          "charter_capital": "charter_capital", "retained": "retained", "issue_cash": "issue_cash", "buyback_cash": "buyback_cash",
          "dividends_paid": "dividends_paid",
          "tax": "tax", "tax_current": "tax_current", "tax_deferred": "tax_deferred",  # Thuế suất thực tế thấp (25/11/2026)
          "minority_profit": "minority_profit",  # Lãi hợp nhất chảy nhiều cho cổ đông thiểu số (22/12/2026)
          "convertible_bonds": "convertible_bonds", "conversion_option": "conversion_option",  # Có thể bị pha loãng (25/11/2026)
          "preferred_equity": "preferred_equity", "redeemable_preferred": "redeemable_preferred",  # Cổ phiếu ưu đãi trong vốn chủ (18/12/2026)
          "ar_customers": "ar_customers", "lt_investments": "lt_investments",  # Beneish M-Score (12/12/2026)
          "cash": "cash", "st_debt": "st_debt",  # Tiền lớn không sinh lãi mà vẫn vay (12/12/2026)
          "st_investments": "st_investments", "lt_debt": "lt_debt", "inventory": "inventory"}  # F-Score Dechow (12/12/2026)
COSTS = ("selling", "admin")  # VNDirect: positive; Vnstock (and Chất lượng báo cáo): negative
BONUS, RAISE = ("STOCKDIV", "KINDDIV"), ("ISSUE",)


def _num(value) -> str | None:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return format(d.normalize(), "f") if d.is_finite() else None


def _ratio(percent) -> str | None:
    d = _num(percent)
    return _num(Decimal(d) / 100) if d is not None else None


# Thuyết minh theo năm tài chính (owner, 23/12/2026): the notes (Vietcap) by quarter, each kept only where it agrees with VNDirect's quarter,
# so a company whose year ends in June can add its own year up (Chất lượng báo cáo); Vietcap's years do not always equal their quarters.
NOTE_FIN_PARTS = ("fin_interest", "fin_bond_interest", "fin_dividends", "fin_disposals", "fin_fx_sale", "fin_fx_realised", "fin_fx_unrealised",
                  "fin_other")


def checked_note_quarters(notes: dict | None, quarters: dict) -> dict[str, dict[str, str]]:
    """Cash on hand and the notes' cash total where that total is VNDirect's cash and equivalents of the quarter; deposit and loan interest,
    dividends and bond interest where the notes' financial income parts add up to VNDirect's financial income of the quarter."""
    out = {}
    for p, n in sorted(((notes or {}).get("quarters") or {}).items()):
        st, kept = quarters.get(p) or {}, {}
        if n.get("cash_total") is not None and n.get("cash_on_hand") is not None and st.get("cash") is not None \
                and Decimal(n["cash_total"]) == Decimal(st["cash"]):
            kept.update({"cash_on_hand": n["cash_on_hand"], "cash_notes_total": n["cash_total"]})
        parts = [n.get(k) for k in NOTE_FIN_PARTS]
        if None not in parts and st.get("fin_income") is not None and sum(Decimal(v) for v in parts) == Decimal(st["fin_income"]):
            kept.update({k: n[k] for k in ("fin_interest", "fin_dividends", "fin_bond_interest")})
        if kept:
            out[p] = kept
    return out


def _sale_cap(row: dict) -> str | None:
    """Gains on selling investments and other financial income of the notes (Vietcap), whether or not their period agrees with VNDirect:
    the most of a one-off gain that can sit in financial income (quality._paper_sign; owner, 25/12/2026)."""
    parts = [row.get(k) for k in ("fin_disposals", "fin_other")]
    return None if None in parts else format(sum(Decimal(v) for v in parts).normalize(), "f")


def _agree(notes: str | None, vndirect: str | None) -> bool:
    return notes is not None and vndirect is not None and Decimal(notes) == Decimal(vndirect)


def note_quarters_off(notes: dict | None, quarters: dict) -> dict[str, dict[str, str]]:
    """Why a quarter of the notes was left out, by block ("cash", "fin"): "lech" when it differs from VNDirect's quarter, "thieu" when
    the notes or VNDirect lack a figure for it."""
    out = {}
    for p, n in sorted(((notes or {}).get("quarters") or {}).items()):
        st, why = quarters.get(p) or {}, {}
        if n.get("cash_total") is None or n.get("cash_on_hand") is None or st.get("cash") is None:
            why["cash"] = "thieu"
        elif Decimal(n["cash_total"]) != Decimal(st["cash"]):
            why["cash"] = "lech"
        parts = [n.get(k) for k in NOTE_FIN_PARTS]
        if None in parts or st.get("fin_income") is None:
            why["fin"] = "thieu"
        elif sum(Decimal(v) for v in parts) != Decimal(st["fin_income"]):
            why["fin"] = "lech"
        if why:
            out[p] = why
    return out


def build_record(symbol: str, statements: dict, events: list[dict], *, shares: str | None, now: datetime, notes: dict | None = None,
                 text_note: Callable[[str, str, str | None], dict | None] | None = None) -> dict:
    """notes: the company's Vietcap notes (Thuyết minh tự động); the year's additions to tangible fixed assets join that year.
    text_note(year, VNDirect's financial income, Vietcap's interest and dividends): the audited statement's own note for a year whose
    notes are left out (market/fin_income_notes.stored_fin_received); none, not asked."""
    years, quarters, annual, off, texts = {}, {}, {}, {}, {}
    for y, row in (statements.get("years") or {}).items():
        years[y] = {k: row[src] for k, src in (("npat", "npat_parent"), ("eps", "eps"), ("equity", "equity")) if row.get(src) is not None}
        annual[y] = {}
        for src, name in ANNUAL.items():
            v = _num(row.get(src))
            if v is not None:
                annual[y][name] = _num(-Decimal(v)) if src in COSTS else v
        noted = ((notes or {}).get("years") or {}).get(y, {})
        # the notes' lines a sign reads: the year's additions to tangible fixed assets; cash on hand and the notes' own cash total (12/12/2026)
        # deposit and loan interest, dividends and bond interest: Lãi bán khoản đầu tư một lần lớn takes them out of the investing gain (19/12/2026)
        # Kiểm thuyết minh năm (owner, 23/12/2026): the notes' cash only where their total is VNDirect's cash and equivalents of the year,
        # their interest and dividends only where the eight financial income parts add up to VNDirect's; otherwise both figures are kept
        cash_ok = _agree(noted.get("cash_total"), row.get("cash"))
        parts = [noted.get(k) for k in NOTE_FIN_PARTS]
        fin_sum = None if None in parts else sum(Decimal(v) for v in parts)
        fin_ok = fin_sum is not None and _agree(str(fin_sum), row.get("fin_income"))
        for src, name, ok in (("ppe_cost_add", "ppe_cost_add", True), ("cash_on_hand", "cash_on_hand", cash_ok), ("cash_total", "cash_notes_total", cash_ok),
                              ("fin_interest", "fin_interest", fin_ok), ("fin_dividends", "fin_dividends", fin_ok),
                              ("fin_bond_interest", "fin_bond_interest", fin_ok)):
            if noted.get(src) is not None and ok:
                annual[y][name] = noted[src]
        if (cap := _sale_cap(noted)) is not None:
            annual[y]["fin_sale_cap"] = cap
        why = {}
        if noted.get("cash_total") is not None and row.get("cash") is not None and not cash_ok:
            why["cash"] = {"notes": noted["cash_total"], "vndirect": row["cash"]}
        if fin_sum is not None and row.get("fin_income") is not None and not fin_ok:
            why["fin"] = {"notes": format(fin_sum.normalize(), "f"), "vndirect": row["fin_income"]}
            # Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (owner, 23/12/2026): the audited statement's own note instead
            taken = [noted.get(k) for k in ("fin_interest", "fin_dividends", "fin_bond_interest")]
            got = text_note(y, row["fin_income"], None if None in taken else format(sum(Decimal(v) for v in taken).normalize(), "f")) \
                if text_note else None
            if got:
                annual[y]["fin_received_bctc"] = got["received"]
                texts[y] = {k: got[k] for k in ("nam", "trang", "cach")}
        if why:
            off[y] = why
    for q, row in (statements.get("quarters") or {}).items():
        quarters[q] = {k: row[src] for k, src in (("npat", "npat_parent"), ("equity", "equity")) if row.get(src) is not None}
    dividends, issues, share_issues = [], [], []
    for e in events:
        day, kind = (e.get("effectiveDate") or "")[:10], e.get("type")
        if not day or is_english_twin(e):
            continue
        if kind == "DIVIDEND" and _num(e.get("dividend")):
            dividends.append({"date": day, "cash": _num(e["dividend"])})
        elif kind in BONUS:
            issues.append({"date": day, "ratio": _ratio(e.get("ratio"))})
            share_issues.append({"date": day, "kind": "bonus", "ratio": _ratio(e.get("ratio"))})
        elif kind in RAISE:
            share_issues.append({"date": day, "kind": "raise", "ratio": _ratio(e.get("ratio"))})
    return {"symbol": symbol, "fetched_at": now.isoformat(), "source": "vndirect:finfo", "years": years, "quarters": quarters, "annual": annual,
            "dividends": sorted(dividends, key=lambda d: d["date"]), "issues": sorted(issues, key=lambda d: d["date"]),
            "share_issues": sorted(share_issues, key=lambda d: d["date"]), "shares_outstanding": shares,
            "notes_quarters": checked_note_quarters(notes, statements.get("quarters") or {}),
            "notes_quarters_off": note_quarters_off(notes, statements.get("quarters") or {}), "notes_years_off": dict(sorted(off.items())),
            "notes_years_bctc": dict(sorted(texts.items())),
            "notes_quarters_sale": {q: cap for q, n in sorted(((notes or {}).get("quarters") or {}).items()) if (cap := _sale_cap(n)) is not None}}


class NoStoredStatements(LookupError):
    """The ticker's statements were never fetched (statements-sync covers watched tickers): the code marks it permanent, so the
    sync's retry does not wait 65 s for an answer no wait brings (28/11/2026)."""
    code = "NO_STORED_STATEMENTS"


class VndirectFundamentals:
    """record(symbol, now) for sync_fundamentals; daily closes keep coming from the price provider."""

    # VNDirect's public finfo API has no rate limit like Vnstock's (which the 15 s pause was for): one second between tickers is
    # enough to stay polite (21/11/2026).
    pace_seconds = 1

    def __init__(self, data_dir: Path, get: Callable[[str], str] = default_get, prices=None, hose_get: Callable[[str], str] | None = None):
        self.data_dir, self.get, self.prices, self.hose_get = Path(data_dir), get, prices, hose_get

    def record(self, symbol: str, now: datetime) -> dict:
        sector = load_sectors(self.data_dir)[0].get(symbol)
        store = StatementStore(self.data_dir / ("statements" if kind_of(sector) is None else "statements-financial"))
        statements = store.read(symbol) or {}
        if not statements.get("years") and not statements.get("quarters"):
            raise NoStoredStatements("no stored VNDirect statements yet")
        events = vndirect_events(symbol, get=self.get, today=now.date(), years=10)
        rows = json.loads(self.get(SHARES_URL.format(symbol=symbol.upper()))).get("data", [])
        shares = next((_num(int(r["value"])) for r in rows if str(r.get("itemCode")) == "51004" and r.get("value")), None)
        try:  # HOSE's own count, checked against VNDirect's before a held count changes (fundamentals.decide_shares)
            from .providers.hose_data import outstanding
            hose = outstanding(symbol, get=self.hose_get) if self.hose_get else outstanding(symbol)
        except Exception:  # noqa: BLE001 - HOSE failing leaves the held count as it is
            hose = None
        from .company_notes import CompanyNoteStore
        notes = CompanyNoteStore(self.data_dir / "company-notes").read(symbol) if kind_of(sector) is None else None
        from .fin_income_notes import fiscal_received, text_note_for
        text_note = text_note_for(self.data_dir, symbol) if notes is not None else None
        record = {**build_record(symbol, statements, events, shares=shares, now=now, notes=notes, text_note=text_note), "shares_hose": hose}
        if kind_of(sector) is None:  # Năm tài chính không kết thúc 31/12 (owner, 25/12/2026)
            record["notes_fiscal_bctc"], record["notes_fiscal_off"] = fiscal_received(
                self.data_dir, symbol, statements.get("quarters") or {}, notes, record["notes_quarters"])
        return record

    def fetch_closes(self, symbol: str, start: date, end: date, *, interval: str, index: bool):
        from .providers.vnstock_adapter import VnstockProvider
        self.prices = self.prices or VnstockProvider()
        return self.prices.fetch_closes(symbol, start, end, interval=interval, index=index)
