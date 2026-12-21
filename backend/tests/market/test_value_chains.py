from pathlib import Path
import copy
import json

import pytest
from pydantic import ValidationError

from investment_agent.market.value_chains import VALUE_CHAINS_PATH, fingerprint, load_value_chains

SOURCE = {"title": "Câu chuyện đầu tư HT1", "publisher": "ACBS", "date": "2026-10-28",
          "url": "https://acbs.com.vn/acbsmedia/2026/10/HT1-Cau-chuyen-dau-tu-28102026-2.pdf"}
REF = [{"source": "acbs-ht1", "page": 1}]
CHAIN = {"id": "cement", "name": "Xi măng", "icb": "Xây dựng và Vật liệu", "status": "draft", "symbols": ["HT1"],
         "stages": {"input": [{"name": "Than", "note": None, "share": "0.35-0.40", "basis": "giá thành", "refs": REF}],
                    "middle": [{"name": "Nung clinker, nghiền xi măng", "note": None, "share": None, "basis": None, "refs": REF}],
                    "output": [{"name": "Đầu tư công", "note": None, "share": None, "basis": None, "refs": REF}]},
         "factors": [{"id": "coal", "label": "Giá than", "stage": "input", "indicator": "com_coal", "when_up": "bad", "weight": "major",
                      "share": "0.35-0.40", "why": "Than chiếm 35–40% giá thành", "refs": REF},
                     {"id": "rates", "label": "Lãi suất liên ngân hàng", "stage": "output", "indicator": "vn_interbank_on", "when_up": "bad",
                      "weight": "minor", "share": None, "why": "Lãi suất cao làm chậm xây dựng", "refs": REF}]}
DOC = {"version": "2026-10-30", "sources": {"acbs-ht1": SOURCE}, "chains": [CHAIN]}


def write(tmp_path, doc):
    path = tmp_path / "value-chains.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return path


def changed(edit):
    doc = copy.deepcopy(DOC)
    edit(doc)
    return doc


def test_a_sourced_chain_loads(tmp_path):
    chains = load_value_chains(write(tmp_path, DOC))
    assert chains.chains[0].factors[0].indicator == "com_coal" and chains.sources["acbs-ht1"].publisher == "ACBS"


@pytest.mark.parametrize("edit", [
    lambda d: d["chains"][0]["stages"]["input"][0].update(refs=[]),                         # an item without a source
    lambda d: d["chains"][0]["factors"][0].update(refs=[{"source": "nowhere", "page": 1}]),  # an unknown source
    lambda d: d["chains"][0]["factors"][1].update(indicator="gold_price"),                   # a series the app does not keep
    lambda d: d["chains"].append({**copy.deepcopy(CHAIN), "id": "cement-2"}),                # HT1 in two chains
    lambda d: d["chains"][0]["factors"][0].update(weight="small"),                           # 35–40% is chính, not nhỏ
    lambda d: d["chains"][0]["stages"].update(middle=[]),                                    # an empty stage
    lambda d: d["chains"][0].update(factors=[]),                                             # no factor at all
    lambda d: d["chains"][0].update(status="checked"),
    lambda d: d["sources"]["acbs-ht1"].update(date="28/10/2026"),
])
def test_unsourced_or_inconsistent_chains_are_rejected(tmp_path, edit):
    with pytest.raises((ValidationError, ValueError)):
        load_value_chains(write(tmp_path, changed(edit)))


def test_a_factor_without_a_stored_series_is_allowed(tmp_path):
    doc = changed(lambda d: d["chains"][0]["factors"][0].update(indicator=None))
    assert load_value_chains(write(tmp_path, doc)).chains[0].factors[0].indicator is None


def test_a_source_dated_by_month_alone_is_allowed(tmp_path):
    assert load_value_chains(write(tmp_path, changed(lambda d: d["sources"]["acbs-ht1"].update(date="2026-06")))).sources["acbs-ht1"].date == "2026-06"


def test_the_committed_config_loads():
    load_value_chains()


def test_the_fingerprint_follows_what_the_owner_reads_not_the_status(tmp_path):
    base = load_value_chains(write(tmp_path, DOC))
    print_of = lambda doc: fingerprint(load_value_chains(write(tmp_path, doc)), "cement")  # noqa: E731
    assert print_of(DOC) == fingerprint(base, "cement") and len(print_of(DOC)) == 16
    assert print_of(changed(lambda d: d["chains"][0].update(status="approved"))) == print_of(DOC)
    assert print_of(changed(lambda d: d["chains"][0]["factors"][1].update(why="Khác"))) != print_of(DOC)
    assert print_of(changed(lambda d: d["chains"][0].update(symbols=["HT1", "BCC"]))) != print_of(DOC)
    assert print_of(changed(lambda d: d["sources"]["acbs-ht1"].update(title="Khác"))) != print_of(DOC)
    unused = changed(lambda d: d["sources"].update(other={**SOURCE, "title": "Không dùng"}))
    assert print_of(unused) == print_of(DOC)  # a source the chain does not cite is not part of it


def test_an_event_factor_names_no_series(tmp_path):
    event = {"id": "tariff", "label": "Thuế quan Mỹ", "stage": "output", "kind": "event", "indicator": None, "when_up": "bad", "weight": "minor",
             "share": None, "why": "Thuế quan", "refs": REF}
    assert load_value_chains(write(tmp_path, changed(lambda d: d["chains"][0]["factors"].append(event)))).chains[0].factors[-1].kind == "event"
    with pytest.raises(ValidationError):
        load_value_chains(write(tmp_path, changed(lambda d: d["chains"][0]["factors"].append({**event, "indicator": "wti"}))))


def test_adding_the_factor_kind_did_not_change_fingerprints(tmp_path):
    marked = changed(lambda d: [f.update(kind="series") for f in d["chains"][0]["factors"]])
    assert fingerprint(load_value_chains(write(tmp_path, marked)), "cement") == fingerprint(load_value_chains(write(tmp_path, DOC)), "cement")


def test_the_committed_chains_read_the_series_the_app_now_keeps():
    by = {(c.id, f.id): f.indicator for c in load_value_chains().chains for f in c.factors}
    assert by[("industrial-park", "fdi")] == "vn_fdi_disbursed_yoy" and by[("gas-power", "gas_price")] == "com_lng"
    assert by[("construction", "public_spend")] == "vn_public_invest_yoy"
    assert all(by[(c, "demand")] == "vn_retail_yoy" for c in ("consumer", "ict-retail", "jewellery"))
    assert by[("fertiliser", "urea_price")] == "com_urea"
    kinds = {(c.id, f.id): f.kind for c in load_value_chains().chains for f in c.factors}
    port = next(f for c in load_value_chains().chains if c.id == "port" for f in c.factors if f.kind == "series")
    assert port.indicator == "port_container_yoy"
    # tariffs and trade defence are events: noted on the diagram, kept off the good/bad bar
    assert {k for k, v in kinds.items() if v == "event"} == {("industrial-park", "us_tariff"), ("port", "us_tariff"),
                                                             ("steel", "trade_defence"), ("coated-steel", "hrc_trade_defence"),
                                                             ("coated-steel", "export_trade_cases"), ("fuel", "pricing_decree"),
                                                             ("garment", "us_tariff"), ("pharma", "eu_gmp_competition"), ("pharma", "pharmacy_rules"),
                                                             ("telecom-infra", "five_g"), ("telecom-infra", "rooftop_solar")}


# The 50 watched tickers on 30/10/2026, as listed in the spec (data\ is not in Git).
# VHC and ANV left with Thủy sản; BMI, BSR, HSG, MSH, NKG, PLX, TLG got their chains (owner, 21/11/2026)
WATCHED_2026_11_21 = ("BMI BSR HSG MSH NKG PLX TLG MBB ACB BID CTG SHB STB TCB VCB EIB KDH VHM VIC KBC DXG NLG IJC MSN VNM KDC SBT PAN GVR DCM DPM PHR DPR "
                      "GAS REE NT2 HDG GMD PVT VSC HAH SSI HCM VND BMP CTD VCG FPT CMG MWG DGW HPG BVH PNJ PVD").split()


def test_the_committed_config_gives_every_watched_ticker_one_chain():
    chains = load_value_chains().chains
    owned = [s for c in chains if not c.reference for s in c.symbols]
    assert len(WATCHED_2026_11_21) == 55 and sorted(owned) == sorted(WATCHED_2026_11_21)
    # chains of a sector no watched ticker belongs to carry reference tickers, said as such (owner, 21/12/2026)
    assert sorted((c.id, tuple(c.symbols)) for c in chains if c.reference) == [("pharma", ("IMP",)), ("telecom-infra", ("CTR",))]


def test_a_reference_flag_left_off_keeps_every_earlier_approval():
    import json
    from investment_agent.market.value_chains import fingerprint
    config = load_value_chains()
    bank = next(c for c in config.chains if c.id == "bank")
    assert bank.reference is False and "reference" not in json.dumps(bank.model_dump(mode="json", exclude={"reference"}))
    before = fingerprint(config, "bank")
    raw = json.loads(Path(VALUE_CHAINS_PATH).read_text(encoding="utf-8"))
    next(c for c in raw["chains"] if c["id"] == "bank")["reference"] = False
    from investment_agent.market.value_chains import ValueChains
    assert fingerprint(ValueChains.model_validate(raw), "bank") == before


def test_hydrology_dairy_and_container_freight_are_read_from_their_series():
    by = {(c.id, f.id): f.indicator for c in load_value_chains().chains for f in c.factors}
    hydro = [k for k, v in by.items() if k[1] == "hydrology"]
    assert len(hydro) == 2 and all(by[k] == "vn_hydro_inflow_yoy" for k in hydro)
    assert by[next(k for k in by if k[1] == "milk_input")] == "com_dairy"
    assert by[next(k for k in by if k[1] == "freight_container")] == "com_container_scfi"
    assert by[next(k for k in by if k[1] == "freight_tanker")] == "com_tanker_ctfi"
    assert by[next(k for k in by if k[1] == "steel_price")] == "com_steel_hrc"
    assert by[next(k for k in by if k[1] == "overseas_demand")] == "us_software_invest"

def test_the_inventory_price_of_a_ticker_is_a_goods_price_its_value_chain_ties_to_it():
    """Giá đầu ra giảm (owner, 23/11/2026): steel, rubber, urea, sugar, and HRC for coated steel (their stock is HRC); not freight or gas."""
    from investment_agent.market.value_chains import inventory_price_indicator, load_value_chains
    cfg = load_value_chains()
    assert [inventory_price_indicator(cfg, s) for s in ("HPG", "HSG", "GVR", "DCM", "SBT")] == ["com_steel_hrc", "com_steel_hrc", "com_rubber",
                                                                                           "com_urea", "com_sugar"]
    assert [inventory_price_indicator(cfg, s) for s in ("PVT", "NT2", "MWG", "XYZ")] == [None, None, None, None]


def test_the_inventory_price_series_names_its_source_from_the_stored_points(tmp_path):
    """Review 23/11/2026 (tồn kho): the reading names where the price comes from (World Bank, SHFE, FRED)."""
    import json as _json
    from investment_agent.market.value_chains import inventory_price_series
    (tmp_path / "macro").mkdir()
    (tmp_path / "macro" / "com_urea.json").write_text(_json.dumps({"indicator": "com_urea", "observations": [
        {"date": "2026-09-01", "value": "340", "source_url": "https://www.worldbank.org/en/research/commodity-markets"}]}), encoding="utf-8")
    indicator, label, points, sources = inventory_price_series(tmp_path, "DCM")
    assert (indicator, len(points), list(sources.values())) == ("com_urea", 1, ["World Bank"])  # each point's own source


def test_a_price_series_file_that_does_not_read_gives_no_series_not_an_error(tmp_path):
    """Review 23/11/2026 (4): a cut-short macro file must not take the board or the page down."""
    from investment_agent.market.value_chains import inventory_price_series
    (tmp_path / "macro").mkdir()
    (tmp_path / "macro" / "com_urea.json").write_text('{"indicator": "com_urea", "observ', encoding="utf-8")
    assert inventory_price_series(tmp_path, "DCM") is None


def test_xay_dung_ha_tang_reads_the_hrc_steel_price_as_a_minor_stand_in_for_building_materials_owner_21_12_2026():
    """No public national index of building material prices comes out monthly (the ministry's is yearly, provinces publish their own):
    the hot-rolled coil price Thép reads stands in, as Giá than nhập khẩu does for coking coal, at minor weight."""
    construction = next(c for c in load_value_chains().chains if c.id == "construction")
    f = next(x for x in construction.factors if x.id == "materials")
    assert (f.label, f.indicator, f.stage, f.when_up, f.weight, f.share) == (
        "Giá thép (HRC, đại diện giá vật liệu xây dựng)", "com_steel_hrc", "input", "bad", "minor", None)
    assert "đại diện" in f.why and [r.source for r in f.refs] == ["acbs-infra"]
