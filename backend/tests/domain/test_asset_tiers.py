"""Tháp 5 tầng (spec 2026-12-26 WI buổi 2, mục 3). Synthetic figures."""

from decimal import Decimal as D

from investment_agent.domain.asset_tiers import asset_tiers
from investment_agent.domain.property_book import PropertyBook

HOME = {"id": "h", "name": "Nhà ở", "kind": "home", "purpose": "live", "value": "5000", "legal": "certificate"}
RENT = {"id": "r", "name": "Căn hộ thuê", "kind": "apartment", "purpose": "rent", "value": "200", "legal": "certificate"}
LAND = {"id": "l", "name": "Đất", "kind": "land", "purpose": "invest", "value": "100", "legal": "certificate"}
LIFE = {"id": "p", "name": "Nhân thọ", "kind": "life", "frequency": "year", "surrender_value": "30", "account_value": "40"}
SHARE = {"id": "v", "name": "Góp thuê", "kind": "rent_share", "papers": "none", "contributed": "20"}
RESORT = {"id": "w", "name": "Nghỉ dưỡng", "kind": "resort", "papers": "none", "contributed": "10", "value": "15"}
LAYERS = {"reserve": D(50), "cash": D(10), "deposit": D(90), "bond": D(60), "gold": D(40), "stocks": D(300), "crypto": D(5)}
BONDS = [{"name": "Trái phiếu A", "value": D(20), "fund": None, "kind": None}, {"name": "QCP", "value": D(30), "fund": "QCP", "kind": "STOCK"},
         {"name": "QTP", "value": D(10), "fund": "QTP", "kind": "BOND"}]
STOCKS = [{"symbol": "AAA", "value": D(250)}, {"symbol": "ZZZ", "value": D(50)}]


def book(*properties, policies=(), ventures=()):
    return PropertyBook.model_validate({"properties": list(properties), "policies": list(policies), "ventures": list(ventures)})


def run(**more):
    return asset_tiers(**{**dict(layers=LAYERS, bonds=BONDS, stocks=STOCKS, vn30={"AAA"}, book=book(HOME, RENT, LAND, policies=[LIFE], ventures=[SHARE, RESORT])), **more})


def totals(out):
    return {t["tier"]: t["total"] for t in out["tiers"]}


def test_every_asset_sits_on_its_tier():
    out = run()
    # 2: home 5000, reserve 50, gold 40, life 30 · 3: cash 10, deposit 90, bonds 20 + 10, rented 200, share 20 · 4: VN30 250, stock fund 30, land 100 · 5: ZZZ 50, crypto 5, resort 15
    assert totals(out) == {5: "70", 4: "380", 3: "350", 2: "5120"}
    assert [t["tier"] for t in out["tiers"]] == [5, 4, 3, 2] and out["total"] == "5920"
    assert {p["id"]: p["amount"] for p in out["tiers"][3]["parts"]} == {"home": "5000", "reserve": "50", "gold": "40", "insurance": "30"}


def test_the_home_is_shown_but_does_not_hold_the_tower_up():
    out = run()
    assert out["below"] == "470" and out["above"] == "450" and out["inverted"] is False and out["home"] == "5000"
    top_heavy = run(stocks=[{"symbol": "ZZZ", "value": D(400)}])
    assert top_heavy["above"] == "550" and top_heavy["inverted"] is True  # the home alone would have hidden it
    assert run(layers={**LAYERS, "crypto": D(25)})["inverted"] is False  # equal is not upside down


def test_what_has_no_value_or_place_is_named_and_withholds_the_verdict():
    out = run(stocks=[{"symbol": "AAA", "value": None}], bonds=[{"name": "Lạ", "value": D(5), "fund": "LA", "kind": None}],
              book=book({**RENT, "value": None}))
    assert out["inverted"] is None and out["missing"] == ["AAA", "Lạ", "Căn hộ thuê"]
    no_list = run(vn30=None)
    assert no_list["inverted"] is None and no_list["reason"] == "no_vn30"


def test_without_the_property_book_there_is_no_verdict_and_bonds_by_hand_stay_whole():
    out = run(book=None, bonds=None)
    assert out["inverted"] is None and out["reason"] == "no_property_book" and totals(out)[3] == "160"


def test_a_holiday_right_counts_only_when_valued_and_a_health_policy_never():
    out = run(book=book(policies=[{"id": "s", "name": "Sức khỏe", "kind": "health", "frequency": "year"}],
                        ventures=[{"id": "q", "name": "Quyền", "kind": "holiday_right", "papers": "none", "contributed": "100"}]))
    assert out["missing"] == [] and totals(out)[5] == "55"
