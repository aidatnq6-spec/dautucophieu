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


def test_the_country_default_spread_comes_from_damodarans_table_owner_18_12_2026(tmp_path):
    from investment_agent.market.erp import ErpStore
    ErpStore(tmp_path).save({"erp": "0.0813", "default_spread": "0.0256", "crp": "0.0390", "fetched_at": "2026-12-18T00:00:00+00:00"})
    bn = lambda n: str(n * 10 ** 9)
    quarters = {"2025-Q3": {"st_debt": bn(1000), "equity": bn(900)}, "2025-Q4": {"interest": bn(25)}, "2026-Q1": {"interest": bn(25)},
                "2026-Q2": {"interest": bn(25)}, "2026-Q3": {"st_debt": bn(1000), "equity": bn(1000), "interest": bn(25)}}
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "AAA.json").write_text(json.dumps({"symbol": "AAA", "quarters": quarters}), encoding="utf-8")
    w = cost_of_capital(tmp_path, "AAA", rf="4.45", beta="1", ke="0.12")["wacc"]
    assert w["bu_quoc_gia"] == "0.0256" and w["lai_suat_nen"] == "0.0701" and w["spread_ngam_dinh"] == "0.0299"
