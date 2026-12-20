"""Cán cân thanh toán quốc tế và dự trữ ngoại hối (MAI buổi 4, owner 20/12/2026), in data/bop.json. The State Bank's page shows one quarter, the
latest, about three months after it ends; IMF's public data service has every quarter since 2022 and the monthly reserves, some four months
late. Amounts in millions of dollars, with the State Bank's signs. NHNN is asked once a day (it refuses a machine that asks too often), IMF
once a week."""

import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from investment_agent.market.leading import VN, MacroError, _plain, _text, error_name

SBV_BOP = "https://sbv.gov.vn/vi/can-can-thanh-toan-quoc-te"
_IMF = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,"
IMF_BOP = _IMF + "BOP/VNM....Q?startPeriod=2022-Q1&detail=dataonly"
IMF_RESERVES = _IMF + "IL/VNM...M?startPeriod=2022-01&detail=dataonly"
IMF_EVERY_DAYS = 7
MAX_AGE_DAYS = 200  # from the quarter's end: the next one comes out about three months after its own
ROUNDING = 3  # millions: each published line is rounded on its own
QUARTERS = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
_LINES = {"a. cán cân vãng lai": "vang_lai", "hàng hóa (ròng)": "hang_hoa", "dịch vụ (ròng)": "dich_vu", "thu nhập đầu tư (ròng)": "thu_nhap_dau_tu",
          "chuyển giao vãng lai (ròng)": "chuyen_giao", "b. cán cân vốn": "von", "c. cán cân tài chính": "tai_chinh",
          "đầu tư trực tiếp (ròng)": "truc_tiep", "đầu tư gián tiếp (ròng)": "gian_tiep", "đầu tư khác (ròng)": "khac",
          "d. lỗi và sai sót": "loi_sai_sot", "e. cán cân tổng thể": "tong_the", "hàng hóa: nhập khẩu f.o.b": "nhap_hang", "dịch vụ: nhập khẩu": "nhap_dich_vu"}
_NET, _ASSETS_LESS_DEBTS = "NETCD_T", "NNAFANIL_T"
_SERIES = {"vang_lai": (_NET, "CAB"), "hang_hoa": (_NET, "G"), "dich_vu": (_NET, "S"), "thu_nhap_dau_tu": (_NET, "IN1"), "chuyen_giao": (_NET, "IN2"),
           "vang_lai_va_von": (_NET, "CKAB"), "truc_tiep": (_ASSETS_LESS_DEBTS, "D_F"), "gian_tiep": (_ASSETS_LESS_DEBTS, "P_F"), "khac": (_ASSETS_LESS_DEBTS, "O_F"),
           "loi_sai_sot": (_NET, "EO"), "tong_the": ("A_T", "R_F"), "nhap_khau": ("DB_T", "GS")}


def quarter_end(quarter: str) -> date:
    year, month = int(quarter[:4]), 3 * int(quarter[-1])
    return date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)


def _holds(v: dict[str, Decimal]) -> bool:
    return abs(v["vang_lai"] + v["von"] + v["tai_chinh"] + v["loi_sai_sot"] - v["tong_the"]) <= ROUNDING


def parse_sbv_bop(page: str) -> dict[str, dict[str, str]]:
    page = unicodedata.normalize("NFC", page)
    text = _text(page)
    title = re.search(r"(?i)\bquý\s+(iv|i{1,3})\s+năm\s+(\d{4})", text)
    found: dict[str, Decimal] = {}
    for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", page):
        cells = [re.sub(r"\s+", " ", _text(c)).strip() for c in re.findall(r"(?is)<td[^>]*>(.*?)</td>", tr)]
        key = _LINES.get((cells[0] or cells[1]).lower()) if len(cells) == 3 else None
        if key and key not in found and re.fullmatch(r"-?(\d+|\d{1,3}(\.\d{3})+)", cells[2]):
            found[key] = Decimal(cells[2].replace(".", ""))
    if not title or not re.search(r"(?i)đơn vị:\s*triệu usd", text) or set(found) != set(_LINES.values()) or not _holds(found):
        raise MacroError("sbv_bop_unreadable")
    found["nhap_khau"] = found.pop("nhap_hang") + found.pop("nhap_dich_vu")
    return {f"{title.group(2)}-Q{QUARTERS[title.group(1).lower()]}": {k: _plain(v) for k, v in found.items()}}


def _series(xml: str) -> list[tuple[dict[str, str], dict[str, Decimal]]]:
    return [(dict(re.findall(r'(\w+)="([^"]*)"', head)), {p: Decimal(v) for p, v in re.findall(r'TIME_PERIOD="([^"]+)"\s+OBS_VALUE="([^"]+)"', body)})
            for head, body in re.findall(r"(?s)<Series ([^>]*[^/])>(.*?)</Series>", xml)]


def _millions(value: Decimal) -> Decimal:
    return (value / 1000000).quantize(Decimal(1), ROUND_HALF_UP)


def parse_imf_bop(xml: str) -> dict[str, dict[str, str]]:
    """IMF counts the financial account as assets less debts, the State Bank the other way round: turned here to the State Bank's sign. A
    quarter missing a line, or whose parts do not add up to the overall balance, is left out."""
    by = {(a.get("BOP_ACCOUNTING_ENTRY"), a.get("INDICATOR")): v for a, v in _series(xml) if a.get("UNIT") == "USD"}
    out = {}
    for quarter in sorted(by.get(_SERIES["vang_lai"], {})):
        if any(quarter not in by.get(code, {}) for code in _SERIES.values()):
            continue
        v = {k: _millions(by[code][quarter]) * (-1 if code[0] == _ASSETS_LESS_DEBTS else 1) for k, code in _SERIES.items()}
        v["von"] = v.pop("vang_lai_va_von") - v["vang_lai"]
        v["tai_chinh"] = v["truc_tiep"] + v["gian_tiep"] + v["khac"]
        if re.fullmatch(r"\d{4}-Q[1-4]", quarter) and _holds(v):
            out[quarter] = {k: _plain(x) for k, x in v.items()}
    if not out:
        raise MacroError("imf_bop_unreadable")
    return out


def parse_imf_reserves(xml: str) -> dict[str, str]:
    """Official reserves without gold, in millions of dollars, by month."""
    for a, values in _series(xml):
        if a.get("INDICATOR") == "RXF11_REVS" and a.get("UNIT") == "USD" and values:
            return {p.replace("-M", "-"): _plain(_millions(v)) for p, v in sorted(values.items())}
    raise MacroError("imf_reserves_unreadable")


class BopStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "bop.json"

    def read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def read_on(self, what: str) -> date | None:
        at = self.read().get(f"{what}_read_at")
        return datetime.fromisoformat(at).astimezone(VN).date() if at else None

    def _save(self, saved: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)

    def mark(self, what: str) -> None:
        self._save({**self.read(), f"{what}_read_at": datetime.now(timezone.utc).isoformat()})

    def add_quarters(self, quarters: dict[str, dict], source: str) -> None:
        """IMF's figures carry the State Bank's later revisions, so they replace its first ones and are not taken back."""
        saved = self.read()
        kept = dict(saved.get("quarters", {}))
        for q, v in quarters.items():
            if source == "IMF" or kept.get(q, {}).get("nguon") != "IMF":
                kept[q] = {**v, "nguon": source}
        self._save({**saved, "quarters": dict(sorted(kept.items()))})

    def add_reserves(self, months: dict[str, str]) -> None:
        saved = self.read()
        self._save({**saved, "reserves": dict(sorted({**saved.get("reserves", {}), **months}.items()))})


def bop_sync(store: BopStore, *, get, today: date) -> str:
    result = "ok"
    for what, url, every, keep in (("sbv", SBV_BOP, 1, lambda t: store.add_quarters(parse_sbv_bop(t), "NHNN")),
                                   ("imf_bop", IMF_BOP, IMF_EVERY_DAYS, lambda t: store.add_quarters(parse_imf_bop(t), "IMF")),
                                   ("imf_reserves", IMF_RESERVES, IMF_EVERY_DAYS, lambda t: store.add_reserves(parse_imf_reserves(t)))):
        last = store.read_on(what)
        if last is not None and (today - last).days < every:
            continue
        try:
            keep(get(url))
            store.mark(what)
        except Exception as exc:  # noqa: BLE001 - one source failing never stops the others
            result = f"error:{error_name(exc)}"
    return result
