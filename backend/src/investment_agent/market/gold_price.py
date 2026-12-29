"""Gold prices from Phú Quý's public price table (phuquygroup.vn home page): every kind — SJC bars, Phú Quý rings, jewellery by
purity — with Phú Quý's buying and selling price per chỉ and the time the page gives. phuquygroup.vn has no robots.txt (404: no
restriction, RFC 9309) and no bot wall (checked 06/11/2026). SJC's own price service sits behind a Cloudflare bot check and PNJ's
needs a token, so neither is used. Gold of any brand is valued at the kind the owner picks, and the page names the shop.

Ngọc Thịnh's table (ngocthinh-jewelry.vn home page, robots.txt open to it, checked 29/12/2026) joins the same kinds under names that
begin with "Ngọc Thịnh: ", each with that page's own time, kept in data/gold-price-ngoc-thinh.json: the two are read apart, so one
shop's page failing leaves the other's prices alone.

The table is read from HTML: the unit in its header must still be per chỉ, or nothing is stored. Silver rows are left out. Kept in
data/gold-price.json (public data only); a failed, empty or changed page keeps what was stored."""

import json
import os
import re
from datetime import datetime
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

URL = "https://phuquygroup.vn/"
NT_URL, NT_NAME, NT_FILE = "https://ngocthinh-jewelry.vn/", "Ngọc Thịnh", "gold-price-ngoc-thinh.json"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
UNIT = "(VNĐ/Chỉ)"
_WHEN = re.compile(r"cập nhật lần cuối lúc\s+(\d{1,2}:\d{2}\s+\d{1,2}/\d{1,2}/\d{4})")


class GoldPriceStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "gold-price.json"

    def read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def save(self, payload: dict) -> None:
        _write(self.path, payload)


def gold_prices(data_dir: Path | None) -> dict:
    """{source, unit: "chỉ", as_of, kinds: {name: {buy, sell}}} in đồng per chỉ (sell may be None); empty before the first sync.
    A Ngọc Thịnh kind also has its own as_of, since the top one is the time of Phú Quý's table."""
    if data_dir is None:
        return {}
    out = GoldPriceStore(data_dir).read()
    path = Path(data_dir) / NT_FILE
    other = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if not other:
        return out
    return {**out, "kinds": {**(out.get("kinds") or {}), **{k: {**p, "as_of": other["as_of"]} for k, p in other["kinds"].items()}}}


def shop_of(kind: str) -> str:
    """The shop whose table a kind is in."""
    return NT_NAME if kind.startswith(f"{NT_NAME}: ") else "Phú Quý"


class _Table(HTMLParser):
    """Rows of the price list: [name, buy, sell?] from the tbody cells; the header text, for its unit."""

    def __init__(self):
        super().__init__()
        self.rows, self.header, self._row, self._cell, self._in = [], [], None, None, None

    def handle_starttag(self, tag, attrs):
        if tag in ("thead", "tbody"):
            self._in = tag
        elif tag == "tr" and self._in == "tbody":
            self._row = []
        elif tag == "td" and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag == "td" and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None
        elif tag in ("thead", "tbody"):
            self._in = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)
        elif self._in == "thead":
            self.header.append(data.strip())


def _dong(text: str) -> str | None:
    digits = text.replace(",", "").replace(".", "").strip()
    return digits if digits.isdigit() and int(digits) > 0 else None


def _parse(page: str) -> tuple[dict, str] | str:
    """(kinds, as_of) or the reason nothing can be stored."""
    when = _WHEN.search(page)
    table = _Table()
    table.feed(page)
    if not when or not table.rows:
        return "empty"
    if table.header.count(UNIT) < 2:
        return "unit"
    kinds = {}
    for row in table.rows:
        if len(row) < 2 or "bạc" in row[0].lower() or not (buy := _dong(row[1])):
            continue
        kinds[row[0]] = {"buy": buy, "sell": _dong(row[2]) if len(row) > 2 else None}
    if not kinds:
        return "empty"
    return kinds, datetime.strptime(" ".join(when.group(1).split()), "%H:%M %d/%m/%Y").replace(tzinfo=VN).isoformat()


_NT_CELL = re.compile(r'class="stylecus(?: stylecusheader)? headerindex([123])">(.*?)</div>', re.S)
_NT_UNIT = re.compile(r"ĐƠN VỊ TÍNH\s*</b>\s*VNĐ/CHỈ\s*<")
_NT_WHEN = re.compile(r"CẬP NHẬT LÚC\s*</b>\s*(\d{1,2}:\d{2}\s+\d{1,2}/\d{1,2}/\d{4})")


def _parse_ngoc_thinh(page: str) -> tuple[dict, str] | str:
    """(kinds, as_of) or the reason nothing can be stored. The page prints the same table twice; the first one is kept."""
    cells = [(int(i), " ".join(unescape(re.sub(r"<[^>]+>", " ", t)).split())) for i, t in _NT_CELL.findall(page)]
    rows = [[t for _, t in cells[i:i + 3]] for i in range(len(cells) - 2) if [n for n, _ in cells[i:i + 3]] == [1, 2, 3]]
    when = _NT_WHEN.search(page)
    if not rows or not when:
        return "empty"
    if rows[0] != ["Loại vàng", "Mua vào", "Bán ra"]:
        return "columns"
    if not _NT_UNIT.search(page):
        return "unit"
    kinds = {}
    for name, buy, sell in rows:
        if "bạc" not in name.lower() and (paid := _dong(buy)):
            kinds.setdefault(f"{NT_NAME}: {name}", {"buy": paid, "sell": _dong(sell)})
    if not kinds:
        return "empty"
    return kinds, datetime.strptime(" ".join(when.group(1).split()), "%H:%M %d/%m/%Y").replace(tzinfo=VN).isoformat()


HISTORY_FILE, SELL_HISTORY_FILE = "gold-price-history.json", "gold-price-sell-history.json"


def gold_history(data_dir: Path | None) -> dict[str, dict[str, str]]:
    """{kind: {day: buying price per chỉ}}: the last price seen each day, kept from 11/2026 for the month waterfall."""
    return _history(data_dir, HISTORY_FILE)


def gold_sell_history(data_dir: Path | None) -> dict[str, dict[str, str]]:
    """The same for the selling price, kept from 29/12/2026; a kind the shop does not sell is not in it."""
    return _history(data_dir, SELL_HISTORY_FILE)


def _history(data_dir: Path | None, name: str) -> dict[str, dict[str, str]]:
    path = Path(data_dir) / name if data_dir is not None else None
    return json.loads(path.read_text(encoding="utf-8")) if path is not None and path.is_file() else {}


def _write(path: Path, payload: dict, **how) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, **how), encoding="utf-8")
    os.replace(tmp, path)


def _keep_day(data_dir: Path, kinds: dict, day: str) -> None:
    for name, side in ((HISTORY_FILE, "buy"), (SELL_HISTORY_FILE, "sell")):
        history = _history(data_dir, name)
        for kind, price in kinds.items():
            if price[side]:
                history.setdefault(kind, {})[day] = price[side]
        _write(data_dir / name, history, sort_keys=True)


def gold_price_sync(store: GoldPriceStore, *, get: Callable[[str], str], now: datetime) -> dict:
    try:
        parsed = _parse(get(URL))
    except Exception as exc:  # the site is down or changed: keep the stored prices
        return {"status": "error", "reason": type(exc).__name__}
    if isinstance(parsed, str):
        return {"status": "error", "reason": parsed}
    kinds, as_of = parsed
    store.save({"source": "Phú Quý", "unit": "chỉ", "url": URL, "fetched_at": now.isoformat(), "as_of": as_of, "kinds": kinds})
    _keep_day(store.path.parent, kinds, as_of[:10])
    return {"status": "ok", "kinds": len(kinds)}


def ngoc_thinh_sync(data_dir: Path, *, get: Callable[[str], str], now: datetime) -> dict:
    try:
        parsed = _parse_ngoc_thinh(get(NT_URL))
    except Exception as exc:  # the site is down or changed: keep the stored prices
        return {"status": "error", "reason": type(exc).__name__}
    if isinstance(parsed, str):
        return {"status": "error", "reason": parsed}
    kinds, as_of = parsed
    _write(Path(data_dir) / NT_FILE, {"source": NT_NAME, "unit": "chỉ", "url": NT_URL, "fetched_at": now.isoformat(), "as_of": as_of, "kinds": kinds})
    _keep_day(Path(data_dir), kinds, as_of[:10])
    return {"status": "ok", "kinds": len(kinds)}
