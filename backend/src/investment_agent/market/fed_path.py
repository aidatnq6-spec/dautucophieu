"""Lộ trình Fed dự kiến (spec 2026-12-11): the FOMC's Summary of Economic Projections from FRED's public CSV (robots.txt allows
graph/fredgraph.csv, Crawl-delay 1), the earlier rounds from ALFRED's copy of the same series (graph/alfredgraph.csv, Crawl-delay 2),
and the Fed's current target range. Kept in data/macro/fed-path.json: the last four rounds, the latest read again each day, an older
one read once. A round whose yearly series do not start at its own year is not taken (FRED not yet moved to it); a failing series
keeps what was saved. Nothing is worked out but the plain count of 0.25-point moves from today's range to a year's median."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Callable

from investment_agent.market.leading import FRED_CSV

FILE = ("macro", "fed-path.json")
ALFRED_CSV = "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={series}&vintage_date={vintage}"
SOURCE = "https://fred.stlouisfed.org/release/tables?rid=326"
KEEP = 4
LONGER_RUN = "FEDTARMDLR"  # its dates are the rounds' own dates
YEARLY = {"median": "FEDTARMD", "low": "FEDTARRL", "high": "FEDTARRH", "gdp": "GDPC1MD", "pce": "PCECTPIMD", "core_pce": "JCXFEMD",
          "unemployment": "UNRATEMD"}
TARGET = {"lower": "DFEDTARL", "upper": "DFEDTARU"}
FRED_DELAY, ALFRED_DELAY = 1, 2
USER_AGENT = "investment-agent/0.1 (personal use)"
STEP = Decimal("0.25")


def parse_csv(text: str) -> list[tuple[date, str]]:
    """FRED's and ALFRED's CSV, each figure as the source wrote it ("4.00" stays); a blank (".") is skipped."""
    points = []
    for line in text.strip().splitlines()[1:]:
        day, _, raw = line.partition(",")
        try:
            Decimal(raw.strip())
            points.append((date.fromisoformat(day.strip()), raw.strip()))
        except (ValueError, InvalidOperation):
            continue
    return points


def default_get(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=60, follow_redirects=True, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    return response.text


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


class _Failed(Exception):
    pass


def _round(day: str, longer_run: str, url: Callable[[str], str], get, sleep, delay: int) -> dict:
    """One round's yearly figures; _Failed names the series that failed, ValueError a round FRED has not moved to yet."""
    columns, failed = {}, []
    for key, series in YEARLY.items():
        sleep(delay)
        try:
            columns[key] = dict((d.year, v) for d, v in parse_csv(get(url(series))))
        except Exception:
            failed.append(series)
    if failed:
        raise _Failed(failed)
    years = sorted(columns["median"])
    if not years or years[0] != date.fromisoformat(day).year:
        raise ValueError("vintage_mismatch")
    return {"date": day, "longer_run": longer_run,
            "years": [{"year": y, **{k: columns[k].get(y) for k in YEARLY}} for y in years]}


def refresh_fed_path(data_dir: Path, *, get: Callable[[str], str] | None = None, today: date,
                     sleep: Callable[[float], None] = None) -> dict:
    import time

    from investment_agent.market.fred import with_fred
    get = get or with_fred(default_get)
    sleep = sleep or time.sleep
    path = Path(data_dir).joinpath(*FILE)
    saved = _read(path)
    first = not saved
    kept = {p["date"]: p for p in saved.get("projections", [])}
    errors: list[str] = []
    try:
        rounds = [(d.isoformat(), v) for d, v in parse_csv(get(FRED_CSV.format(series=LONGER_RUN)))][-KEEP:]
    except Exception:
        rounds = []
        errors.append(LONGER_RUN)
    for i, (day, longer) in enumerate(rounds):
        latest = i == len(rounds) - 1
        if not latest and day in kept:
            continue
        if latest:
            url = lambda s: FRED_CSV.format(series=s)  # noqa: E731
        else:
            before = (date.fromisoformat(rounds[i + 1][0]) - timedelta(days=1)).isoformat()
            url = lambda s, v=before: ALFRED_CSV.format(series=s, vintage=v)  # noqa: E731
        try:
            kept[day] = _round(day, longer, url, get, sleep, FRED_DELAY if latest else ALFRED_DELAY)
        except _Failed as failed:
            errors += failed.args[0]
        except ValueError as mismatch:
            errors.append(str(mismatch))
    target = saved.get("target")
    try:
        since = (today - timedelta(days=60)).isoformat()
        legs = {k: dict(parse_csv(get(FRED_CSV.format(series=s) + f"&cosd={since}"))) for k, s in TARGET.items()}
        both = sorted(set(legs["lower"]) & set(legs["upper"]))
        if both:
            target = {"date": both[-1].isoformat(), "lower": legs["lower"][both[-1]], "upper": legs["upper"][both[-1]]}
    except Exception:
        errors += list(TARGET.values())
    projections = sorted(kept.values(), key=lambda p: p["date"])[-KEEP:]
    told = (projections[-1]["date"] if projections else None) if first else saved.get("told")
    _write(path, {"updated_on": today.isoformat(), "source": SOURCE, "target": target, "projections": projections, "told": told,
                  "errors": errors})
    return {"status": "error" if errors else "ok", "projections": len(projections), "errors": errors}


def _steps(median: str | None, mid: Decimal | None) -> int | None:
    if median is None or mid is None:
        return None
    return int(((Decimal(median) - mid) / STEP).quantize(Decimal(1), ROUND_HALF_UP))


def fed_path_view(saved: dict, *, effr: list[tuple[date, str]]) -> dict:
    projections = saved.get("projections") or []
    if not projections:
        return {"status": "missing"}
    latest, previous = projections[-1], (projections[-2] if len(projections) > 1 else None)
    before = {y["year"]: y["median"] for y in previous["years"]} if previous else {}
    target = saved.get("target")
    mid = (Decimal(target["lower"]) + Decimal(target["upper"])) / 2 if target else None
    return {
        "date": latest["date"], "previous_date": previous["date"] if previous else None, "source": saved.get("source", SOURCE),
        "updated_on": saved.get("updated_on"),
        "target": {**target, "mid": format(mid.normalize(), "f")} if target else None,
        "effr": {"date": effr[-1][0].isoformat(), "value": effr[-1][1]} if effr else None,
        "years": [{**y, "previous": before.get(y["year"]), "steps": _steps(y["median"], mid)} for y in latest["years"]],
        "longer_run": {"median": latest["longer_run"], "previous": previous["longer_run"] if previous else None},
    }


def _pct(value: str | None) -> str:
    return "không có" if value is None else f"{value.replace('.', ',')}%"


def remind_fed_path(data_dir: Path, *, send: Callable[[str], bool]) -> dict:
    """One Telegram note a new round of projections; one not sent is tried again on the next run."""
    path = Path(data_dir).joinpath(*FILE)
    saved = _read(path)
    view = fed_path_view(saved, effr=[])
    if view.get("status") == "missing" or saved.get("told") == view["date"]:
        return {"sent": 0}
    day = view["date"]
    years = ", ".join(f"{y['year']} {_pct(y['median'])} (kỳ trước {_pct(y['previous'])})" for y in view["years"])
    lr = view["longer_run"]
    text = (f"Fed công bố dự báo mới (kỳ {day[8:10]}/{day[5:7]}/{day[:4]}). Trung vị lãi suất cuối năm: {years}, "
            f"dài hạn {_pct(lr['median'])} (kỳ trước {_pct(lr['previous'])}).")
    if view["target"]:
        text += f" Biên độ hiện hành {view['target']['lower'].replace('.', ',')}–{view['target']['upper'].replace('.', ',')}%."
    text += " Nguồn: FRED (Summary of Economic Projections)."
    if not send(text):
        return {"sent": 0}
    _write(path, {**saved, "told": day})
    return {"sent": 1}
