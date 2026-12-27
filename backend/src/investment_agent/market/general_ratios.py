"""Chỉ số tài chính doanh nghiệp thường: VNDirect's own quarterly ratios (v4/ratios) for every HOSE ticker outside banks, securities
firms and insurers, which keep their sector set in financial_ratios.py and data/financial-ratios.

Kept apart under data/financial-ratios-general so nothing the ticker page or the health score reads changes; Claude reads them through
the public-data MCP tool. One call per ticker for the codes below from 2017; each code's label is VNDirect's own itemName. A ticker
never fetched comes first, then those not refreshed for a week, oldest first, up to the limit of the run. Values are as VNDirect
works them out (ratios as fractions, days, times or đồng); rows for another ticker or code are dropped, nothing is filled in.
"""

import json
import os
import re
import time
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Callable

import httpx

from .financial_ratios import FIRST_START, kind_of, parse_ratios

# Return, margins, balance-sheet strength, cash and working capital, growth and payout: quarter-end (AQ), quarter (QR) or four
# quarters (TR) as VNDirect names them. Checked against KDH at 30/09/2026 on 26/11/2026.
CODES = ("ROAE_TR_AVG4Q", "ROAA_TR_AVG4Q", "ROIC_TR_AVG4Q", "GROSS_MARGIN_QR", "GROSS_MARGIN_TR", "NET_MARGIN_TR", "OPERATING_EBIT_MARGIN_TR",
         "CURRENT_RATIO_AQ", "QUICK_RATIO_AQ", "DEBT_TO_EQUITY_AQ", "EQUITY_TO_ASSET_AQ", "NET_CASH_TO_EQUITY_AQ", "DEBT_EBITDA",
         "INTEREST_COVERAGE_TR", "CFO_TO_SALES_TR", "DSO_TR_AVG5Q", "DIO_TR_AVG5Q", "DPO_TR_AVG5Q", "CASH_CONVERSION_CYCLE_TR_AVG5Q",
         "EPS_TR", "BVPS_AQ", "NET_SALES_TR_GRYOY", "NET_PROFIT_TR_GRYOY", "EPS_TR_GR3YR", "DIVIDEND_PAYOUT_TR",
         # Tăng trưởng doanh thu 3 năm (CGBA buổi 1, 14/12/2026): the mean of the three yearly growths of four-quarter net revenue, not a
         # compound rate (matched HPG's statements at five quarter ends to the fifth decimal)
         "NET_SALES_TR_GR3YR",
         # Tăng trưởng LN ròng 3 năm (14/12/2026): the same mean for four-quarter parent profit (matched HPG at five quarter ends); a year that
         # dips makes it overstate the three years (HPG Q3/2025: +160% while profit was below three years before)
         "NET_PROFIT_TR_GR3YR",
         # Tăng trưởng cổ tức 3 năm (owner, 14/12/2026): cash dividends the parent paid over four quarters, for the growth worked out below
         "DIVIDEND_PAID_TR",
         # Tăng trưởng vốn chủ sở hữu 3 năm (14/12/2026): quarter-end equity, minority interests included; VNDirect's own three-year code
         # (OWNERS_EQUITY_AQ_GR3YR) is there only at year ends
         "OWNERS_EQUITY_AQ",
         # Tăng trưởng tổng tài sản 3 năm (14/12/2026): quarter-end total assets; TOTAL_ASSETS_AQ_GR3YR is there only at year ends
         "TOTAL_ASSETS_AQ",
         # Tăng trưởng LN gộp 3 năm (14/12/2026): VNDirect's own, every quarter; the same mean (matched HPG at eleven quarter ends)
         "GROSS_PROFIT_TR_GR3YR",
         # Tăng trưởng dòng tiền HĐKD 3 năm (14/12/2026): VNDirect's own, every quarter (matched HPG); left out by VNDirect when one of the
         # four is negative
         "CFO_TR_GR3YR",
         # Tăng trưởng EBITDA 3 năm (14/12/2026): VNDirect's operating EBITDA = gross profit − selling − administrative + depreciation (matched
         # HPG), not Bảng số tài chính's EBITDA (EBIT + depreciation)
         "OPERATING_EBITDA_TR_GR3YR",
         # Vòng quay tổng tài sản (CGBA buổi 2, 15/12/2026): four-quarter net revenue, for APP_ASSET_TURNOVER_TR below
         "NET_SALES_TR")
# Raised when CODES gains a code: a file saved under an older set is fetched again before its week is up (a file without one is set 1)
CODES_VERSION = 10  # 10: NET_SALES_TR for the asset turnover (15/12/2026)
# Three-year growth VNDirect does not give for every quarter, worked out by the application from a stored code: (derived code, base code,
# name, floor). The mean of the three yearly growths at the same quarter end, as VNDirect's own three-year codes (matched against HPG); none
# unless all four values are there, above zero and at least the floor. Stock dividends are not in DIVIDEND_PAID_TR; four quarters paying
# under 1 tỷ đồng count as no cash dividend (owner, 14/12/2026: HPG's 34 million of odd-lot cash made +2.150.560%).
DERIVED = (("APP_DIVIDEND_PAID_TR_GR3YR", "DIVIDEND_PAID_TR", "Tăng trưởng tiền cổ tức công ty mẹ trả 4 quý BQ 3 năm (ứng dụng tính)",
            Decimal(10**9)),
           ("APP_OWNERS_EQUITY_AQ_GR3YR", "OWNERS_EQUITY_AQ", "Tăng trưởng vốn chủ sở hữu cuối quý BQ 3 năm (ứng dụng tính)", Decimal(0)),
           ("APP_TOTAL_ASSETS_AQ_GR3YR", "TOTAL_ASSETS_AQ", "Tăng trưởng tổng tài sản cuối quý BQ 3 năm (ứng dụng tính)", Decimal(0)))
_PLACES = Decimal("1e-10")
TURNOVER, TURNOVER_NAME = "APP_ASSET_TURNOVER_TR", "Vòng quay tổng tài sản 4 quý (ứng dụng tính)"
# Shown in Bảng số tài chính of a general company (owner, 26/11/2026; docs/superpowers/specs/2026-11-26-chi-so-doanh-nghiep-thuong-trang-ma-design.md)
GENERAL_DISPLAY = (("ROAE_TR_AVG4Q", "ROAE", "pct1"), ("ROAA_TR_AVG4Q", "ROAA", "pct2"), ("ROIC_TR_AVG4Q", "ROIC", "pct1"),
                   ("GROSS_MARGIN_TR", "Biên lợi nhuận gộp 4 quý", "pct1"), ("NET_MARGIN_TR", "Biên lợi nhuận ròng 4 quý", "pct1"),
                   ("CFO_TO_SALES_TR", "Dòng tiền kinh doanh / doanh thu 4 quý", "pct1"), ("DEBT_TO_EQUITY_AQ", "Nợ vay / vốn chủ", "times"),
                   ("DEBT_EBITDA", "Nợ vay / EBITDA 4 quý", "times"),  # quy ước chuẩn (22/12/2026)
                   ("CURRENT_RATIO_AQ", "Thanh toán hiện thời", "times"), ("INTEREST_COVERAGE_TR", "Khả năng trả lãi vay 4 quý", "times"),
                   ("DSO_TR_AVG5Q", "Số ngày phải thu", "days"), ("DIO_TR_AVG5Q", "Số ngày tồn kho", "days"),
                   ("DPO_TR_AVG5Q", "Số ngày phải trả", "days"),  # Bộ chỉ số hoạt động (22/12/2026): chu kỳ vận động vốn = DIO + DSO − DPO
                   ("CASH_CONVERSION_CYCLE_TR_AVG5Q", "Chu kỳ vận động vốn", "days"),
                   ("NET_SALES_TR_GR3YR", "Tăng trưởng doanh thu 4 quý so cùng kỳ, trung bình 3 năm", "pct1"),
                   ("GROSS_PROFIT_TR_GR3YR", "Tăng trưởng lợi nhuận gộp 4 quý so cùng kỳ, trung bình 3 năm", "pct1"),
                   ("OPERATING_EBITDA_TR_GR3YR", "Tăng trưởng EBITDA hoạt động (LN HĐKD lõi + khấu hao) 4 quý so cùng kỳ, trung bình 3 năm", "pct1"),
                   ("NET_PROFIT_TR_GR3YR", "Tăng trưởng LNST công ty mẹ 4 quý so cùng kỳ, trung bình 3 năm", "pct1"),
                   # Tăng trưởng EPS 3 năm (14/12/2026): EPS_TR is not adjusted for bonus shares, so a bonus issue pulls it down
                   ("EPS_TR_GR3YR", "Tăng trưởng EPS 4 quý (chưa điều chỉnh cổ phiếu thưởng) so cùng kỳ, trung bình 3 năm", "pct1"),
                   ("CFO_TR_GR3YR", "Tăng trưởng dòng tiền HĐKD 4 quý so cùng kỳ, trung bình 3 năm", "pct1"),
                   ("APP_DIVIDEND_PAID_TR_GR3YR", "Tăng trưởng tiền cổ tức công ty mẹ trả 4 quý so cùng kỳ, trung bình 3 năm (ứng dụng tính)", "pct1"),
                   ("APP_OWNERS_EQUITY_AQ_GR3YR", "Tăng trưởng vốn chủ sở hữu cuối quý so cùng kỳ, trung bình 3 năm (ứng dụng tính)", "pct1"),
                   ("APP_TOTAL_ASSETS_AQ_GR3YR", "Tăng trưởng tổng tài sản cuối quý so cùng kỳ, trung bình 3 năm (ứng dụng tính)", "pct1"),
                   ("APP_ASSET_TURNOVER_TR", "Vòng quay tổng tài sản 4 quý (doanh thu thuần ÷ tổng tài sản bình quân, ứng dụng tính)", "times"),
                   ("DIVIDEND_PAYOUT_TR", "Tỷ lệ chi trả cổ tức tiền 4 quý (VNDirect)", "pct1"))  # Cổ tức và thị trường (22/12/2026)
# Bài Các phương pháp phân tích BCTC (owner, 22/12/2026): the lesson's five groups in its order, then cash and growth; Thanh toán
# nhanh and Thanh toán bằng tiền (bài Bộ chỉ số thanh khoản) are the app's own (market/ratio_benchmarks.py). P/E, P/B sit in Quy mô và định giá of Bảng số tài chính.
RATIO_GROUPS = (
    ("Khả năng thanh toán", ("CURRENT_RATIO_AQ", "APP_QUICK_RATIO", "APP_CASH_RATIO", "APP_IMMEDIATE_RATIO")),
    ("Hoạt động", ("APP_ASSET_TURNOVER_TR", "DSO_TR_AVG5Q", "DIO_TR_AVG5Q", "DPO_TR_AVG5Q", "CASH_CONVERSION_CYCLE_TR_AVG5Q")),
    ("Nợ và đòn bẩy", ("DEBT_TO_EQUITY_AQ", "DEBT_EBITDA", "INTEREST_COVERAGE_TR")),
    ("Sinh lợi", ("ROAE_TR_AVG4Q", "ROAA_TR_AVG4Q", "ROIC_TR_AVG4Q", "GROSS_MARGIN_TR", "NET_MARGIN_TR")),
    ("Cổ tức và thị trường", ("DIVIDEND_PAYOUT_TR",)),
    ("Dòng tiền", ("CFO_TO_SALES_TR",)),
    ("Tăng trưởng", ("NET_SALES_TR_GR3YR", "GROSS_PROFIT_TR_GR3YR", "OPERATING_EBITDA_TR_GR3YR", "NET_PROFIT_TR_GR3YR", "EPS_TR_GR3YR",
                     "CFO_TR_GR3YR", "APP_DIVIDEND_PAID_TR_GR3YR", "APP_OWNERS_EQUITY_AQ_GR3YR", "APP_TOTAL_ASSETS_AQ_GR3YR")),
)
_GROUP_OF = {c: g for g, codes in RATIO_GROUPS for c in codes}
# so_sanh_nganh compares a few more VNDirect ratios than the table shows: one-year growths
_GROUP_OF.update({"NET_SALES_TR_GRYOY": "Tăng trưởng", "NET_PROFIT_TR_GRYOY": "Tăng trưởng"})


def group_of(code: str) -> str | None:
    """The lesson group of a general company's ratio, None for one outside them."""
    return _GROUP_OF.get(code)
URL = "https://api-finfo.vndirect.com.vn/v4/ratios?q=code:{symbol}~ratioCode:{codes}~reportDate:gte:{start}&sort=reportDate:desc&size=2000"
SOURCE = "vndirect:finfo"
STALE = timedelta(days=7)
_SYMBOL = re.compile(r"^[A-Z0-9]{1,10}$")


class GeneralRatioStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir) / "financial-ratios-general"

    def _path(self, symbol: str) -> Path:
        if not _SYMBOL.fullmatch(symbol or ""):
            raise ValueError("invalid symbol")
        return self.root / f"{symbol}.json"

    def read(self, symbol: str) -> dict | None:
        path = self._path(symbol)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def save(self, symbol: str, record: dict) -> None:
        path = self._path(symbol)
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


def _names(text: str, *, symbol: str) -> dict[str, str]:
    out = {}
    for row in json.loads(text).get("data") or []:
        if row.get("code") == symbol and row.get("ratioCode") in CODES and str(row.get("itemName") or "").strip():
            out.setdefault(row["ratioCode"], " ".join(str(row["itemName"]).split()))
    return dict(sorted(out.items()))


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


class TruncatedAnswer(Exception):
    """VNDirect holds more rows than one page gave: saving would drop quarters."""


def derive_growth(quarters: dict[str, dict[str, str]]) -> dict[str, str]:
    """Adds each DERIVED code to the quarters that can have it (in place); returns the names of the derived codes worked out."""
    for code, base, _, floor in DERIVED:
        for day, row in quarters.items():
            back = [quarters.get(f"{int(day[:4]) - k}{day[4:]}", {}).get(base) for k in range(4)]
            if any(v is None for v in back):
                continue
            values = [Decimal(v) for v in back]
            if any(v <= 0 or v < floor for v in values):
                continue
            mean = sum((values[k] / values[k + 1] - 1 for k in range(3)), Decimal(0)) / 3
            row[code] = format(mean.quantize(_PLACES, ROUND_HALF_UP).normalize(), "f")
    names = {code: name for code, _, name, _ in DERIVED if any(code in row for row in quarters.values())}
    for day, row in quarters.items():  # Vòng quay tổng tài sản (owner, 15/12/2026): as DuPont's in Bảng số tài chính
        sales, now = row.get("NET_SALES_TR"), row.get("TOTAL_ASSETS_AQ")
        before = quarters.get(f"{int(day[:4]) - 1}{day[4:]}", {}).get("TOTAL_ASSETS_AQ")
        if sales is None or now is None or before is None or Decimal(now) + Decimal(before) <= 0:
            continue
        turnover = Decimal(sales) / ((Decimal(now) + Decimal(before)) / 2)
        row[TURNOVER] = format(turnover.quantize(_PLACES, ROUND_HALF_UP).normalize(), "f")
        names[TURNOVER] = TURNOVER_NAME
    return names


RETRY_AT_MOST, RETRY_AFTER = 10, 10.0  # owner, 27/12/2026: tickers asked again at the end of the run, and the seconds waited before


def sync_general_ratios(data_dir: Path, *, get: Callable[[str], str], now: datetime, symbols: list[str] | None = None, limit: int = 60,
                        sleep: Callable[[float], None] = time.sleep, pace: float = 0.5) -> dict:
    store = GeneralRatioStore(data_dir)
    if symbols:
        todo = [s.strip().upper() for s in symbols if _SYMBOL.fullmatch(s.strip().upper())]
        due = len(todo)
    else:
        sectors = _read_json(Path(data_dir) / "industries.json").get("sectors") or {}
        listed = [s for s in (_read_json(Path(data_dir) / "hose-listing.json").get("listing") or {}).get("symbols") or []
                  if _SYMBOL.fullmatch(str(s)) and kind_of(sectors.get(s)) is None]
        ages = []
        for s in listed:
            record = store.read(s)
            when = datetime.fromisoformat(record["fetched_at"]) if record and record.get("fetched_at") else None
            if when is None or now - when >= STALE or (record.get("codes_version") or 1) < CODES_VERSION:
                ages.append((when is not None, when.isoformat() if when else "", s))
        pending = [s for _, _, s in sorted(ages)]
        due, todo = len(pending), pending[:max(0, limit)]
    updated = empty = 0
    failed: dict[str, str] = {}
    dropped: list[str] = []

    def ask(symbol: str) -> None:
        nonlocal updated, empty
        try:
            text = get(URL.format(symbol=symbol, codes=",".join(CODES), start=FIRST_START))
            body = json.loads(text)
            if int(body.get("totalElements") or 0) > len(body.get("data") or []):
                raise TruncatedAnswer(symbol)
            quarters = parse_ratios(text, symbol=symbol, codes=CODES)
        except Exception as exc:  # noqa: BLE001 - one ticker failing must not stop the run; it is reported
            failed[symbol] = type(exc).__name__
            if isinstance(exc, httpx.TransportError):
                dropped.append(symbol)
            return
        failed.pop(symbol, None)
        if not quarters:
            empty += 1
            return
        derived = derive_growth(quarters)
        store.save(symbol, {"symbol": symbol, "kind": "general", "fetched_at": now.isoformat(), "source": SOURCE, "codes_version": CODES_VERSION,
                            "names": _names(text, symbol=symbol) | derived, "quarters": quarters})
        updated += 1

    for i, symbol in enumerate(todo):
        if i:
            sleep(pace)
        ask(symbol)
    if 0 < len(dropped) <= RETRY_AT_MOST:  # a few dropped connections, asked once more; more than that is the source being down
        for i, symbol in enumerate(list(dropped)):
            sleep(pace if i else RETRY_AFTER)
            ask(symbol)
    return {"status": "partial" if failed else "ok", "due": due, "updated": updated, "empty": empty, "failed": failed}
