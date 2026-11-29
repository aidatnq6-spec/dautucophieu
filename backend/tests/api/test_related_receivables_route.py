from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("VJC" + chr(10), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def row(name, amount, grouped=False):
    terms = None if grouped else False  # a grouped line in the notes gives no terms
    return {"name": name, "amount": amount, "grouped": grouped, "related": True, "secured": terms, "interest": terms, "collect_within": None}


def test_the_owner_keeps_related_receivables_year_by_year_and_sees_what_vanished(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/related-receivables/VJC").json() == {"symbol": "VJC", "version": 0, "years": [], "findings": []}
    one = call(c, clock, "PUT", "/internal/related-receivables/VJC/2019", {"source": "BCTC 2019, TM 7", "rows": [row("Công ty Alpha", "2820")],
                                                                          "expected_version": 0, "request_id": "rr1"}).json()
    assert one["version"] == 1 and one["years"][0]["year"] == "2019"
    two = call(c, clock, "PUT", "/internal/related-receivables/VJC/2020", {"source": "BCTC 2020, TM 38", "rows": [row("Bên liên quan khác", "2953", True)],
                                                                          "expected_version": 1, "request_id": "rr2"}).json()
    assert [f["kind"] for f in two["findings"]] == ["vanished"] and two["findings"][0]["group"]["name"] == "Bên liên quan khác"
    gone = call(c, clock, "POST", "/internal/related-receivables/VJC/2020/delete", {"expected_version": 2, "request_id": "rr3"}).json()
    assert [y["year"] for y in gone["years"]] == ["2019"] and gone["findings"][0]["kind"] == "unsecured_free"


def test_a_year_is_refused_without_a_source_for_an_unwatched_ticker_or_a_bad_year(tmp_path):
    c, clock = client(tmp_path)
    bad = call(c, clock, "PUT", "/internal/related-receivables/VJC/2020", {"source": " ", "rows": [row("A", "1")], "expected_version": 0, "request_id": "rs1"})
    assert bad.status_code == 422 and bad.json()["code"] == "invalid_source"
    assert call(c, clock, "PUT", "/internal/related-receivables/VJC/20x0", {"source": "BCTC", "rows": [row("A", "1")], "expected_version": 0,
                                                                           "request_id": "rs2"}).status_code == 422
    assert call(c, clock, "GET", "/internal/related-receivables/FPT").status_code == 404


def test_each_year_is_set_against_the_company_s_own_cost_of_borrowing_from_the_stored_statements(tmp_path):
    import json
    (tmp_path / "statements").mkdir()
    b = 10**9  # made-up VJC figures in đồng: interest 80 tỷ over borrowing of 1.000 tỷ on average (8%)
    (tmp_path / "statements" / "VJC.json").write_text(json.dumps({"symbol": "VJC", "years": {
        "2020": {"interest": str(70 * b), "st_debt": str(600 * b), "lt_debt": str(300 * b)},
        "2021": {"interest": str(80 * b), "st_debt": str(700 * b), "lt_debt": str(400 * b), "lt_loans_receivable": str(250 * b),
                 "equity": str(500 * b)}}}), encoding="utf-8")
    c, clock = client(tmp_path)
    lent = {**row("Công ty Alpha", "200"), "interest": True, "kind": "loan", "rate": "4,8%/năm", "term": "long"}
    view = call(c, clock, "PUT", "/internal/related-receivables/VJC/2021", {"source": "BCTC 2021, TM 34", "rows": [lent],
                                                                           "expected_version": 0, "request_id": "rc1"}).json()
    assert view["years"][0]["borrowing_cost"] == {"cost": "0.08", "interest": "80", "avg_debt": "1000", "reason": None}
    assert [f["kind"] for f in view["findings"] if f["kind"] == "cheap_to_related"] == ["cheap_to_related"]
    assert call(c, clock, "GET", "/internal/related-receivables/VJC").json()["years"][0]["borrowing_cost"]["cost"] == "0.08"
    assert view["years"][0]["lines"][0] == {"row_kind": "loan", "term": "long", "related": "200", "line": "250", "share": "0.8", "with_loans": False, "over": False}
    assert view["years"][0]["related_lending"] == {"amount": "200", "equity": "500", "share": "0.4"}
    assert "related_lending_high" in [f["kind"] for f in view["findings"]]


def test_the_year_s_dealings_are_kept_and_set_against_the_statements_with_the_interest_from_financial_income_by_kind(tmp_path):
    import json
    (tmp_path / "market-symbols.txt").write_text("VJC" + chr(10), encoding="utf-8")
    (tmp_path / "statements").mkdir()
    b = 10**9  # made-up VJC figures in đồng
    (tmp_path / "statements" / "VJC.json").write_text(json.dumps({"symbol": "VJC", "years": {
        "2021": {"revenue": str(1000 * b), "cogs": str(800 * b), "lend_out": str(-500 * b), "fin_income": str(100 * b)}}}), encoding="utf-8")
    repo, clock = PersonalRepository("owner-1", MemoryDocumentStore()), Clock()
    from investment_agent.api.auth import OwnerContext
    repo.write(OwnerContext("owner-1", "owner", "t"), "settings", "fixed_asset_notes_VJC", {"symbol": "VJC", "projects": [], "ranges": {},
               "fin_income_notes": {"2021": {"lending": "60", "lending_related": "40"}}}, expected_version=0, request_id="fa1")
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=repo, data_dir=tmp_path)
    c = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    view = call(c, clock, "PUT", "/internal/related-receivables/VJC/2021", {"source": "BCTC 2021, TM 34", "rows": [],
                "dealings": [{"name": "Công ty Alpha", "type": "sale", "amount": "150"}, {"name": "Công ty Alpha", "type": "lend", "amount": "100"}],
                "expected_version": 0, "request_id": "rd1"}).json()
    dv = view["years"][0]["dealings_view"]
    assert (dv["sale"]["share"], dv["lend"]["share"], dv["interest"]) == ("0.15", "0.2", {"amount": "40", "base": "100", "share": "0.4"})
    assert [f["type"] for f in view["findings"] if f["kind"] == "related_trade_high"] == ["sale"]
    assert view["years"][0]["dealings"][0] == {"name": "Công ty Alpha", "type": "sale", "amount": "150"}
