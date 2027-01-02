"""Nhóm dầu khí khi dầu biến động mạnh: Brent (FRED) against HOSE's stored closes, worked out once a month into data/oil-shocks.json
(spec 2027-01-02-nhac-chien-su-design.md, bước 4). Only the result is kept; a failed read leaves the earlier one."""

import csv
import io
import json
import os
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from investment_agent.domain.oil_shocks import oil_shocks
from investment_agent.market.sector_closes import read_sector_closes
from investment_agent.market.series import SeriesStore

FILE, VERSION = "oil-shocks.json", 1  # raise VERSION when the measure changes: the next morning works it out again
FROM = date(2012, 1, 1)  # the stored closes of the floor begin in 2012
URL = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU&cosd={FROM.isoformat()}"


def read_oil_shocks(data_dir: Path) -> dict | None:
    path = Path(data_dir) / FILE
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except ValueError:
        return None


def _brent(text: str) -> list[tuple[date, float]]:
    rows = list(csv.reader(io.StringIO(text)))[1:]
    out = [(date.fromisoformat(r[0]), float(r[1])) for r in rows if len(r) == 2 and r[1] not in ("", ".")]
    if not out:
        raise ValueError("no_observations")
    return out


def sync_oil_shocks(data_dir: Path, *, get: Callable[[str], str], now: datetime) -> dict:
    data_dir, month = Path(data_dir), now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m")
    kept = read_oil_shocks(data_dir) or {}
    if (kept.get("month"), kept.get("version")) == (month, VERSION):
        return {"status": "kept", "month": month}
    sessions = [t.date() for t, _ in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d") if t.date() >= FROM]
    if not sessions:
        return {"status": "error", "reason": "no_index"}
    try:
        oil = _brent(get(URL))
    except Exception as exc:  # noqa: BLE001 - the earlier month's result stays on the page with its dates
        return {"status": "error", "reason": type(exc).__name__}
    out = {"month": month, "version": VERSION, "to": min(oil[-1][0], sessions[-1]).isoformat(), **oil_shocks(oil, *read_sector_closes(data_dir), sessions)}
    path = data_dir / FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok", "month": month, "up": out["up"]["shocks"], "down": out["down"]["shocks"]}
