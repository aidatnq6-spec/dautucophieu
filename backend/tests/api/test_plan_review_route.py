from signed_client import call
from test_deposit_book_route import client


def test_the_investing_rate_says_why_it_is_empty(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/invest-rate").json() == {"years": [], "reason": "no_cashflow"}


def test_the_review_says_what_it_lacks(tmp_path):
    c, clock = client(tmp_path)  # a ledger, no VN-Index stored
    assert call(c, clock, "GET", "/internal/half-review").json() == {"status": "missing", "reason": "no_index"}
