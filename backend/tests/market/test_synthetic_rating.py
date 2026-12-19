from datetime import datetime, timezone

from investment_agent.market.synthetic_rating import RatingStore, lookup, parse_rating_table, rating_sync

PAGE = """<html><body><p>Date of Analysis : Data used is as of January 2026</p><table>
<tr><td>For large non-financial service firms</td><td>For financial service firms</td></tr>
<tr><td>&gt;</td><td>&le; to</td><td>Rating is</td><td>Spread is</td><td>greater than</td><td>&le; to</td><td>Rating is</td><td>Spread is</td></tr>
<tr><td>-100000</td><td>0.199999</td><td>D2/D</td><td>19.00%</td><td>-100000</td><td>0.049999</td><td>D2/D</td><td>19.00%</td></tr>
<tr><td>0.2</td><td>0.649999</td><td>C2/C</td><td>16.00%</td><td>0.05</td><td>0.099999</td><td>C2/C</td><td>16.00%</td></tr>
<tr><td>6.5</td><td>8.499999</td><td>Aa2/AA</td><td>0.55%</td><td>2.5</td><td>2.99999</td><td>Aa2/AA</td><td>0.55%</td></tr>
<tr><td>8.50</td><td>100000</td><td>Aaa/AAA</td><td>0.40%</td><td>3</td><td>100000</td><td>Aaa/AAA</td><td>0.40%</td></tr>
</table></body></html>"""


def test_the_large_non_financial_table_is_read_with_its_date():
    t = parse_rating_table(PAGE)
    assert t["ngay_so_lieu"] == "January 2026"
    assert t["bang"][0] == {"tu": "-100000", "den": "0.199999", "hang": "D2/D", "spread": "0.19"}
    assert [r["hang"] for r in t["bang"]] == ["D2/D", "C2/C", "Aa2/AA", "Aaa/AAA"] and t["bang"][2]["spread"] == "0.0055"
    assert parse_rating_table("<html>no table</html>") is None


def test_a_coverage_ratio_takes_the_row_whose_lower_bound_it_reaches():
    rows = parse_rating_table(PAGE)["bang"]
    assert lookup(rows, "8.0")["hang"] == "Aa2/AA"  # HPG 2020: EBIT 17.549 ÷ lãi vay 2.192 = 8,0 lần
    assert lookup(rows, "8.5")["hang"] == "Aaa/AAA" and lookup(rows, "0.2")["hang"] == "C2/C"
    assert lookup(rows, "-3")["hang"] == "D2/D"


def test_sync_keeps_the_old_table_on_a_failed_read_and_reads_at_most_weekly(tmp_path):
    store, now = RatingStore(tmp_path), datetime(2026, 12, 19, tzinfo=timezone.utc)
    assert rating_sync(store, get=lambda url: (PAGE.encode(), None), now=now)["status"] == "ok"
    assert store.read()["ngay_so_lieu"] == "January 2026" and store.read()["source"].endswith("ratings.html")
    assert rating_sync(store, get=lambda url: (b"", None), now=now)["status"] == "fresh"
    out = rating_sync(store, get=lambda url: (b"<html></html>", None), now=now, force=True)
    assert out["status"] == "error" and store.read()["bang"][0]["hang"] == "D2/D"
