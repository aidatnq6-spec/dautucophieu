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
from investment_agent.valuation.wacc import reverse_dcf, value_spread, wacc


def damodaran_erp(data_dir: Path) -> str | None:
    """Damodaran's equity risk premium for Vietnam in percent ("8.13"), or None before the table is read."""
    stored = ErpStore(Path(data_dir)).read()
    return format((Decimal(stored["erp"]) * 100).normalize(), "f") if stored and stored.get("erp") else None


FINANCIAL_DCF = ("DCF ngược theo FCFF không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: vay và giữ tiền của khách là hoạt động "
                 "kinh doanh")


FINANCIAL_FCFE = ("DCF ngược theo FCFE không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: vay và giữ tiền của khách là hoạt động "
                  "kinh doanh")


FINANCIAL_OCS = ("Không áp dụng cho ngân hàng, bảo hiểm, chứng khoán: cấu trúc vốn của họ theo quy định an toàn vốn (như CAR), "
                 "không theo chi phí vốn")
FINANCIAL_KD = "Không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: chi phí nợ của họ không xếp hạng theo khả năng trả lãi"


def cost_of_capital(data_dir: Path, symbol: str, *, rf, beta, ke, growth=None, erp=None) -> dict:
    """WACC, ROIC − WACC and DCF ngược (on `growth`, the long-term growth, for its grid) for a ticker whose Rf, beta and Ke are known."""
    data_dir = Path(data_dir)
    record = StatementStore(data_dir / "statements").read(symbol) or {}
    cap = ((BetaStore(data_dir).read().get("market_caps") or {}).get(symbol) or {}).get("value")
    deposit = MacroStore(data_dir).read("deposit_12m")  # lãi suất nền: tiền gửi VND 12 tháng (CGBA buổi 5 mục 5.1, 18/12/2026)
    w = wacc(quarters=record.get("quarters"), rf=rf, beta=beta, ke=ke, market_cap=cap,  # E at market value (CGBA buổi 5)
             base_rate=deposit[-1]["value"] if deposit else None, base_date=deposit[-1]["date"] if deposit else None)
    dcf = reverse_dcf(years=record.get("years") or {}, quarters=record.get("quarters") or {}, wacc=w["wacc"], market_cap=cap, growth=growth)
    if dcf.get("reason") == "Chưa có WACC" and w.get("reason"):  # say why, as ROIC so với WACC does
        dcf = {**dcf, "reason": f"Chưa có WACC: {w['reason']}"}
    if not record and (data_dir / "statements-financial" / f"{symbol}.json").is_file():  # a bank, securities firm or insurer (16/12/2026)
        dcf = {**dcf, "reason": FINANCIAL_DCF}
    try:
        ratios = (GeneralRatioStore(data_dir).read(symbol) or {}).get("quarters")
    except ValueError:
        ratios = None
    # Kd tổng hợp (CGBA buổi 6 phần 2, owner 19/12/2026): Rf + Damodaran's country default spread + the coverage rating's spread
    from investment_agent.market.synthetic_rating import RatingStore
    from investment_agent.valuation.synthetic_kd import synthetic_kd
    kd = synthetic_kd(record.get("quarters"), rf=rf, country_spread=(ErpStore(data_dir).read() or {}).get("default_spread"),
                      table=RatingStore(data_dir).read(), kd_actual=w.get("kd_thuc_te"))
    # Cấu trúc vốn tối ưu (CGBA buổi 6 phần 2, owner 19/12/2026): the WACC curve over debt ratios 0–90% on the same Rf, beta and ERP
    from investment_agent.valuation.optimal_structure import optimal_structure
    erp_row = ErpStore(data_dir).read() or {}
    ocs = optimal_structure(quarters=record.get("quarters"), debt=w.get("no_vay"), market_cap=cap, beta=beta, rf=rf, erp=erp,
                            country_spread=erp_row.get("default_spread"), table=RatingStore(data_dir).read(), kd_actual=w.get("kd_thuc_te"))
    # DCF ngược theo FCFE (CGBA buổi 6 phần 2, owner 19/12/2026): CFO − capex + vay ròng, discounted at Ke, beside the FCFF one
    from investment_agent.valuation.fcfe import reverse_dcf_fcfe
    fcfe = reverse_dcf_fcfe(years=record.get("years") or {}, quarters=record.get("quarters") or {}, ke=ke, market_cap=cap, growth=growth)
    if not record and (data_dir / "statements-financial" / f"{symbol}.json").is_file():
        kd = {**kd, "ly_do": FINANCIAL_KD}
        ocs = {**ocs, "ly_do": FINANCIAL_OCS}
        fcfe = {**fcfe, "reason": FINANCIAL_FCFE}
    return {"wacc": w, "roic_wacc": value_spread(w, ratios), "dcf": dcf, "dcf_fcfe": fcfe, "kd_tong_hop": kd, "cau_truc_toi_uu": ocs}


def ticker_cost(data_dir: Path, symbol: str, *, erp: str | None, growth: str = "0.05") -> dict:
    """The same from the stores alone: Rf the latest 10-year bond yield, beta VNDirect's, Ke = Rf + β × ERP; with each input and its date."""
    data_dir = Path(data_dir)
    points = MacroStore(data_dir).read("vn10y")
    rf = points[-1]["value"] if points else None
    stored = (BetaStore(data_dir).read().get("values") or {}).get(symbol) or {}
    beta = stored.get("beta")
    return {"rf": {"gia_tri": rf, "ngay": points[-1]["date"]} if points else None,
            "beta": {"gia_tri": beta, "ngay": stored.get("date")} if beta else None, "erp": erp,
            **cost_of_capital(data_dir, symbol, rf=rf, beta=beta, ke=capm(rf=rf, beta=beta, erp=erp)["ke"], growth=growth, erp=erp)}
