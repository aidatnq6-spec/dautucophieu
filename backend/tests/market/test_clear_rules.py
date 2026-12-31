"""Mã theo dõi theo các quy tắc có kết quả rõ (spec 2026-12-27-quy-tac-ro-design.md)."""

import math
from datetime import date, datetime, timedelta, timezone

import pytest

from investment_agent.domain.rule_checks import COMPARED, RULES, STATES, _moments, matches_now
from investment_agent.market.clear_rules import BY_CANDLE, FOLDER, board_before, board_changes, clear_rules, own_worse, rules_board, save_board, ticker_candles, ticker_rules
from investment_agent.market.price_history import PriceHistoryStore


def weekdays(n: int, last: date = date(2026, 12, 25)) -> list[str]:
    out = []
    while len(out) < n:
        if last.weekday() < 5:
            out.append(last.isoformat())
        last -= timedelta(days=1)
    return out[::-1]


def bars(close: list[float]) -> dict:
    n = len(close)
    return {"days": weekdays(n), "close": close, "high": [c * (1.01 + (i % 7) / 500) for i, c in enumerate(close)], "low": [c * (0.99 - (i % 5) / 500) for i, c in enumerate(close)],
            "volume": [1000.0 * (1 + (i * 7 % 13) / 4) for i in range(n)], "value": [math.inf] * n}


def told(rule, verdicts, gaps, **kw):
    return {"id": rule, "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": rule, "verdict": verdicts[0], **kw, "h": {h: {"verdict": v, "gap": g} for h, v, g in zip(("20", "60"), verdicts, gaps)}}


def test_only_clear_rules_count_and_their_side_is_what_was_measured():
    got = clear_rules({"rules": [told("week_down", ("yes", "yes"), (-0.01, -0.02)), told("week_far", ("none", "opposite"), (0.01, 0.03)), told("old_low", ("yes", "opposite"), (-0.01, 0.01)),
                                 told("ma20_below", ("none", "few"), (-0.01, None)), told("index_dow_up", ("yes", "yes"), (0.01, 0.01), scope="index")]})
    assert {k: (v["way"], v["gaps"], v["state"]) for k, v in got.items()} == {"week_down": ("worse", {"20": -0.01, "60": -0.02}, True), "week_far": ("better", {"60": 0.03}, False)}
    assert clear_rules(None) == {}


def test_a_rule_added_after_the_count_was_measured_is_told_but_not_counted():
    """MANY_OWN was measured with the rules of the first course only (owner, 28/12/2026)."""
    rules = clear_rules({"rules": [told("week_down", ("yes", "yes"), (-0.01, -0.02)), told("rsi_d40_lost", ("yes", "none"), (-0.01, -0.01), lesson="Cao cấp, Bài 01"),
                                   told("rsi_low", ("opposite", "none"), (-0.01, -0.01), lesson="Ngoài khóa")]})
    assert {k: v["counted"] for k, v in rules.items()} == {"week_down": True, "rsi_d40_lost": False, "rsi_low": False}
    assert own_worse({"S": list(rules)}, rules) == {"S": ["week_down"]}


def test_a_rule_no_longer_clear_in_the_later_period_says_so_and_still_counts():
    def since(a, b):
        return {"periods": {"since": {"20": {"verdict": a}, "60": {"verdict": b}}}}
    rules = {"rules": [told("week_down", ("yes", "yes"), (-0.01, -0.02), **since("none", "none")), told("ma20_below", ("yes", "yes"), (-0.01, -0.02), **since("none", "yes")),
                       told("death", ("yes", "none"), (-0.01, -0.02), **since("none", "yes")), told("low_near", ("yes", "none"), (-0.01, 0.0), **since("few", "none")),
                       told("macd_neg_down", ("yes", "yes"), (-0.01, -0.02))]}
    got = clear_rules({"split": "2021-07-01", **rules})
    # only the horizons at which it is clear are asked; too few times is not "no longer clear"; a result kept before the split says nothing
    assert {k: v["faded_from"] for k, v in got.items()} == {"week_down": "2021-07-01", "ma20_below": None, "death": "2021-07-01", "low_near": None, "macd_neg_down": None}
    assert own_worse({"S": list(got)}, got) == {"S": list(got)}
    assert {v["faded_from"] for v in clear_rules(rules).values()} == {None}


def test_the_lists_name_real_rules():
    assert (STATES | COMPARED | BY_CANDLE) <= {r["id"] for r in RULES if r["scope"] == "stocks"}


@pytest.mark.parametrize("cut", [400, 463, 517, 588, 600])
def test_a_ticker_matches_now_what_the_measurement_said_of_that_session(cut):
    close = [100 + i * 0.03 + 14 * math.sin(i / 17) + 5 * math.sin(i / 5) for i in range(600)]
    whole = bars(close)
    part = {k: v[:cut] for k, v in whole.items()}
    now, then = matches_now(part, week_over=False), _moments(whole, at=cut - 1)
    daily = {k for k in STATES if not k.startswith("week")}
    assert daily & now.keys() == {k for k in daily if cut - 1 in then.get(k, [])}
    assert "usual" not in now and all(now[k] == 0 for k in now if k in STATES)
    assert now["ma20_below" if close[cut - 1] < sum(close[cut - 20:cut]) / 20 else "ma20_above"] == 0


def test_an_event_tells_how_many_sessions_ago_and_a_finished_week_is_read():
    fall = [100.0 + i * 0.1 for i in range(300)] + [129 - 2 * i for i in range(1, 11)]
    got = matches_now(bars(fall), week_over=True)
    assert got["ma20_lost_neg" if "ma20_lost_neg" in got else "ma20_lost_pos"] == 9 and got["week_ma10_lost"] in (0, 5)
    assert matches_now(bars([100.0] * 100), week_over=True) == {}


def test_a_candle_is_scaled_to_the_adjusted_close_and_missing_ones_are_not_made_up():
    days = weekdays(320)
    closes, charted = [(d, 50.0) for d in days], [{"t": d, "o": "100", "h": "110", "l": "95", "c": "100", "v": 7} for d in days[10:-1]]
    series, whole = ticker_candles(closes, charted, [(date.fromisoformat(days[-1]), 102.0, 98.0, 100.0, 9)])
    assert whole and len(series["close"]) == 310 and (series["high"][0], series["low"][0], series["volume"][0]) == (pytest.approx(55), pytest.approx(47.5), 7)
    assert (series["high"][-1], series["volume"][-1]) == (pytest.approx(51), 9)
    series, whole = ticker_candles(closes, charted, [])
    assert not whole and len(series["close"]) == 320 and series["high"] == series["close"]


def test_the_board_names_what_it_could_not_read(tmp_path):
    store, days = PriceHistoryStore(tmp_path), weekdays(320)
    for symbol, closes in {"DWN": [[d, str(200 - i * 0.3)] for i, d in enumerate(days)], "NEW": [[d, "10"] for d in days[-40:]], "OLD": [[d, "10"] for d in days[:-3]]}.items():
        store.save(symbol, {"closes": closes})
    checks = {"month": "2026-12", "rules": [told("ma50_below", ("yes", "yes"), (-0.01, -0.02)), told("high_loud", ("yes", "none"), (0.01, 0.0)), told("middle_high", ("yes", "none"), (0.01, 0.0))]}
    out = rules_board(tmp_path, ["DWN", "NEW", "OLD", "NONE"], lambda s: [], checks, datetime(2026, 12, 27, 9, tzinfo=timezone(timedelta(hours=7))))
    assert (out["date"], out["short"], out["no_candles"], out["missing"], out["compared"]) == ("2026-12-25", ["NEW"], ["DWN"], ["OLD", "NONE"], ["middle_high"])
    assert [(r["symbol"], r["thin"], r["matches"]) for r in out["rows"]] == [("DWN", None, [{"id": "ma50_below", "ago": 0, "on": "2026-12-25"}])]
    assert out["rules"]["ma50_below"]["matched"] == 1 and out["rules"]["ma50_below"]["common"] is False
    assert rules_board(tmp_path, ["NONE"], lambda s: [], None, datetime(2026, 12, 27, 9, tzinfo=timezone(timedelta(hours=7))))["rows"] == []


def board(day, rows, rules=("ma50_below", "high_loud", "death"), no_candles=()):
    return {"date": day, "month": "2026-12", "rules": {r: {} for r in rules}, "no_candles": list(no_candles),
            "rows": [{"symbol": s, "matches": [{"id": i, "ago": 0, "on": on} for i, on in m.items()]} for s, m in rows.items()]}


def test_what_came_and_went_since_the_board_before(tmp_path):
    assert board_before(tmp_path, "2026-12-25") is None and board_changes(board("2026-12-25", {}), None) is None
    first = board("2026-12-24", {"AAA": {"death": "2026-12-01"}, "BBB": {"ma50_below": "2026-12-24", "death": "2026-10-01"}, "CCC": {}}, no_candles=["CCC"])
    assert save_board(tmp_path, first) == "ok"
    now = board("2026-12-25", {"AAA": {"ma50_below": "2026-12-25", "death": "2026-12-01"}, "BBB": {"high_loud": "2026-12-25"}, "CCC": {"high_loud": "2026-12-25", "death": "2026-12-25"},
                               "NEW": {"ma50_below": "2026-12-25"}})
    save_board(tmp_path, now)
    before = board_before(tmp_path, "2026-12-25")
    assert before["date"] == "2026-12-24"
    # the event that only grew old (BBB, death) is not gone; NEW was not on the board; CCC had no candles for high_loud
    assert board_changes(now, before) == {"since": "2026-12-24", "came": {"ma50_below": ["AAA"], "high_loud": ["BBB"], "death": ["CCC"]}, "gone": {"ma50_below": ["BBB"]}}


def test_a_rule_new_this_month_is_no_change_and_an_empty_board_is_not_kept(tmp_path):
    save_board(tmp_path, board("2026-12-24", {"AAA": {}}, rules=("death",)))
    assert board_changes(board("2026-12-25", {"AAA": {"ma50_below": "2026-12-25"}}), board_before(tmp_path, "2026-12-25"))["came"] == {}
    assert save_board(tmp_path, board("2026-12-25", {})) == "nothing"
    (tmp_path / FOLDER / "2026-12-23.json").write_text("{", encoding="utf-8")
    assert board_before(tmp_path, "2026-12-24") is None


def test_the_nightly_step_prints_counts_only(tmp_path, capsys, monkeypatch):
    import json

    from investment_agent.cli import main
    (tmp_path / "market-symbols.txt").write_text("DWN\n", encoding="utf-8")
    PriceHistoryStore(tmp_path).save("DWN", {"closes": [[d, str(200 - i * 0.3)] for i, d in enumerate(weekdays(320))]})
    (tmp_path / "rule-checks.json").write_text(json.dumps({"month": "2026-12", "rules": [told("ma50_below", ("yes", "yes"), (-0.01, -0.02))]}), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["cli", "clear-rules-save", "--data-dir", str(tmp_path)])
    assert main() == 0
    out = capsys.readouterr().out
    assert json.loads(out) == {"status": "ok", "date": "2026-12-25", "rules": 1, "tickers": 1, "short": 0, "missing": 0} and "DWN" not in out
    assert json.loads((tmp_path / FOLDER / "2026-12-25.json").read_text(encoding="utf-8"))["rows"] == {"DWN": ["ma50_below"]}


def test_one_ticker_is_told_beside_the_watched_list(tmp_path):
    store, days, now = PriceHistoryStore(tmp_path), weekdays(320), datetime(2026, 12, 27, 9, tzinfo=timezone(timedelta(hours=7)))
    fall = [[d, str(200 - i * 0.3)] for i, d in enumerate(days)]
    for symbol, closes in {**{f"W{i:02}": fall for i in range(10)}, "OFF": fall, "NEW": fall[-40:], "OLD": fall[:-3]}.items():
        store.save(symbol, {"closes": closes})
    checks = {"month": "2026-12", "rules": [told("ma50_below", ("yes", "yes"), (-0.01, -0.02))]}
    board = rules_board(tmp_path, [f"W{i:02}" for i in range(10)], lambda s: [], checks, now)
    of = lambda s: ticker_rules(tmp_path, s, lambda _: [], checks, now, board)  # noqa: E731
    assert of("W00")["matches"] == of("OFF")["matches"] == [{"id": "ma50_below", "ago": 0, "on": "2026-12-25"}]
    assert of("OFF")["rules"]["ma50_below"]["common"] is True and of("OFF")["rules"]["ma50_below"]["matched"] == 10 and of("OFF")["candles"] is False
    assert [of(s)["reason"] for s in ("NEW", "OLD", "NONE")] == ["short", "no_price", "no_price"]
    assert ticker_rules(tmp_path, "OFF", lambda _: [], None, now, rules_board(tmp_path, [], lambda s: [], None, now)) == {"reason": "no_checks"}


def test_a_tickers_own_worse_rules_leave_out_the_shared_and_the_better_ones():
    rules = {i: {"way": way, "counted": True} for i, way in (("a", "worse"), ("b", "worse"), ("c", "better"))}
    matched = {f"S{i}": ["a"] for i in range(5)} | {f"T{i}": [] for i in range(4)} | {"X": ["b", "c", "gone"]}
    assert own_worse(matched, rules) == {f"S{i}": [] for i in range(5)} | {f"T{i}": [] for i in range(4)} | {"X": ["b"]}  # half of ten match a
    assert own_worse({"S": ["a"], "T": ["a"]}, rules) == {"S": ["a"], "T": ["a"]}  # too few tickers to call it shared


def test_only_five_worse_rules_of_its_own_put_a_ticker_first(tmp_path, monkeypatch):
    from investment_agent.market import clear_rules as module
    store = PriceHistoryStore(tmp_path)
    for i, symbol in enumerate(("AAA", "BBB", "CCC", "DDD")):
        store.save(symbol, {"closes": [[d, str(100 + i)] for d in weekdays(320)]})
    six = ["ma20_below", "ma50_below", "ma200_below", "macd_neg_down", "low_near", "room_narrow"]
    count = {100.0: 0, 101.0: 4, 102.0: 5, 103.0: 6}
    monkeypatch.setattr(module, "matches_now", lambda b, week_over: dict.fromkeys(six[:count[b["close"][-1]]], 0))
    checks = {"month": "2026-12", "rules": [told(r, ("yes", "yes"), (-0.01, -0.02)) for r in six]}
    out = rules_board(tmp_path, ["AAA", "BBB", "CCC", "DDD"], lambda s: [], checks, datetime(2026, 12, 27, 9, tzinfo=timezone(timedelta(hours=7))))
    assert [r["symbol"] for r in out["rows"]] == ["DDD", "CCC", "AAA", "BBB"]


def stored(tmp_path, symbols):
    close = [100 + i * 0.03 + 14 * math.sin(i / 17) for i in range(300)]
    for k, s in enumerate(symbols):
        PriceHistoryStore(tmp_path).save(s, {"closes": [[d, str(round(c + k, 2))] for d, c in zip(weekdays(300), close)]})


def test_a_tickers_rules_are_worked_out_again_only_when_its_prices_change(tmp_path, monkeypatch):
    """The whole list takes over ten seconds, close to where the web gives up (owner, 31/12/2026)."""
    from investment_agent.market import clear_rules as module
    ran = []
    monkeypatch.setattr(module, "matches_now", lambda b, *, week_over: ran.append((b["close"][0], week_over)) or matches_now(b, week_over=week_over))
    module.forget_matches()
    stored(tmp_path, ["AAA", "BBB"])
    checks = {"month": "2026-12", "rules": [told("ma20_below", ("yes", "yes"), (-0.01, -0.02)), told("ma20_above", ("yes", "yes"), (0.01, 0.02))]}
    friday = datetime(2026, 12, 25, 9, tzinfo=timezone(timedelta(hours=7)))

    def board(now=friday):
        return rules_board(tmp_path, ["AAA", "BBB"], lambda s: [], checks, now)
    first = board()
    assert len(ran) == 2 and board() == first and len(ran) == 2
    record = PriceHistoryStore(tmp_path).read("AAA")
    record["closes"][-1][1] = "200"
    PriceHistoryStore(tmp_path).save("AAA", record)
    changed = board()
    assert len(ran) == 3 and changed["rows"][0]["close"] == 200 and changed["rows"][1] == first["rows"][1]
    board(friday + timedelta(hours=8))  # the week is over from 15:00 on Friday
    assert [w for _, w in ran[3:]] == [True, True]
    changed["rows"][0]["matches"].clear()
    assert board(friday + timedelta(hours=8))["rows"][0]["matches"]


def test_two_readers_at_once_work_the_rules_out_once(tmp_path, monkeypatch):
    import time
    from concurrent.futures import ThreadPoolExecutor

    from investment_agent.market import clear_rules as module
    ran = []

    def slow(b, *, week_over):
        ran.append(1)
        time.sleep(0.05)
        return {"ma20_below": 0}
    monkeypatch.setattr(module, "matches_now", slow)
    module.forget_matches()
    stored(tmp_path, ["AAA", "BBB", "CCC"])
    checks = {"month": "2026-12", "rules": [told("ma20_below", ("yes", "yes"), (-0.01, -0.02))]}
    with ThreadPoolExecutor(3) as pool:
        boards = list(pool.map(lambda _: rules_board(tmp_path, ["AAA", "BBB", "CCC"], lambda s: [], checks, datetime(2026, 12, 25, 9, tzinfo=timezone.utc)), range(3)))
    module.forget_matches()
    assert len(ran) == 3 and boards[0] == boards[1] == boards[2]
