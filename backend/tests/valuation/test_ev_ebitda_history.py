from decimal import Decimal

from investment_agent.valuation.reference import Settings, _method
from investment_agent.valuation.statement_table import ev_ebitda_history

B = 10 ** 9


def _record(n=24, close="20"):
    """n quarters to 2026-Q3: EBITDA 100 tỷ a quarter (LNTT 70 + lãi vay 10 + khấu hao 20), vay 200, tiền 50, vốn điều lệ 1.000 tỷ."""
    keys, y, q = [], 2026, 3
    for _ in range(n):
        keys.append(f"{y}-Q{q}")
        y, q = (y, q - 1) if q > 1 else (y - 1, 4)
    keys.reverse()
    quarters = {k: {"pbt": str(70 * B), "interest": str(10 * B), "depreciation": str(20 * B), "st_debt": str(200 * B), "lt_debt": "0", "cash": str(50 * B),
                    "st_investments": "0", "charter_capital": str(1000 * B), "equity": str(1500 * B)} for k in keys}
    closes = {k: {"close": close} for k in keys}
    closes[keys[-1]] = {"close": "10"}  # today cheap against its own past
    return {"quarters": quarters, "quarter_end_close": closes}


def test_the_median_of_the_twenty_quarters_before_the_latest_with_its_ebitda_and_net_debt_owner_16_12_2026():
    # EV = 20.000 đ × 100 triệu cp + nợ ròng 150 tỷ = 2.150 tỷ; EBITDA 4 quý 400 tỷ → 5,38 lần in each of the 20 earlier quarters
    out = ev_ebitda_history(_record())
    assert out["median"] == Decimal("5.38") and out["quarters"] == 20 and out["quarter"] == "2026-Q3"
    assert out["now"] == Decimal("2.88")  # 10.000 đ × 100 triệu + 150 = 1.150 tỷ ÷ 400
    assert out["ebitda_ttm"] == Decimal(400 * B) and out["net_debt"] == Decimal(150 * B) and out["minority"] == Decimal(0)
    assert out["reason"] is None


def test_under_twelve_earlier_quarters_or_no_ebitda_gives_a_reason():
    assert ev_ebitda_history(_record(n=12))["reason"] == "Cần EV/EBITDA của ít nhất 12 quý trước quý mới nhất (có 8)"  # the first three of twelve lack four quarters of EBITDA
    assert ev_ebitda_history(None)["reason"] == "Chưa có báo cáo theo quý"


def test_ev_ebitda_history_prices_the_share_on_the_median_less_net_debt():
    m = {"shares": Decimal(100_000_000), "eps_ttm": None, "bvps": None, "ev_ebitda": ev_ebitda_history(_record())}
    out = _method("ev_ebitda_history", m, {}, Settings())
    # (5,38 × 400 tỷ − 150 tỷ − 0) ÷ 100 triệu cp = 20.020 đ
    assert out["label"] == "EV/EBITDA lịch sử" and out["value"] == Decimal("20020")
    assert out["inputs"]["ev_ebitda_median"] == "5.3800" and out["inputs"]["quarters"] == 20
    bad = {**m, "ev_ebitda": {**m["ev_ebitda"], "net_debt": Decimal(3000 * B)}}
    assert _method("ev_ebitda_history", bad, {}, Settings())["reason"] == "Nợ ròng lớn hơn giá trị doanh nghiệp theo trung vị: không ra giá dương"
