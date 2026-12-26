"""Danh mục mẫu (My Portfolio buổi 5): stored prices and the owner's books behind domain/model_portfolios. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.model_portfolios import SAMPLES, Basket, against_own, track
from investment_agent.domain.portfolio_links import moves, snapshot
from investment_agent.market.beta import BetaStore
from investment_agent.market.sector_closes import read_sectors
from investment_agent.services.index_zones import index_closes
from investment_agent.services.portfolio_links import read_closes
from investment_agent.services.portfolio_process import read_ledger
from investment_agent.services.records import read_version

RECORD = ("settings", "model_portfolios")


def read_baskets(repo, owner) -> tuple[list[Basket], int]:
    record = read_version(repo, owner, *RECORD, None)
    return ([Basket.model_validate(b) for b in record.payload.get("baskets", [])], record.version) if record else ([], 0)


def baskets_view(repo, owner, *, data_dir: Path, today: date) -> dict:
    own, version = read_baskets(repo, owner)
    _, series, _ = read_ledger(lambda key: read_version(repo, owner, *key, None), data_dir, today=today)
    index = {d.isoformat(): v for d, v in index_closes(data_dir).items()}
    closes = read_closes(data_dir, sorted({p.symbol for b in (*SAMPLES, *own) for p in b.picks}))
    sectors, betas = read_sectors(data_dir), {s: b["beta"] for s, b in BetaStore(data_dir).read().get("values", {}).items() if b.get("beta")}
    rows = []
    for basket, sample in [(b, True) for b in SAMPLES] + [(b, False) for b in own]:
        line = track(basket, closes, index)
        look = None
        if not line["reason"]:
            weights = {s: Decimal(w) for s, w in line["weights"].items()}
            s = snapshot(weights, moves({x: closes[x] for x in weights}, index), sectors=sectors, betas=betas)
            look = {"beta": s["beta"]["portfolio"], "level": s["beta"]["level"], "volatility": s["volatility"]["portfolio"] if s["volatility"] else None, "twins": sum(p["twin"] for p in s["pairs"]), "pairs": len(s["pairs"])}
        rows.append({"basket": basket.model_dump(mode="json"), "sample": sample, "track": {k: v for k, v in line.items() if k not in ("line", "weights")}, "own": against_own(line, series, index), "now": look})
    return {"version": version, "rows": rows}
