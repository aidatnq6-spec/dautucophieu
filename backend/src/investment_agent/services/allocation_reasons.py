"""Đổi tỷ trọng phải kèm lý do vĩ mô: the record `settings/allocation_reasons`, the macro figures of a day, and the lines of Cần để ý. Personal data; never sent
to a model."""

from datetime import date
from pathlib import Path

from investment_agent.domain.allocation_reasons import PHASES, reason_states
from investment_agent.services.forecast_book import metric_name, points_of
from investment_agent.services.records import read_version

RECORD = ("settings", "allocation_reasons")
KIND = "allocation_review"
FIGURES = ("M:deposit_12m", "M:vn10y", "M:vn_cpi_yoy", "M:vn_pmi", "M:usd_vnd_vcb", "M:fed_effr", "M:us10y", "VNINDEX", "VNINDEX_PE")


def read_reasons(repo, owner) -> tuple[list[dict], int]:
    record = read_version(repo, owner, *RECORD, None)
    return (list(record.payload.get("entries", [])), record.version) if record else ([], 0)


def _quarter(data_dir: Path) -> dict | None:
    from investment_agent.domain.macro_shock import shocks
    from investment_agent.market.quarterly import QuarterStore
    return shocks([], QuarterStore(data_dir).quarters())["hien_tai"]


def figures_now(data_dir: Path) -> tuple[list[dict], list[str]]:
    """([{id, label, unit, date, value}], the names of those the store does not have). GDP and CPI of the latest quarter carry the quarter as their date."""
    out, missing = [], []
    quarter = _quarter(data_dir)
    for key, label in (("gdp", "GDP quý so cùng kỳ"), ("cpi", "CPI quý so cùng kỳ")):
        if quarter and quarter[key] is not None:
            out.append({"id": f"Q:{key}", "label": label, "unit": "%", "date": quarter["ten"], "value": str(quarter[key])})
        else:
            missing.append(label)
    for metric in FIGURES:
        points, name = points_of(data_dir, metric), metric_name(metric)
        if points:
            out.append({"id": metric, **name, "date": points[-1][0].isoformat(), "value": format(points[-1][1], "f")})
        else:
            missing.append(name["label"])
    return out, missing


def reasons_view(entries: list[dict], *, data_dir: Path, today: date) -> list[dict]:
    """Newest first, each figure beside today's."""
    if not entries:
        return []
    latest = {f["id"]: {"date": f["date"], "value": f["value"]} for f in figures_now(data_dir)[0]}
    rows = [{**e, "status": s["status"], "due_on": s["due_on"], "figures": [{**f, "now": latest.get(f["id"])} for f in e["figures"]]}
            for e, s in zip(entries, reason_states(entries, today=today))]
    return rows[::-1]


def due_lines(repo, owner, *, today: date) -> list[str]:
    entries, _ = read_reasons(repo, owner)
    out = []
    for e, s in zip(entries, reason_states(entries, today=today)):
        if s["status"] == "due":
            phases = ", ".join(PHASES[c["phase"]] for c in e["changes"])
            out.append(f"Tỷ trọng mục tiêu ({phases}) đặt ngày {date.fromisoformat(e['on']):%d/%m/%Y}: xem lại lý do vĩ mô còn đúng không.")
    return out
