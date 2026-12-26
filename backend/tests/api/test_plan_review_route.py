from signed_client import call
from test_deposit_book_route import client


def test_the_investing_rate_says_why_it_is_empty(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/invest-rate").json() == {"years": [], "reason": "no_cashflow"}
