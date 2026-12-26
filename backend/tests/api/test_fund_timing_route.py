from signed_client import call
from test_deposit_book_route import client
from test_funds_route import seed


def test_the_purchases_of_the_plans_are_set_against_the_fund(tmp_path):
    seed(tmp_path)  # DCDS 100, valued 13/11/2026
    c, clock = client(tmp_path)
    empty = call(c, clock, "GET", "/internal/funds/timing").json()
    assert empty == {"rows": [], "no_code": 0, "source": "Fmarket"}
    data = {"plans": [{"id": "p1", "name": "Quỹ A", "asset": "fund", "day": 5, "start": "2026-01", "amount": "1000000", "fund": "DCDS"}],
            "buys": [{"id": "b1", "plan": "p1", "on": "2026-01-05", "amount": "1000000", "quantity": "12500"}, {"id": "b2", "plan": "p1", "on": "2026-06-05", "amount": "3000000", "quantity": "25000"}]}
    assert call(c, clock, "PUT", "/internal/accumulation", {**data, "expected_version": 0, "request_id": "ac1"}).status_code == 200
    row = call(c, clock, "GET", "/internal/funds/timing").json()["rows"][0]
    assert row["code"] == "DCDS" and row["fund"] == "0.2500" and row["gain"] == "-250000" and row["status"] == "trap"
