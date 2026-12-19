"""Tăng trưởng GDP Việt Nam (spec 2026-12-11): each year's real GDP growth from the World Bank's public API (indicator
NY.GDP.MKTP.KD.ZG; api.worldbank.org has no robots.txt, it answers 404), read once a day into data/macro/vn-gdp.json, kept as the
source gives it; a blank year is left out, never filled. The API has no forecasts: those the owner types, each with its source, into
data/macro/vn-gdp-forecasts.json. A forecast is only ranked against the years the source gives."""

from __future__ import annotations

import json
import os
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

FILE = ("macro", "vn-gdp.json")
FORECASTS = ("macro", "vn-gdp-forecasts.json")
URL = "https://api.worldbank.org/v2/country/VNM/indicator/NY.GDP.MKTP.KD.ZG?format=json&per_page=100"
SOURCE = "https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=VN"
SINCE = 1996  # the article's "30 years": the years from 1996
RECENT = 10
INDICATORS = {"gdp": "Tăng trưởng GDP", "gdp_target": "Chỉ tiêu GDP", "cpi": "Lạm phát CPI bình quân",
              "cpi_target": "Chỉ tiêu lạm phát"}  # chỉ tiêu: MAI buổi 1 (19/12/2026)
GDP_KINDS = ("gdp", "gdp_target")
MAX_FORECASTS = 60
USER_AGENT = "investment-agent/0.1 (personal use)"
_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
_URL = re.compile(r"^https?://\S{1,490}$")


def default_get(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=60, follow_redirects=False, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    return response.text


def _read(path: Path, empty: dict) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else empty


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def parse_world_bank(text: str) -> tuple[str | None, list[dict]]:
    head, rows = json.loads(text)
    years = sorted(({"year": int(r["date"]), "value": str(r["value"])} for r in rows or [] if r.get("value") is not None),
                   key=lambda y: y["year"])
    return head.get("lastupdated"), years


def refresh_vn_gdp(data_dir: Path, *, get: Callable[[str], str] = default_get, today: date) -> dict:
    path = Path(data_dir).joinpath(*FILE)
    saved = _read(path, {"years": []})
    try:
        updated, years = parse_world_bank(get(URL))
        if not years:
            raise ValueError("empty")
    except Exception:
        _write(path, {**saved, "updated_on": today.isoformat(), "errors": ["world_bank"]})
        return {"status": "error", "years": len(saved.get("years", []))}
    _write(path, {"updated_on": today.isoformat(), "lastupdated": updated, "source": SOURCE, "years": years, "errors": []})
    return {"status": "ok", "years": len(years)}


def _place(value: Decimal, actual: list[dict]) -> dict:
    """Where a figure stands among the years from 1996: its rank (1 = highest) among them and itself, and the latest year at least as
    high (None when none is)."""
    since = [y for y in actual if y["year"] >= SINCE]
    higher = [y for y in since if Decimal(y["value"]) > value]
    at_least = [y for y in actual if y["year"] >= SINCE and Decimal(y["value"]) >= value]
    last = max(at_least, key=lambda y: y["year"]) if at_least else None
    return {"rank": len(higher) + 1, "of": len(since) + 1, "highest_since": last,
            "first": actual[0]["year"] if actual else None}


def gdp_view(saved: dict, forecasts: list[dict], *, cpi_latest: tuple[str, str] | None) -> dict:
    actual = saved.get("years") or []
    since = [y for y in actual if y["year"] >= SINCE]
    latest = None
    if since:
        last = since[-1]
        before = [y for y in since if y is not last]
        place = _place(Decimal(last["value"]), before)
        latest = {**last, "rank": place["rank"], "of": len(since), "since": since[0]["year"]}
    out_forecasts = []
    for f in sorted(forecasts, key=lambda f: (f["indicator"] not in GDP_KINDS, f["year"], f["indicator"] != "gdp", f.get("published") or "")):
        row = dict(f)
        if f["indicator"] in GDP_KINDS:
            row.update(_place(Decimal(f["value"]), [y for y in actual if y["year"] < f["year"]]))
        out_forecasts.append(row)
    return {"latest": latest, "highest": max(since, key=lambda y: Decimal(y["value"])) if since else None, "recent": actual[-RECENT:],
            "forecasts": out_forecasts, "lastupdated": saved.get("lastupdated"), "updated_on": saved.get("updated_on"),
            "errors": saved.get("errors", []), "source": saved.get("source", SOURCE), "indicators": INDICATORS,
            "cpi_latest": {"date": cpi_latest[0], "value": cpi_latest[1]} if cpi_latest else None}


class ForecastError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def read_forecasts(data_dir: Path) -> dict:
    return _read(Path(data_dir).joinpath(*FORECASTS), {"version": 0, "forecasts": []})


def _clean(raw: dict) -> dict:
    name = str(raw.get("source_name") or "").strip()[:160]
    if not _ID.fullmatch(str(raw.get("id") or "")) or raw.get("indicator") not in INDICATORS or not name:
        raise ForecastError("invalid_forecast", "Mỗi dòng cần loại (dự báo hay chỉ tiêu GDP, CPI), năm, giá trị và tên nguồn.")
    try:
        year = int(raw.get("year"))
        value = Decimal(str(raw.get("value") or "").strip().replace(",", "."))
        published = date.fromisoformat(str(raw.get("published") or "")).isoformat()
    except (TypeError, ValueError, InvalidOperation):
        raise ForecastError("invalid_forecast", "Năm là số, giá trị là số (ví dụ 8,6), ngày công bố theo dạng YYYY-MM-DD.") from None
    if not 1990 <= year <= 2100 or not value.is_finite() or abs(value) > 100:
        raise ForecastError("invalid_forecast", "Năm từ 1990 đến 2100, giá trị từ −100 đến 100 (%).")
    url = str(raw.get("source_url") or "").strip() or None
    if url is not None and not _URL.fullmatch(url):
        raise ForecastError("invalid_url", "Link nguồn bắt đầu bằng http:// hoặc https://.")
    return {"id": raw["id"], "indicator": raw["indicator"], "year": year, "value": format(value.normalize(), "f"), "source_name": name,
            "source_url": url, "published": published}


def save_forecasts(data_dir: Path, raw: list[dict], *, expected_version: int) -> dict:
    if len(raw) > MAX_FORECASTS:
        raise ForecastError("too_many", f"Tối đa {MAX_FORECASTS} dự báo.")
    current = read_forecasts(data_dir)
    if current["version"] != expected_version:
        raise ForecastError("version_conflict", "Danh sách vừa đổi ở nơi khác; tải lại trang rồi thử lại.")
    saved = {"version": current["version"] + 1, "forecasts": [_clean(f) for f in raw]}
    _write(Path(data_dir).joinpath(*FORECASTS), saved)
    return saved
