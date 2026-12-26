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
from investment_agent.notifications.render import _num
from investment_agent.services.records import read_version

RECORD = ("settings", "forecasts")
A_NOTE = 10  # forecasts in one note; any more wait for the next run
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


def metric_name(metric: str) -> dict:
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
        rows.append({"id": e["id"], "entered_on": e["entered_on"], **f.model_dump(mode="json"), "metric_name": metric_name(f.metric), "result": settle(f, read[f.metric])})
    rows.sort(key=lambda r: (r["result"]["status"] in ("right", "wrong"), r["due"], r["id"]))
    return {"forecasts": rows, "people": scoreboard([(r["who"], r["result"]["status"]) for r in rows]), "metrics": metrics(data_dir)}


def _figure(value: str, unit: str) -> str:
    text = _num(value).rstrip("0").rstrip(",")
    return f"{text}{unit}" if unit.startswith("%") else f"{text} {unit}".strip()  # "4,6%/năm", "1.573 điểm"


def _line(row: dict) -> str:
    r, m = row["result"], row["metric_name"]
    day = lambda iso: date.fromisoformat(iso).strftime("%d/%m/%Y")  # noqa: E731
    head = {"right": "✅ Đúng", "wrong": "❌ Sai"}.get(r["status"], "⚪ Không chấm được")
    if r["status"] == "unknown":
        why = f"{m['label']}: kho không đủ số cho khoảng thời gian này"
    elif r["decided_by"] is None:
        why = f"{m['label']} không lần nào chạm {_figure(row['level'], m['unit'])} đến {day(row['due'])}"
    else:
        what = {"at": "", "touch": " đã chạm", "bottom": " thấp nhất", "top": " cao nhất"}[row["kind"]]
        why = f"{m['label']}{what} {_figure(r['decided_by']['value'], m['unit'])} ngày {day(r['decided_by']['date'])}"
    return f"{head}: {row['text']}\n   {row['who']}, dự báo ngày {day(row['made_on'])}. {why}."


def notify_settled(repo, owner, data_dir: Path, *, send, today: date, request_id: str) -> dict:
    """One note for the forecasts whose result has not been told yet: settled, or past their day with no figures to settle them. A result a revised
    figure turns over is told again. Marked only once sent, so a note that fails is tried again on the next run."""
    record = read_version(repo, owner, *RECORD, None)
    entries = list(record.payload.get("entries", [])) if record else []
    if not entries:
        return {"status": "ok", "due": 0, "sent": False}
    view = book_view(data_dir, entries)
    told = {e["id"]: (e.get("told") or {}).get("status") for e in entries}
    due = [r for r in view["forecasts"] if r["result"]["status"] != told[r["id"]]
           and (r["result"]["status"] in ("right", "wrong") or (r["result"]["status"] == "unknown" and r["due"] < today.isoformat()))][:A_NOTE]
    if not due:
        return {"status": "ok", "due": 0, "sent": False}
    names = {r["who"] for r in due}
    score = [f"{p['who']}: đúng {p['right']}/{p['right'] + p['wrong']} dự báo đã chấm" for p in view["people"] if p["who"] in names and p["right"] + p["wrong"]]
    if not send("\n".join(["🎯 Sổ dự báo có kết quả", *(_line(r) for r in due), *score])):
        return {"status": "ok", "due": len(due), "sent": False}
    now_told = {r["id"]: {"status": r["result"]["status"], "on": today.isoformat()} for r in due}
    repo.write(owner, *RECORD, {"entries": [{**e, "told": now_told[e["id"]]} if e["id"] in now_told else e for e in entries]}, expected_version=record.version, request_id=request_id)
    return {"status": "ok", "due": len(due), "sent": True}
