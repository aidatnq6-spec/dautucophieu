import json
from datetime import date, datetime, timedelta, timezone

import httpx
import pytest

from investment_agent.market.rule_checks import read_rule_checks, sync_rule_checks
from investment_agent.market.series import SeriesStore

NOW = datetime(2026, 12, 28, 2, tzinfo=timezone.utc)
DAYS = [date(2022, 1, 3) + timedelta(days=i) for i in range(400)]


def seed(tmp_path, tickers=("AAA", "BBB", "CCC", "DDD", "EEE")):
    (tmp_path / "index-groups.json").write_text(json.dumps({"groups": {"VN100": list(tickers)}, "group_sources": {"VN100": {"effective": "2026-08-03"}}}), encoding="utf-8")
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(1000 + i % 9)) for i, d in enumerate(DAYS)])


def candles(url, *, volume=1e6):
    return json.dumps({"data": [{"date": d.isoformat(), "adClose": 20 + i % 7, "adHigh": 21 + i % 7, "adLow": 19 + i % 7, "nmVolume": volume, "nmValue": 2e10} for i, d in enumerate(DAYS)][::-1]})


def test_the_results_are_kept_and_the_candles_are_not(tmp_path):
    seed(tmp_path)
    asked = []
    out = sync_rule_checks(tmp_path, get=lambda u: asked.append(u) or candles(u), now=NOW, sleep=lambda s: None)
    assert out == {"status": "ok", "month": "2026-12", "tickers": 5, "failed": {}} and len(asked) == 5 and all("adClose" in u for u in asked)
    kept = read_rule_checks(tmp_path)
    assert (kept["month"], kept["tickers"], kept["missing"], kept["group_as_of"]) == ("2026-12", 5, 0, "2026-08-03")
    assert (kept["from"], kept["to"], kept["index_from"]) == ("2022-01-03", DAYS[-1].isoformat(), "2022-01-03")
    assert kept["rules"][0]["id"] == "burst_chase" and [s["id"] for s in kept["strategies"]][:4] == ["hold", "not_down", "only_up", "ma20"]
    assert kept["split"] == "2021-07-01" and kept["rules"][0]["periods"]["before"]["20"]["n"] == 0  # these candles start in 2022
    assert kept["recent_from"] == "2016-01-01" and [s["id"] for s in kept["recent"]] == [s["id"] for s in kept["strategies"]]
    assert [p.name for p in tmp_path.glob("*rule*")] == ["rule-checks.json"]


def test_a_month_is_read_once(tmp_path):
    seed(tmp_path)
    sync_rule_checks(tmp_path, get=candles, now=NOW, sleep=lambda s: None)
    never = lambda u: pytest.fail("asked again")  # noqa: E731
    assert sync_rule_checks(tmp_path, get=never, now=NOW + timedelta(days=2), sleep=lambda s: None)["status"] == "kept"
    # 31/12 at 18:00 UTC is already January in Vietnam
    assert sync_rule_checks(tmp_path, get=candles, now=datetime(2026, 12, 31, 18, tzinfo=timezone.utc), sleep=lambda s: None)["month"] == "2027-01"


def test_too_many_tickers_lost_keeps_the_last_result(tmp_path):
    seed(tmp_path)

    def get(url):
        if "AAA" in url or "BBB" in url:
            raise httpx.ConnectTimeout("no")
        return candles(url)
    out = sync_rule_checks(tmp_path, get=get, now=NOW, sleep=lambda s: None)
    assert out["status"] == "error" and out["failed"] == {"ConnectTimeout": 2} and read_rule_checks(tmp_path) is None


def test_one_ticker_lost_is_counted(tmp_path):
    seed(tmp_path, tickers=[f"T{i:02d}" for i in range(10)])

    def get(url):
        if "T03" in url:
            raise httpx.ConnectTimeout("no")
        return candles(url)
    assert sync_rule_checks(tmp_path, get=get, now=NOW, sleep=lambda s: None)["status"] == "ok"
    assert (read_rule_checks(tmp_path)["tickers"], read_rule_checks(tmp_path)["missing"]) == (9, 1)


def test_without_the_group_or_the_index_nothing_is_asked(tmp_path):
    out = sync_rule_checks(tmp_path, get=lambda u: pytest.fail("asked"), now=NOW, sleep=lambda s: None)
    assert out["status"] == "error" and out["reason"] == "no_group"
    seed(tmp_path)
    (tmp_path / "trend-sources" / "VNINDEX-1d.json").unlink()
    assert sync_rule_checks(tmp_path, get=lambda u: pytest.fail("asked"), now=NOW, sleep=lambda s: None)["reason"] == "no_index"


def test_the_command_runs_it(tmp_path, capsys, monkeypatch):
    from investment_agent.cli import main, rule_checks_sync
    seed(tmp_path)
    assert rule_checks_sync(tmp_path, get=candles, now=NOW, sleep=lambda s: None) == 0 and json.loads(capsys.readouterr().out)["status"] == "ok"
    seen = {}
    monkeypatch.setattr("investment_agent.cli.rule_checks_sync", lambda data_dir: seen.setdefault("at", data_dir) and 0)
    monkeypatch.setattr("sys.argv", ["cli", "rule-checks-sync", "--data-dir", str(tmp_path)])
    assert main() == 0 and seen == {"at": tmp_path}
