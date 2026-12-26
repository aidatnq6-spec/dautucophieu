"""Giá trị khớp lệnh từng phiên của HOSE (Q of Kịch bản giải ngân P × Q; owner, 26/12/2026): VNDirect's vnmarket_prices, from 24/08/2017, one request a run into
data/index-turnover.json. A session read while still trading is replaced by the next reading."""

import json
from datetime import date
from pathlib import Path
from typing import Callable

from investment_agent.market.vn_gdp import _read, _write, default_get

URL = "https://api-finfo.vndirect.com.vn/v4/vnmarket_prices?sort=date&q=code:VNINDEX~date:gte:2013-01-01&size=9999&fields=code,date,nmValue"
FILE = "index-turnover.json"


def turnover(data_dir: Path) -> dict[date, float]:
    """Session → đồng, matched orders only."""
    return {date.fromisoformat(d): v for d, v in _read(Path(data_dir) / FILE, {"days": {}})["days"].items()}


def refresh_turnover(data_dir: Path, *, get: Callable[[str], str | dict] = default_get) -> dict:
    path = Path(data_dir) / FILE
    try:
        answer = get(URL)
        rows = (json.loads(answer) if isinstance(answer, str) else answer)["data"]
        read = {date.fromisoformat(r["date"][:10]).isoformat(): float(r["nmValue"]) for r in rows if r["code"] == "VNINDEX" and r.get("nmValue")}
        if not read:
            raise ValueError("empty")
    except Exception:
        return {"status": "error"}
    _write(path, {"source": URL, "days": dict(sorted({**_read(path, {"days": {}})["days"], **read}.items()))})
    return {"status": "ok", "days": len(read)}
