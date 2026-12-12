"""Thuyết minh tự động (25/11/2026; docs/superpowers/specs/2026-11-25-thuyet-minh-tu-dong-design.md): the notes to the statements of watched
non-financial companies from Vietcap's public IQ API (the source the owner approved on 08/11/2026 for the banks' notes): borrowings by kind,
financial income and costs by kind, and the year's movement of tangible fixed assets, which VNDirect does not split.

One call per company, 10 seconds before each (robots.txt Crawl-delay; this step follows bank-notes-sync, which also asks Vietcap), under this
application's own name; each company at most weekly and at most fifteen a run, the oldest first (a step is stopped after 10 minutes); a refused
or failed call ends the run, the rest waiting for the next. Only the named lines are kept, in whole đồng as given; a missing figure is left out.
Public figures, no AI. One JSON file per company under data/company-notes; a company Vietcap answers with no rows for (a new listing) is missing,
not failed: _absent.json keeps when it was asked, and it is asked again when its turn comes like a kept company.
"""

import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

from investment_agent.market.financial_ratios import kind_of

URL = "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company/{symbol}/financial-statement?section=NOTE"
SOURCE = "vietcap:iq"
DELAY_SECONDS = 10
MAX_AGE = timedelta(days=7)
LIMIT = 40  # owner, 26/11/2026: every non-financial HOSE company; 40 calls 10 s apart stay inside a step's 10 minutes
OTHERS_MAX_AGE = timedelta(days=14)  # the companies not watched: every two weeks
# Vietcap's NOTE fields (financial-statement/metrics, checked 25/11/2026) → names
FIELDS = {
    "st_loans_contract": "noc66", "lt_due": "noc67", "lt_bank": "noc94", "lt_other": "noc95", "bonds": "noc96", "finance_lease": "noc97",
    "fin_interest": "noc123", "fin_bond_interest": "noc124", "fin_dividends": "noc125", "fin_disposals": "noc155", "fin_fx_sale": "noc126",
    "fin_fx_realised": "noc127", "fin_fx_unrealised": "noc128", "fin_other": "noc130",
    "exp_interest": "noc132", "exp_disposals": "noc134", "exp_fx_realised": "noc136", "exp_fx_unrealised": "noc137", "exp_provision": "noc138",
    "exp_other": "noc139",
    "ppe_cost_open": "noc36", "ppe_cost_add": "noc37", "ppe_cost_out": "noc38", "ppe_dep_add": "noc41",
    # Chi phí theo yếu tố, hàng tồn kho theo loại (25/11/2026)
    "cost_total": "noc140", "cost_materials": "noc141", "cost_labour": "noc142", "cost_depreciation": "noc143", "cost_services": "noc144",
    "cost_other": "noc145",
    "inv_transit": "noc16", "inv_materials": "noc17", "inv_tools": "noc18", "inv_wip": "noc19", "inv_finished": "noc20", "inv_goods": "noc21",
    "inv_consigned": "noc22", "inv_bonded": "noc23", "inv_property": "noc24",
    # Tiền theo loại (12/12/2026): cash on hand, at banks, in transit, equivalents, and their total, for Tiền mặt tại quỹ lớn
    "cash_total": "noc1", "cash_on_hand": "noc2", "cash_bank": "noc3", "cash_transit": "noc4", "cash_equivalents": "noc5",
}
# The page's own labels (Thuyết minh tự động), also used by the public-data MCP tool thuyet_minh
NOTE_LABELS = {
    "st_loans_contract": "Vay ngắn hạn (theo hợp đồng)", "lt_due": "Vay dài hạn đến hạn trả", "lt_bank": "Vay dài hạn ngân hàng",
    "lt_other": "Vay dài hạn đối tượng khác", "bonds": "Trái phiếu phát hành", "finance_lease": "Thuê tài chính",
    "fin_interest": "Lãi tiền gửi, cho vay", "fin_bond_interest": "Lãi trái phiếu, kỳ phiếu", "fin_dividends": "Cổ tức, lợi nhuận được chia",
    "fin_disposals": "Lãi thanh lý đầu tư", "fin_fx_sale": "Lãi bán ngoại tệ", "fin_fx_realised": "Lãi tỷ giá đã thực hiện",
    "fin_fx_unrealised": "Lãi tỷ giá chưa thực hiện", "fin_other": "Doanh thu tài chính khác",
    "exp_interest": "Lãi tiền vay", "exp_disposals": "Lỗ thanh lý đầu tư", "exp_fx_realised": "Lỗ tỷ giá đã thực hiện",
    "exp_fx_unrealised": "Lỗ tỷ giá chưa thực hiện", "exp_provision": "Dự phòng giảm giá đầu tư", "exp_other": "Chi phí tài chính khác",
    "ppe_cost_open": "Nguyên giá TSCĐ hữu hình đầu năm", "ppe_cost_add": "Tăng trong năm (mua mới, kết chuyển XDCB)", "ppe_cost_out": "Giảm trong năm",
    "cost_total": "Tổng chi phí theo yếu tố", "cost_materials": "Nguyên liệu, vật liệu", "cost_labour": "Nhân công", "cost_depreciation": "Khấu hao TSCĐ",
    "cost_services": "Dịch vụ mua ngoài", "cost_other": "Chi phí khác bằng tiền",
    "inv_transit": "Hàng mua đang đi đường", "inv_materials": "Nguyên liệu, vật liệu", "inv_tools": "Công cụ, dụng cụ", "inv_wip": "Chi phí SX, KD dở dang",
    "inv_finished": "Thành phẩm", "inv_goods": "Hàng hóa", "inv_consigned": "Hàng gửi đi bán", "inv_bonded": "Hàng hóa kho bảo thuế",
    "inv_property": "Hàng hóa bất động sản",
    "cash_on_hand": "Tiền mặt tại quỹ", "cash_bank": "Tiền gửi ngân hàng", "cash_transit": "Tiền đang chuyển", "cash_equivalents": "Các khoản tương đương tiền",
    "cash_total": "Tiền và tương đương tiền",
}
# Groups as the page shows them
NOTE_GROUPS = {"no_vay": ("st_loans_contract", "lt_due", "lt_bank", "lt_other", "bonds", "finance_lease"),
               "doanh_thu_tai_chinh": ("fin_interest", "fin_bond_interest", "fin_dividends", "fin_disposals", "fin_fx_sale", "fin_fx_realised", "fin_fx_unrealised", "fin_other"),
               "chi_phi_tai_chinh": ("exp_interest", "exp_disposals", "exp_fx_realised", "exp_fx_unrealised", "exp_provision", "exp_other"),
               "tai_san_co_dinh": ("ppe_cost_open", "ppe_cost_add", "ppe_cost_out"),
               "chi_phi_theo_yeu_to": ("cost_total", "cost_materials", "cost_labour", "cost_depreciation", "cost_services", "cost_other"),
               "ton_kho": ("inv_transit", "inv_materials", "inv_tools", "inv_wip", "inv_finished", "inv_goods", "inv_consigned", "inv_bonded", "inv_property"),
               "tien": ("cash_on_hand", "cash_bank", "cash_transit", "cash_equivalents", "cash_total")}
# Raised when FIELDS gains lines: a record kept with an older set is due before its week is out. 2: costs by element, inventory by kind;
# 3: cash by kind (12/12/2026)
FIELDS_VERSION = 3
_SYMBOL = re.compile(r"^[A-Z0-9]{1,10}$")
ABSENT_FILE = "_absent.json"  # {symbol: when Vietcap last answered with no rows}


class CompanyNoteStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def _path(self, symbol: str) -> Path:
        if not _SYMBOL.fullmatch(symbol.upper()):
            raise ValueError("invalid symbol")
        return self.root / f"{symbol.upper()}.json"

    def read(self, symbol: str) -> dict | None:
        path = self._path(symbol)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save(self, record: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self._path(record["symbol"])
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)

    def read_absent(self) -> dict[str, str]:
        path = self.root / ABSENT_FILE
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def save_absent(self, absent: dict[str, str]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / ABSENT_FILE
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(sorted(absent.items())), ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


def _whole(value) -> str | None:
    if value is None:
        return None
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return format(d.to_integral_value(ROUND_HALF_UP), "f") if d.is_finite() else None


def parse_company_notes(text: str, *, symbol: str) -> dict:
    """{"years": {year: {name: đồng}}, "quarters": {"2026-Q3": {...}}}; another ticker's rows and missing figures are left out."""
    data = json.loads(text).get("data") or {}
    out = {"years": {}, "quarters": {}}
    for part in ("years", "quarters"):
        for row in data.get(part) or []:
            if str(row.get("ticker", "")).upper() != symbol.upper():
                continue
            try:
                year, length = int(row["yearReport"]), int(row["lengthReport"])
            except (KeyError, TypeError, ValueError):
                continue
            if part == "years" and length != 5 or part == "quarters" and length not in (1, 2, 3, 4):
                continue
            values = {name: v for name, code in FIELDS.items() if (v := _whole(row.get(code))) is not None}
            if values:
                out[part][str(year) if part == "years" else f"{year}-Q{length}"] = values
    return {k: dict(sorted(v.items())) for k, v in out.items()}


def sync_company_notes(store: CompanyNoteStore, sectors: dict[str, str | None], *, get: Callable[[str], str],
                       sleep: Callable[[float], None] = time.sleep, now: datetime | None = None, limit: int = LIMIT,
                       others: dict[str, str | None] | None = None) -> dict[str, str]:
    """Refresh the non-financial watched companies a week old or missing, the oldest first; then the other non-financial HOSE companies
    (`others`) two weeks old or missing (owner, 26/11/2026); at most `limit` in all. ok, fresh, missing (no rows at the source), later, skipped,
    error."""
    now = now or datetime.now(timezone.utc)
    results, due = {}, []
    absent = store.read_absent()
    before = dict(absent)
    for rank, group, max_age in ((0, sectors, MAX_AGE), (1, {s: v for s, v in (others or {}).items() if s not in sectors}, OTHERS_MAX_AGE)):
        for symbol in sorted(s for s, sector in group.items() if kind_of(sector) is None):
            old = store.read(symbol)
            if old and old.get("fields_version", 1) >= FIELDS_VERSION and now - datetime.fromisoformat(old["fetched_at"]) < max_age:
                results[symbol] = "fresh"
            elif not old and symbol in absent and now - datetime.fromisoformat(absent[symbol]) < max_age:
                results[symbol] = "missing"
            else:
                due.append((rank, old["fetched_at"] if old else absent.get(symbol, ""), symbol))
    refused = False
    for i, (_, _, symbol) in enumerate(sorted(due)):
        if i >= limit:
            results[symbol] = "later"
            continue
        if refused:  # Vietcap said no: ask nothing more in this run
            results[symbol] = "skipped"
            continue
        sleep(DELAY_SECONDS)
        try:
            parsed = parse_company_notes(get(URL.format(symbol=symbol)), symbol=symbol)
        except Exception as exc:
            results[symbol] = f"error:{type(exc).__name__}"
            refused = True
            continue
        if not parsed["years"] and not parsed["quarters"]:
            results[symbol] = "missing"
            absent[symbol] = now.isoformat()
            continue
        store.save({"symbol": symbol, "fetched_at": now.isoformat(), "source": SOURCE, "fields_version": FIELDS_VERSION, **parsed})
        absent.pop(symbol, None)
        results[symbol] = "ok"
    if absent != before:
        store.save_absent(absent)
    return dict(sorted(results.items()))
