"""Từng mã so với gửi tiết kiệm over HTTP; the clock reads 15/01/2027, the deposit rate is 5%. Synthetic figures."""

from signed_client import call
from test_deposit_book_route import client

PATH = "/internal/return-hurdle"


def save(c, clock, premium, version=0, rid="rh1"):
    return call(c, clock, "PUT", PATH, {"premium": premium, "expected_version": version, "request_id": rid})


def test_each_holding_against_the_stored_deposit_rate_and_the_owners_premium(tmp_path):
    c, clock = client(tmp_path)  # 100 FPT bought at 50.000 on 05/01/2027, 60.000 now
    body = call(c, clock, "GET", PATH).json()
    assert body["version"] == 0 and body["premium"] is None and body["rate"] == "5" and body["rate_date"] == "2027-01-14"
    row = body["rows"][0]
    assert (row["symbol"], row["gain"], row["status"], row["needed"]) == ("FPT", "1000000", "early", None)
    body = save(c, clock, "5").json()
    assert body["premium"] == "5" and body["version"] == 1 and body["rows"][0]["needed"] is not None
    assert save(c, clock, "5", rid="rh2").status_code == 409 and save(c, clock, "60", version=1, rid="rh3").status_code == 422
    assert save(c, clock, None, version=1, rid="rh4").json()["premium"] is None
