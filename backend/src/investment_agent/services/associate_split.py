"""Lợi nhuận từ công ty liên kết on Mùa báo cáo: domain.associate_split for every watched ticker, from the stored statements. A ticker whose
statements say the scope of consolidation changed is marked: a company moved from subsidiary to associate moves its profit from one part to
the other. Public figures only; nothing personal is read."""

from decimal import Decimal
from pathlib import Path

from investment_agent.domain.associate_split import ORDER, associate_split
from investment_agent.market.financial_ratios import kind_of
from investment_agent.market.scope_changes import stored_scope_changes
from investment_agent.market.sectors import load_sectors
from investment_agent.market.statements import StatementStore
from investment_agent.market.watchlist import load_watchlist


def associate_board(data_dir: Path, span: str) -> dict:
    data_dir = Path(data_dir)
    sectors = load_sectors(data_dir)[0]
    general, financial = StatementStore(data_dir / "statements"), StatementStore(data_dir / "statements-financial")
    out = {"rows": [], "none": [], "no_line": [], "missing": []}
    for symbol in load_watchlist(data_dir).symbols:
        record = (financial if kind_of(sectors.get(symbol)) else general).read(symbol) or {}
        split = associate_split(record.get("quarters") or {}, span)
        if split["status"] != "ok":
            out[split["status"]].append(symbol)
            continue
        scope = [{"kind": c["loai"], "date": c["ngay"], "text": c["cau"]} for c in stored_scope_changes(data_dir, symbol)["changes"]]
        out["rows"].append({"symbol": symbol, "sector": sectors.get(symbol), **split, "scope": scope})
    out["rows"].sort(key=lambda r: (ORDER.index(r["reading"]), -abs(Decimal(r["change"]["associates"])), r["symbol"]))
    for k in ("none", "no_line", "missing"):
        out[k].sort()
    return out
