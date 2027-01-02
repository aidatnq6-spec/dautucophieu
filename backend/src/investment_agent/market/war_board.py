"""Chiến sự on Vĩ mô (spec 2027-01-02-nhac-chien-su-design.md, bước 2): the headlines war-news sorted, kept in data/war-news.json, beside oil,
gold, Bitcoin, USD/VND and DXY against their last figure before 01/01/2027. A missing figure or a day with nothing newer says so."""

import json
import os
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from investment_agent.brief.news import VN
from investment_agent.market.leading import MacroStore
from investment_agent.market.macro_board import STATS, _dec, _s
from investment_agent.market.oil_shocks import read_oil_shocks
from investment_agent.market.series import SeriesStore
from investment_agent.market.war_news import KINDS

LOG = "war-news.json"
KEEP, TOGETHER, LATE = timedelta(days=90), timedelta(hours=6), timedelta(minutes=30)
BASE_FROM, BASE_TO = date(2026, 12, 25), date(2026, 12, 31)
# id, label, unit, macro series, trend-sources series, Coinbase product for a live price
PRICES = (("brent", "Dầu Brent", "USD/thùng", "brent", None, None), ("wti", "Dầu WTI", "USD/thùng", "wti", None, None),
          ("gold", "Vàng thế giới", "USD/oz", None, "GOLD-1d", "PAXG-USD"), ("bitcoin", "Bitcoin", "USD", None, "BTC-1d", "BTC-USD"),
          ("usd_vnd", "USD/VND (Vietcombank)", "đồng", "usd_vnd_vcb", None, None), ("dxy", "DXY", "điểm", "dxy", None, None))


_live: dict[str, tuple] = {}  # url -> (when, answer): Coinbase is asked at most once a minute by each process


def fetch_live(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=10, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
    response.raise_for_status()
    return response.text


def live_get(now: datetime) -> Callable[[str], str]:
    def get(url: str) -> str:
        hit = _live.get(url)
        if not hit or not timedelta(0) <= now - hit[0] < timedelta(minutes=1):
            hit = _live[url] = (now, fetch_live(url))
        return hit[1]
    return get


def _read(data_dir: Path) -> dict:
    path = Path(data_dir) / LOG
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"read_at": None, "unread": [], "items": []}


def keep_headlines(data_dir: Path, items: list[dict], unread: list[str], *, now: datetime) -> None:
    """Adds the headlines that have a kind; one link once, as first read. read_at moves only when a paper answered."""
    from investment_agent.market.war_news import FEEDS
    log = _read(data_dir)
    kept = {i["url"]: i for i in log["items"]}
    for i in items:
        if i["kinds"]:
            kept.setdefault(i["url"], {k: i[k] for k in ("title", "url", "source", "published", "kinds")})
    rows = sorted((i for i in kept.values() if datetime.fromisoformat(i["published"]) >= now - KEEP), key=lambda i: datetime.fromisoformat(i["published"]))
    out = {"read_at": now.isoformat() if len(unread) < len(FEEDS) else log["read_at"], "unread": unread, "items": rows}
    path = Path(data_dir) / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _headlines(items: list[dict]) -> list[dict]:
    timed = [(datetime.fromisoformat(i["published"]), i) for i in items]

    def papers(at: datetime, kind: str) -> int:
        return len({i["source"] for t, i in timed if kind in i["kinds"] and abs(t - at) <= TOGETHER})
    return [{**{k: i[k] for k in ("title", "url", "source", "published")}, "kinds": [{"label": KINDS[k], "papers": papers(at, k)} for k in KINDS if k in i["kinds"]]}
            for at, i in sorted(timed, key=lambda r: r[0], reverse=True)]


def recent_headlines(data_dir: Path, *, since: datetime, until: datetime, limit: int) -> list[dict]:
    """The newest headlines at least two papers carried, one for each kind of event, between two times."""
    out, kinds = [], set()
    for h in _headlines(_read(data_dir)["items"]):
        told = {k["label"] for k in h["kinds"] if k["papers"] > 1}
        if since <= datetime.fromisoformat(h["published"]) <= until and told - kinds:
            kinds |= told
            out.append(h)
    return out[:limit]


def _price(data_dir: Path, spec: tuple, *, get: Callable[[str], str], now: datetime) -> dict:
    key, label, unit, macro, trend, product = spec
    points = [(o["date"], o["value"]) for o in MacroStore(data_dir).read(macro)] if macro else SeriesStore(data_dir / "trend-sources").points(trend)
    days = sorted((date.fromisoformat(t[:10]), d) for t, v in points if (d := _dec(v)) is not None)
    base = next(((t, v) for t, v in reversed(days) if t <= BASE_TO), None)
    base = base if base and base[0] >= BASE_FROM and base[1] > 0 else None
    value, at, live = (days[-1][1], days[-1][0].isoformat(), False) if days else (None, None, False)
    if product:
        try:
            last = _dec(json.loads(get(STATS.format(product=product))).get("last"))
            if last is not None and last > 0:
                value, at, live = last, now.isoformat(), True
        except Exception:  # noqa: BLE001 - the stored day stands in, shown with its date
            pass
    reason = ("Chưa có số trong kho" if value is None else "Thiếu số cuối năm 2026 để so" if base is None
              else None if live or days[-1][0] > BASE_TO else "Chưa có số mới sau 31/12/2026")
    change = None if reason else format(((value - base[1]) / base[1]).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f")
    return {"id": key, "label": label, "unit": unit, "before": {"date": base[0].isoformat(), "value": _s(base[1])} if base else None,
            "value": None if value is None else _s(value), "at": at, "live": live, "change_pct": change, "reason": reason}


def war_view(data_dir: Path, *, get: Callable[[str], str], now: datetime) -> dict:
    data_dir, now = Path(data_dir), now.astimezone(VN)
    log = _read(data_dir)
    return {"read_at": log["read_at"], "late": log["read_at"] is None or now - datetime.fromisoformat(log["read_at"]) > LATE, "unread": log["unread"],
            "prices": [_price(data_dir, p, get=get, now=now) for p in PRICES], "headlines": _headlines(log["items"]),
            "oil_group": read_oil_shocks(data_dir)}
