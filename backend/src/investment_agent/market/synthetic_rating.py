"""Xếp hạng tín nhiệm tổng hợp (Synthetic Rating, CGBA buổi 6 phần 2, owner 19/12/2026): Aswath Damodaran's table linking the
interest coverage ratio (EBIT ÷ interest expense) to a rating and a default spread, for large non-financial firms (ratings.html,
NYU Stern, free; robots.txt allows it). Read with the ERP at most once a week; a page without the table keeps the stored one.
"""

import html as html_lib
import json
import os
import re
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

URL = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ratings.html"
MAX_AGE = timedelta(days=7)


class RatingStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "synthetic-rating.json"

    def read(self) -> dict | None:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else None

    def save(self, payload: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)


def _num(text: str) -> Decimal | None:
    try:
        d = Decimal(text)
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def parse_rating_table(page: str) -> dict | None:
    """The large non-financial firms' rows (the first four cells of each row), lowest rating first, spreads as ratio strings."""
    page = re.sub(r"(?is)<style.*?</style>", "", page)
    rows = []
    for tr in re.findall(r"(?is)<tr.*?</tr>", page):
        cells = [" ".join(html_lib.unescape(re.sub(r"<[^>]*>", "", c)).split()) for c in re.findall(r"(?is)<td.*?</td>", tr)]
        cells = [c for c in cells if c]
        if len(cells) < 4 or not cells[3].endswith("%"):
            continue
        low, high, spread = _num(cells[0]), _num(cells[1]), _num(cells[3].rstrip("%").strip())
        if low is None or high is None or spread is None:
            continue
        rows.append({"tu": cells[0], "den": cells[1], "hang": cells[2], "spread": format((spread / 100).normalize(), "f")})
    if not rows:
        return None
    rows.sort(key=lambda r: Decimal(r["tu"]))
    found = re.search(r"Data used is as of ([A-Za-z]+ \d{4})", html_lib.unescape(re.sub(r"<[^>]*>", " ", page)))
    return {"ngay_so_lieu": found.group(1) if found else None, "bang": rows}


def lookup(rows: list[dict], coverage) -> dict:
    """The row whose lower bound the ratio reaches (Damodaran's own lookup); below every bound, the lowest rating."""
    c = Decimal(str(coverage))
    hit = [r for r in rows if Decimal(r["tu"]) <= c]
    return hit[-1] if hit else rows[0]


def rating_sync(store: RatingStore, *, get: Callable[[str], tuple[bytes, str | None]], now: datetime, force: bool = False) -> dict:
    saved = store.read()
    if saved and not force and now - datetime.fromisoformat(saved["fetched_at"]) < MAX_AGE:
        return {"status": "fresh", "ngay_so_lieu": saved.get("ngay_so_lieu")}
    try:
        body, _ = get(URL)
        found = parse_rating_table(body.decode("utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001 - a failed read keeps the stored table
        return {"status": "error", "reason": type(exc).__name__}
    if found is None:
        return {"status": "error", "reason": "rating table not found"}
    store.save({**found, "fetched_at": now.isoformat(), "source": URL})
    return {"status": "ok", "ngay_so_lieu": found["ngay_so_lieu"], "rows": len(found["bang"])}
