import json

from investment_agent.market.cost_of_capital import cost_of_capital


def test_dcf_says_it_does_not_apply_to_banks_securities_firms_and_insurers_owner_16_12_2026(tmp_path):
    """A bank's statements sit in statements-financial: DCF ngược on FCFF does not apply, rather than "no annual report"."""
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"symbol": "VCB", "quarters": {}, "years": {}}), encoding="utf-8")
    dcf = cost_of_capital(tmp_path, "VCB", rf="4", beta="1", ke="0.12")["dcf"]
    assert dcf["reason"] == "DCF ngược theo FCFF không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: vay và giữ tiền của khách là hoạt động kinh doanh"
    none = cost_of_capital(tmp_path, "AAA", rf="4", beta="1", ke="0.12")["dcf"]
    assert none["reason"] == "Cần FCFF của 3 năm gần nhất: mới có báo cáo của 0 năm"
