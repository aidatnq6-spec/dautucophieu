"""Beta of each watched ticker from VNDirect's public ratios API (latest value of code BETA), the whole watchlist in one
call per scheduler run, kept in data/beta.json for the CAPM hint. robots.txt of api-finfo.vndirect.com.vn allows all user
agents (use=reference). Rows for tickers not asked for, or without a numeric value, are dropped.
"""

import json
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

URL = "https://api-finfo.vndirect.com.vn/v4/ratios/latest?filter=ratioCode:BETA&where=code:{codes}&order=reportDate&fields=code,value,reportDate"


class BetaStore:
    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / "beta.json"

    def read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {"values": {}}

    def save(self, payload: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        os.replace(tmp, self.path)


CHUNK = 100  # codes per call
CAP_URL = URL.replace("ratioCode:BETA", "ratioCode:MARKETCAP")
PE_URL = URL.replace("ratioCode:BETA", "ratioCode:PRICE_TO_EARNINGS")  # P/E, P/B cùng ngành toàn sàn (owner, 16/12/2026)
PB_URL = URL.replace("ratioCode:BETA", "ratioCode:PRICE_TO_BOOK")


def _latest(get: Callable[[str], str], url: str, codes: list[str]) -> dict:
    out = {}
    for i in range(0, len(codes), CHUNK):
        wanted = set(codes[i:i + CHUNK])
        for row in json.loads(get(url.format(codes=",".join(codes[i:i + CHUNK])))).get("data") or []:
            code = str(row.get("code") or "").upper()
            try:
                value = Decimal(str(row.get("value")))
            except InvalidOperation:
                continue
            if code in wanted and value.is_finite():
                out[code] = (str(row["value"]), str(row.get("reportDate"))[:10])
    return out


def fetch_betas(store: BetaStore, symbols: list[str], *, get: Callable[[str], str], market: list[str] | None = None) -> dict:
    """Betas of the watched tickers and, for Beta theo ngành (owner, 16/12/2026), of every listed company with its market cap, P/E and
    P/B (P/E, P/B cùng ngành toàn sàn); `missing` lists only watched tickers."""
    watched = [s.upper() for s in symbols]
    codes = list(dict.fromkeys(watched + [s.upper() for s in market or []]))
    betas = _latest(get, URL, codes)
    caps = _latest(get, CAP_URL, codes)
    pe, pb = _latest(get, PE_URL, codes), _latest(get, PB_URL, codes)
    multiples = {c: {"pe": pe[c][0] if c in pe else None, "pb": pb[c][0] if c in pb else None, "date": max(x[c][1] for x in (pe, pb) if c in x)}
                 for c in sorted(set(pe) | set(pb))}
    store.save({"fetched_at": datetime.now(timezone.utc).isoformat(), "source": "vndirect:finfo",
                "values": {c: {"beta": v, "date": d} for c, (v, d) in betas.items()},
                "market_caps": {c: {"value": v, "date": d} for c, (v, d) in caps.items()}, "multiples": multiples})
    return {"status": "ok", "betas": len(betas), "missing": sorted(set(watched) - set(betas)), "market_caps": len(caps), "multiples": len(multiples)}
