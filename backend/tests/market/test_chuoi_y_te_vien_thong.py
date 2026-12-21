"""Chuỗi giá trị cho Y tế và Viễn thông (Chu kỳ ngành, owner 21/12/2026): Đồng hồ đầu tư named both for đình lạm and suy thoái with no
chain; drafts from public reports, for the owner to approve."""

from investment_agent.market.clock_chains import clock_chains
from investment_agent.market.value_chains import VALUE_CHAINS_PATH, load_value_chains


def _chains():
    config = load_value_chains(VALUE_CHAINS_PATH)
    return config, {c.id: c for c in config.chains}


def test_the_two_drafts_follow_their_reports_and_wait_for_the_owner():
    config, chains = _chains()
    pharma, telecom = chains["pharma"], chains["telecom-infra"]
    assert (pharma.icb, pharma.status, telecom.icb, telecom.status) == ("Y tế", "draft", "Viễn thông", "draft")
    assert {s.source for i in pharma.stages.output for s in i.refs} == {"acbs-imp"} and config.sources["acbs-imp"].publisher == "ACBS"
    assert [i.share for i in pharma.stages.output] == ["0.49", "0.48"]  # hospital and pharmacy channels, Q1/2026 gross revenue (page 2)
    assert [i.share for i in telecom.stages.output] == ["0.51", "0.49"]  # from Viettel and from others, Q1/2026 (page 5)
    oil = next(f for f in pharma.factors if f.id == "oil_inputs")
    assert (oil.indicator, oil.stage, oil.when_up) == ("brent", "input", "bad")
    assert next(f for f in telecom.factors if f.id == "materials").indicator is None  # no series for building materials and equipment: steel does not follow solar panels or devices (owner, 21/12/2026)


def test_the_clock_no_longer_says_no_chain_for_telecom_and_healthcare():
    _, chains = _chains()
    scored = [{"name": c.name, "icb": c.icb, "status": c.status, "label": None, "factors": [],
               "score": {"good": "0", "bad": "0", "neutral": "0", "unknown": "1"}} for c in chains.values()]
    rows = {r["nganh"]: r for r in clock_chains({"hien_tai": None, "nganh": []}, scored)["pha"]["suy thoái"]}
    assert [c["ten"] for c in rows["Viễn thông"]["chuoi"]] == ["Hạ tầng viễn thông và xây lắp"]
    assert [c["ten"] for c in rows["Y tế"]["chuoi"]] == ["Dược phẩm"]
