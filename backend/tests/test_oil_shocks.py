"""Nhóm dầu khí khi dầu biến động mạnh (spec 2027-01-02-nhac-chien-su-design.md, bước 4). Synthetic prices."""

import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from investment_agent.domain.oil_shocks import SHOCK_GAP_DAYS, oil_shocks, shock_windows
from investment_agent.market.oil_shocks import read_oil_shocks, sync_oil_shocks

DAYS = [d for d in (date(2014, 1, 1) + timedelta(days=i) for i in range(1800)) if d.weekday() < 5]
STARTS = range(40, 1200, 97)  # twelve shocks, unevenly set against any cycle below
NOW = datetime(2027, 1, 5, 9, 0, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))


def brent():
    """Flat at 100, except a rise to 112 over five days at each start, given back slowly after."""
    level = {}
    for s in STARTS:
        level |= {s + k: 100 + 2.4 * k for k in range(1, 6)} | {s + 5 + k: 112 - 0.3 * k for k in range(1, 40)}
    return [(d, level.get(i, 100.0)) for i, d in enumerate(DAYS)]


def floor(gas_jump=0.05, others=60):
    """`others` tickers that stand still; GAS and three oil tickers rise during each shock and keep it."""
    closes, sectors = {}, {}
    for k in range(others):
        closes[f"X{k:02d}"] = [[d.isoformat(), "10"] for d in DAYS]
        sectors[f"X{k:02d}"] = "Ngân hàng" if k % 2 else "Y tế"
    for s in ("GAS", "PVD", "PLX", "BSR"):
        v, rows = 10.0, []
        for i, d in enumerate(DAYS):
            if any(i == a + 3 for a in STARTS):
                v *= 1 + gas_jump
            rows.append([d.isoformat(), str(v)])
        closes[s], sectors[s] = rows, "Dầu khí"
    return closes, sectors


def test_a_shock_is_ten_percent_in_five_days_and_the_next_waits_sixty():
    found = shock_windows(brent(), 1)
    assert [a for a, _ in found] == [DAYS[s] for s in STARTS] and shock_windows(brent(), -1) == []
    assert all((b[1] - a[1]).days >= SHOCK_GAP_DAYS for a, b in zip(found, found[1:]))


def test_the_group_is_set_against_the_middle_of_the_floor_and_its_own_usual_days():
    out = oil_shocks(brent(), *floor(), DAYS)
    up = {r["id"]: r for r in out["up"]["rows"]}
    gas = up["GAS"]["week"]
    assert gas["n"] == len(STARTS) and gas["above"] == len(STARTS) and gas["clear"] is True and 0.04 < float(gas["excess"]) < 0.05
    assert up["sector"]["week"]["clear"] is True and up["PVT"]["week"] is None  # not in the listing
    assert out["others"] == {"tests": 4, "beyond": 0, "as_many": "1.000"} and out["up"]["shocks"] == len(STARTS) and out["down"]["shocks"] == 0


def test_no_reaction_is_not_called_clear_and_few_shocks_are_not_measured():
    out = oil_shocks(brent(), *floor(gas_jump=0.0), DAYS)
    assert {r["id"]: r for r in out["up"]["rows"]}["GAS"]["week"]["clear"] is False
    few = oil_shocks(brent(), *floor(), DAYS[:500])
    assert all(r["week"] is None for r in few["up"]["rows"])


def files(tmp_path):
    from investment_agent.market.price_history import PriceHistoryStore
    closes, sectors = floor()
    codes = {"Dầu khí": "1", "Ngân hàng": "2", "Y tế": "3"}
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": sorted(closes), "icb_codes": {s: codes[n] for s, n in sectors.items()},
                                                                       "icb_names": {c: n for n, c in codes.items()}}}), encoding="utf-8")
    for s, rows in closes.items():
        PriceHistoryStore(tmp_path).save(s, {"closes": rows})
    (tmp_path / "trend-sources").mkdir()
    (tmp_path / "trend-sources" / "VNINDEX-1d.json").write_text(json.dumps({"points": [[d.isoformat(), "1000"] for d in DAYS]}), encoding="utf-8")


def csv(url):
    assert "id=DCOILBRENTEU" in url
    return "observation_date,DCOILBRENTEU\n2014-01-01,.\n" + "\n".join(f"{d},{v}" for d, v in brent())


def test_it_is_worked_out_once_a_month_and_a_failed_read_keeps_the_old_result(tmp_path):
    def down(url):
        raise OSError("down")
    files(tmp_path)
    assert read_oil_shocks(tmp_path) is None
    assert sync_oil_shocks(tmp_path, get=csv, now=NOW)["status"] == "ok"
    kept = read_oil_shocks(tmp_path)
    assert kept["month"] == "2027-01" and kept["up"]["shocks"] == len(STARTS) and kept["to"] == DAYS[-1].isoformat()
    assert sync_oil_shocks(tmp_path, get=down, now=NOW)["status"] == "kept"
    assert sync_oil_shocks(tmp_path, get=down, now=NOW + timedelta(days=40)) == {"status": "error", "reason": "OSError"}
    assert read_oil_shocks(tmp_path) == kept


def test_the_page_gets_it_and_the_morning_run_makes_it(tmp_path):
    from investment_agent.market.war_board import war_view
    assert war_view(tmp_path, get=lambda u: "{}", now=NOW)["oil_group"] is None
    (tmp_path / "oil-shocks.json").write_text(json.dumps({"month": "2027-01"}), encoding="utf-8")
    assert war_view(tmp_path, get=lambda u: "{}", now=NOW)["oil_group"] == {"month": "2027-01"}
    from test_scheduler_script import lines
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "jobs.step oil-shocks-sync --data-dir $data" in l)
    guard = max(i for i in range(step) if "(Get-Date).Hour" in ls[i])
    assert "-lt 12" in ls[guard] and step - guard < 5 and "oil-shocks-sync exit=$LASTEXITCODE" in ls[step + 1]
