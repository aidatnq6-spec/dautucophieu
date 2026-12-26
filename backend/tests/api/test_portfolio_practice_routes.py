"""Thực hành quản trị danh mục (My Portfolio buổi 5) over HTTP; the owner holds FPT, the clock reads 15/01/2027. Synthetic prices."""

from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.services.index_zones import TOLD, zone_remind_run
from investment_agent.services.records import read_version

from signed_client import call
from test_deposit_book_route import save_layers
from test_portfolio_links_route import client

ZONES = [{"floor": "1010", "stocks": 40, "reason": "cao"}, {"floor": "900", "stocks": 60, "reason": "giữa"}, {"floor": None, "stocks": 90, "reason": ""}]


def put(c, clock, path, body, version=0, rid="pp1"):
    return call(c, clock, "PUT", f"/internal/{path}", {**body, "expected_version": version, "request_id": rid})


def test_the_owners_bands_place_the_index_and_the_money(tmp_path):
    c, clock = client(tmp_path)
    save_layers(c, clock)
    assert call(c, clock, "GET", "/internal/index-zones").json()["view"] is None
    body = put(c, clock, "index-zones", {"zones": ZONES}).json()
    zone = body["view"]["now"]["zone"]
    assert body["version"] == 1 and body["beta"] == "0.90" and body["position"]["percent"] == ZONES[zone]["stocks"] and body["view"]["rows"][zone]["reach"] is None
    assert all(r["reach"]["effect"] for i, r in enumerate(body["view"]["rows"]) if i != zone)
    assert put(c, clock, "index-zones", {"zones": ZONES[::-1]}, 1, "pp2").status_code == 422
    assert call(c, clock, "GET", "/internal/index-zones/falls").json()["rows"] == []


def test_the_reminder_waits_for_a_settled_band_and_is_told_once(tmp_path):
    c, clock = client(tmp_path)
    put(c, clock, "index-zones", {"zones": ZONES})
    repo, owner, seen = c.app.state.personal_repository, OwnerContext("owner-1", "owner", "test"), []
    run = lambda rid, ok=True: zone_remind_run(repo, owner, data_dir=tmp_path, send=lambda t: seen.append(t) or ok, request_id=rid)  # noqa: E731
    assert run("zone-r1") == {"due": 0, "sent": False} and seen == []
    kept = read_version(repo, owner, *TOLD, None)
    now = kept.payload["zone"]
    other = 0 if now else 1
    repo.write(owner, *TOLD, {**kept.payload, "zone": other}, expected_version=kept.version, request_id="zone-x1")
    from investment_agent.services import index_zones
    settled = index_zones.zones_view
    index_zones.zones_view = lambda *a, **k: (v := settled(*a, **k)) | {"now": {**v["now"], "sessions": 3}}
    try:
        assert run("zone-r2", ok=False)["sent"] is False and run("zone-r3")["sent"] is True and run("zone-r4")["due"] == 0
    finally:
        index_zones.zones_view = settled
    assert f"dùng {ZONES[now]['stocks']}% hạn mức cổ phiếu ở vùng này, vùng cũ {ZONES[other]['stocks']}%" in seen[-1] and "không phải khuyến nghị" in seen[-1]


def test_a_stock_held_has_two_levels_and_is_told_when_one_is_reached(tmp_path):
    c, clock = client(tmp_path)
    first = call(c, clock, "GET", "/internal/portfolio-links/cards").json()
    price = int(first["stocks"]["FPT"]["price"])
    row = {"symbol": "FPT", "up": str(price * 2), "up_action": "bán một phần ba", "down": str(price), "down_action": "xem lại luận điểm"}
    body = put(c, clock, "portfolio-links/cards", row).json()
    assert body["stocks"]["FPT"]["hit"] == "down" and body["stocks"]["FPT"]["levels"]["up_action"] == "bán một phần ba"
    assert put(c, clock, "portfolio-links/cards", {**row, "up": "1"}, 1, "pp2").status_code == 422
    assert put(c, clock, "portfolio-links/cards", {**row, "up": None, "down": None}, 1, "pp3").json()["stocks"]["FPT"]["levels"] is None
    links = call(c, clock, "GET", "/internal/portfolio-links").json()
    assert links["beta"]["rows"][0]["level"] == "low" and links["kinds"] == {"FPT": []} and links["market_volatility"]


def test_a_basket_is_kept_with_its_day_and_set_beside_the_samples(tmp_path):
    c, clock = client(tmp_path)
    mine = {"id": "m1", "name": "Thử hai mã", "start": "2026-09-01", "picks": [{"symbol": "FPT", "weight": "50"}, {"symbol": "SSI", "weight": "50"}]}
    body = put(c, clock, "model-portfolios", {"baskets": [mine]}).json()
    assert [r["basket"]["id"] for r in body["rows"]] == ["1A", "1B", "2A", "m1"] and body["rows"][0]["track"]["reason"] == "no_price"
    row = body["rows"][3]
    assert row["basket"]["created_on"] == "2027-01-15" and row["track"]["reason"] is None and row["now"]["twins"] == 1 and row["now"]["beta"]
    again = put(c, clock, "model-portfolios", {"baskets": [{**mine, "name": "Tên khác", "created_on": "2020-01-01"}]}, 1, "pp2").json()["rows"][3]["basket"]
    assert (again["name"], again["created_on"]) == ("Tên khác", "2027-01-15")
    assert put(c, clock, "model-portfolios", {"baskets": [{**mine, "start": "2027-02-01"}]}, 2, "pp3").status_code == 422
    assert put(c, clock, "model-portfolios", {"baskets": [{**mine, "id": "1A"}]}, 2, "pp4").status_code == 422


def test_the_months_say_which_stock_carried_the_books(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/portfolio-links/turns").json()
    assert body["months"] and {s["symbol"] for s in body["stocks"]} <= {"FPT"} and date.fromisoformat(body["months"][-1]["month"] + "-01") <= date(2027, 1, 15)
