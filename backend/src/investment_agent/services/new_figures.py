"""Số vĩ mô mới (spec 2026-12-12): after each macro update, a monthly series whose newest period moved past the one last announced
gets one line in the Nhắc vĩ mô message: the new figure and the period before it, as stored. The periods are kept in
data/macro/_new_figures.json; the first run, and a series seen for the first time, only record. A back period filled in, a revised
figure or the owner's own entry is not announced. Public figures only."""

import json
import os
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from investment_agent.market.history_series import GEM_SERIES
from investment_agent.market.leading import INDICATORS_PATH, MacroStore, load_indicators, load_retired

STATE = "_new_figures.json"
MONTHLY_WITHOUT_PERIOD = ("us_cpi_yoy", "us_core_cpi_yoy")  # FRED's monthly CPI, configured without a period


def tracked_series(path: Path = INDICATORS_PATH) -> dict[str, tuple[str, str]]:
    """id → (label, unit) of every monthly series announced; daily ones and retired ones are left out."""
    retired = {r["id"] for r in load_retired(path)}
    out = {i["id"]: (i["label"], i.get("unit", "")) for i in load_indicators(path)
           if i.get("period") == "month" or i["id"] in MONTHLY_WITHOUT_PERIOD}
    out.update({key: (f"World Bank: {label}", "") for key, _, label in GEM_SERIES})
    return {k: v for k, v in out.items() if k not in retired}


def _num(v: str) -> str:
    text = f"{Decimal(v):,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return text.rstrip("0").rstrip(",")


def _with_unit(v: str, unit: str) -> str:
    return _num(v) + ("%" if unit == "%" else f" {unit}" if unit else "")


def _month(iso: str) -> str:
    return f"tháng {iso[5:7]}/{iso[:4]}"


def new_figures_note(data_dir: Path, *, today: date):
    """(the section or None, commit(sent)): commit records every series' newest period, except those whose line did not go out."""
    store = MacroStore(Path(data_dir))
    path = Path(data_dir) / "macro" / STATE
    previous = json.loads(path.read_text(encoding="utf-8"))["periods"] if path.is_file() else None
    periods, lines, announced = {}, [], set()
    for key, (label, unit) in tracked_series().items():
        obs = store.read(key)
        if not obs:
            continue
        newest = obs[-1]
        periods[key] = newest["date"]
        before = (previous or {}).get(key)
        if before is None or newest["date"] <= before or newest.get("entry") == "manual":
            continue
        prior = f" ({_month(obs[-2]['date'])}: {_with_unit(obs[-2]['value'], unit)})" if len(obs) > 1 else ""
        lines.append(f"- {label} {_month(newest['date'])}: {_with_unit(newest['value'], unit)}{prior}")
        announced.add(key)
    text = "SỐ VĨ MÔ MỚI\n" + "\n".join(lines) if lines else None

    def commit(sent: bool) -> dict:
        keep = {k: (previous[k] if k in announced and not sent and previous and k in previous else v) for k, v in periods.items()}
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"periods": keep, "on": today.isoformat(), "at": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
        os.replace(tmp, path)
        return {"new": len(lines), "sent": sent, "first_run": previous is None}
    return text, commit
