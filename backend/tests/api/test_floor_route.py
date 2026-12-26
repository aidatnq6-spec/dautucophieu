from signed_client import call
from test_history_stats_route import client


def test_an_empty_store_names_what_is_missing(tmp_path):
    c, clock = client(tmp_path)
    out = call(c, clock, "GET", "/internal/history-stats/floor").json()
    assert out["years"] == [] and out["missing"][0]["year"] == 2026 and {"deposit", "bond"} <= set(out["missing"][0]["layers"])
