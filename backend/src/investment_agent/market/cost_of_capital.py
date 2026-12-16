"""Chi phí vốn của một mã (CGBA bài 3.2, owner 16/12/2026), from stored public data: Ke by CAPM, WACC on the quarterly statements, and
ROIC against WACC. Shared by the ticker page, Theo dõi and the public MCP; the equity risk premium is passed in (the owner's, else
Damodaran's, which `damodaran_erp` gives), so this module never reads personal data: the public MCP calls it too.
"""

from decimal import Decimal
from pathlib import Path

from investment_agent.market.beta import BetaStore
from investment_agent.market.erp import ErpStore
from investment_agent.market.general_ratios import GeneralRatioStore
from investment_agent.market.leading import MacroStore
from investment_agent.market.statements import StatementStore
from investment_agent.valuation.capm import capm
from investment_agent.valuation.wacc import value_spread, wacc


def damodaran_erp(data_dir: Path) -> str | None:
    """Damodaran's equity risk premium for Vietnam in percent ("8.13"), or None before the table is read."""
    stored = ErpStore(Path(data_dir)).read()
    return format((Decimal(stored["erp"]) * 100).normalize(), "f") if stored and stored.get("erp") else None


def cost_of_capital(data_dir: Path, symbol: str, *, rf, beta, ke) -> dict:
    """WACC and ROIC − WACC for a ticker whose Rf, beta and Ke are already known."""
    data_dir = Path(data_dir)
    w = wacc(quarters=(StatementStore(data_dir / "statements").read(symbol) or {}).get("quarters"), rf=rf, beta=beta, ke=ke)
    try:
        ratios = (GeneralRatioStore(data_dir).read(symbol) or {}).get("quarters")
    except ValueError:
        ratios = None
    return {"wacc": w, "roic_wacc": value_spread(w, ratios)}


def ticker_cost(data_dir: Path, symbol: str, *, erp: str | None) -> dict:
    """The same from the stores alone: Rf the latest 10-year bond yield, beta VNDirect's, Ke = Rf + β × ERP; with each input and its date."""
    data_dir = Path(data_dir)
    points = MacroStore(data_dir).read("vn10y")
    rf = points[-1]["value"] if points else None
    stored = (BetaStore(data_dir).read().get("values") or {}).get(symbol) or {}
    beta = stored.get("beta")
    return {"rf": {"gia_tri": rf, "ngay": points[-1]["date"]} if points else None,
            "beta": {"gia_tri": beta, "ngay": stored.get("date")} if beta else None, "erp": erp,
            **cost_of_capital(data_dir, symbol, rf=rf, beta=beta, ke=capm(rf=rf, beta=beta, erp=erp)["ke"])}
