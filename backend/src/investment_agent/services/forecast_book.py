"""Sổ dự báo: the figures a forecast can be settled by (stored public data) and the owner's book read against them. The forecasts themselves are the
owner's (`settings/forecasts`): never sent to a model, not in the public MCP."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.forecast_book import Forecast, scoreboard, settle
from investment_agent.market.leading import MacroStore, load_indicators
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore

RECORD = ("settings", "forecasts")
INDEX = {"VNINDEX": ("trend-sources", "VNINDEX-1d", "VN-Index", "điểm"), "VNINDEX_PE": ("index-valuation", "VNINDEX-pe-1d", "P/E của VN-Index", "lần"),
         "VNINDEX_PB": ("index-valuation", "VNINDEX-pb-1d", "P/B của VN-Index", "lần")}


def points_of(data_dir: Path, metric: str) -> list[tuple[date, Decimal]]:
    data_dir = Path(data_dir)
    if metric in INDEX:
        folder, key, _, _ = INDEX[metric]
        return [(t.date(), Decimal(str(v))) for t, v in SeriesStore(data_dir / folder).read(key) if v]
    kind, name = metric.split(":", 1)
    if kind == "S":
        return [(date.fromisoformat(d), Decimal(c)) for d, c in (PriceHistoryStore(data_dir).read(name) or {}).get("closes", [])]
    return [(date.fromisoformat(o["date"]), Decimal(o["value"])) for o in MacroStore(data_dir).read(name)]


def metrics(data_dir: Path) -> list[dict]:
    """What can be chosen today: VN-Index, its P/E and P/B, and every macro series with figures stored. A ticker is typed instead."""
    store = MacroStore(Path(data_dir))
    out = [{"id": k, "label": label, "unit": unit} for k, (_, _, label, unit) in INDEX.items()]
    out += [{"id": f"M:{i['id']}", "label": i["label"], "unit": i.get("unit") or ""} for i in load_indicators() if store.read(i["id"])]
    for m in out:
        points = points_of(data_dir, m["id"])
        m["latest"] = {"date": points[-1][0].isoformat(), "value": format(points[-1][1], "f")} if points else None
    return [m for m in out if m["latest"]]


def _named(metric: str) -> dict:
    if metric in INDEX:
        return {"label": INDEX[metric][2], "unit": INDEX[metric][3]}
    kind, name = metric.split(":", 1)
    if kind == "S":
        return {"label": f"Giá {name}", "unit": "nghìn đồng"}
    found = next((i for i in load_indicators() if i["id"] == name), None)
    return {"label": found["label"], "unit": found.get("unit") or ""} if found else {"label": name, "unit": ""}


def book_view(data_dir: Path, entries: list[dict]) -> dict:
    read: dict[str, list] = {}
    rows = []
    for e in entries:
        f = Forecast.model_validate(e["forecast"])
        if f.metric not in read:
            read[f.metric] = points_of(data_dir, f.metric)
        rows.append({"id": e["id"], "entered_on": e["entered_on"], **f.model_dump(mode="json"), "metric_name": _named(f.metric), "result": settle(f, read[f.metric])})
    rows.sort(key=lambda r: (r["result"]["status"] in ("right", "wrong"), r["due"], r["id"]))
    return {"forecasts": rows, "people": scoreboard([(r["who"], r["result"]["status"]) for r in rows]), "metrics": metrics(data_dir)}
