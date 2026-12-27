"""Báo cáo quý mới: a Telegram note when a watched ticker's latest quarter first appears in the stored statements — the
quarter's parent profit against the same quarter a year before, the report-quality level when there is one, and for a bank
its NPL against the previous quarter and a reminder that the quarterly CAR is still entered by hand.

Which quarter was announced for which ticker is kept in data/alerts/quarters.json (public figures only). The first run
records what is already there without sending, so a full refresh never floods the chat; a quarter is marked sent only after
the message went out.
"""

import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Callable

from investment_agent.market.financial_ratios import FinancialRatioStore
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.sectors import load_sectors
from investment_agent.market.watchlist import load_watchlist
from investment_agent.services.holdings_view import _bank_figures
from investment_agent.valuation.quality import _bn, _num, _pct, report_quality

LEVEL = {"strong": "mạnh", "medium": "trung bình", "weak": "yếu"}


def _state_path(data_dir: Path) -> Path:
    return Path(data_dir) / "alerts" / "quarters.json"


def _save_state(data_dir: Path, sent: dict[str, str]) -> None:
    path = _state_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(sorted(sent.items()))), encoding="utf-8")
    os.replace(tmp, path)


def _label(quarter: str) -> str:
    return f"Q{quarter[-1]}/{quarter[:4]}"


def _growth(change: Decimal) -> str:
    """As the page's growthText (apps/web/src/lib/growth.ts): a number of times, now over then, above 1.000%."""
    if change > 10:
        return f"gấp {_num(change + 1, 0)} lần"
    return f"{'+' if change >= 0 else ''}{_pct(change)}"


def _line(symbol: str, quarter: str, record: dict, sector: str | None, ratios: dict | None, bank: dict | None = None) -> str:
    quarters = record.get("quarters", {})
    now = quarters.get(quarter, {}).get("npat")
    before = quarters.get(f"{int(quarter[:4]) - 1}{quarter[4:]}", {}).get("npat")
    parts = [f"{symbol} · {_label(quarter)}: "]
    if now is None:
        parts[0] += "chưa có lợi nhuận quý"
    else:
        a = Decimal(now)
        if before and Decimal(before) > 0:
            change = a / Decimal(before) - 1
            parts[0] += f"LNST quý {_bn(a)} ({_growth(change)} so với cùng kỳ)"
        else:
            parts[0] += f"LNST quý {_bn(a)} (chưa có cùng kỳ năm trước)"
    if ratios and ratios.get("kind") == "bank":
        dates = sorted(ratios["quarters"])
        end = f"{quarter[:4]}-{int(quarter[-1]) * 3:02d}-"
        current = next((d for d in dates if d.startswith(end)), None)
        if current and (npl := ratios["quarters"][current].get("BAD_LOANS_RATIO_AQ")):
            earlier = [d for d in dates if d < current]
            prev = ratios["quarters"][earlier[-1]].get("BAD_LOANS_RATIO_AQ") if earlier else None
            parts.append(f"NPL {_pct(Decimal(npl), 2)}" + (f" (quý trước {_pct(Decimal(prev), 2)})" if prev else ""))
    q = report_quality(record, sector, ratios, bank)  # with CASA and the group-2 share, as on Định giá
    if (f := q.get("f_score")) and f.get("level"):
        parts.append(f"{f.get('title') or 'F-Score'} {f['score']}/{f['evaluated']} ({LEVEL[f['level']]})")
    parts += _model_parts(record, sector, ratios, bank, q)
    text = " · ".join(parts)
    if sector == "Ngân hàng":
        text += f"\n  → nợ nhóm 2, CASA tự cập nhật; muốn có CAR quý thì nhập ở trang mã {symbol} (Số liệu ngân hàng)"
    return text


MODELS = (("m_score", "M-Score"), ("dechow_f", "F-Score Dechow"))  # Chất lượng báo cáo (owner, 12/12/2026)


def _model_parts(record: dict, sector: str | None, ratios: dict | None, bank: dict | None, q: dict) -> list[str]:
    """M-Score (Beneish) and F-Score (Dechow) when flagged in the latest year, or changed against the year before (computed again from the
    stored lines without the latest year, no state kept); a model quiet both years, or not evaluated, is left out."""
    annual = record.get("annual") or {}
    years = sorted(y for y, row in annual.items() if "profit" in row)
    if not years:
        return []
    before = report_quality({**record, "annual": {y: r for y, r in annual.items() if y != years[-1]}}, sector, ratios, bank) if len(years) > 1 else {}
    now_signs = {s["id"]: s for s in q.get("signs") or []}
    then_signs = {s["id"]: s for s in before.get("signs") or []}
    out = []
    for id_, name in MODELS:
        now, then = now_signs.get(id_) or {}, (then_signs.get(id_) or {}).get("flag")
        if now.get("flag") is None or (not now["flag"] and then is not True):
            continue
        state = "mới bật" if now["flag"] and then is False else "bật" if now["flag"] else "hết bật"
        score = f" {_num(Decimal(now['value']), 2)}" if now.get("value") is not None else ""  # M-Score: the latest year may not be scored
        out.append(f"{name}{score}: {state} năm {years[-1]}")
    return out


def render(lines: list[str]) -> str:
    return "Báo cáo quý mới\n" + "\n".join(f"• {ln}" for ln in lines) + "\nXem chi tiết ở Định giá và trang từng mã. Không phải khuyến nghị."


def quarter_alerts_run(data_dir: Path, *, send: Callable[[str], bool], repo=None, owner=None) -> dict:
    data_dir = Path(data_dir)
    store, ratio_store = FundamentalsStore(data_dir / "fundamentals"), FinancialRatioStore(data_dir / "financial-ratios")
    sectors = load_sectors(data_dir)[0]
    seen = {}
    for s in load_watchlist(data_dir).symbols:
        record = store.read(s)
        if record and (latest := record.get("latest_quarter_seen")):
            seen[s] = (latest["quarter"], record)
    path = _state_path(data_dir)
    if not path.is_file():
        _save_state(data_dir, {s: q for s, (q, _) in seen.items()})
        return {"baseline": True, "alerts": 0, "sent": False}
    sent = json.loads(path.read_text(encoding="utf-8"))
    pending = {s: (q, r) for s, (q, r) in seen.items() if sent.get(s) != q}
    if not pending:
        return {"baseline": False, "alerts": 0, "sent": False}
    bank = _bank_figures(repo, owner, data_dir, list(pending), sectors)
    lines = [_line(s, q, r, sectors.get(s), ratio_store.read(s), bank.get(s)) for s, (q, r) in sorted(pending.items())]
    delivered = bool(send(render(lines)))
    if delivered:
        _save_state(data_dir, {**sent, **{s: q for s, (q, _) in pending.items()}})
    return {"baseline": False, "alerts": len(pending), "sent": delivered}
