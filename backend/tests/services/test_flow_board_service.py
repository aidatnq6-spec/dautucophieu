import json
from datetime import date, datetime, timedelta
from decimal import Decimal

from investment_agent.market.series import SeriesStore
from investment_agent.services.flow_board import chain_board, flow_board

LAST = date(2026, 11, 20)


def store_closes(data, symbol, values, end=LAST):
    days = [end - timedelta(days=len(values) - 1 - i) for i in range(len(values))]
    SeriesStore(data / "trend-sources").upsert(f"{symbol}-1d", [(datetime.combine(d, datetime.min.time()), v) for d, v in zip(days, values)])


def snapshot(data, day, symbols):
    (data / "brief").mkdir(exist_ok=True)
    (data / "brief" / f"{day.isoformat()}.json").write_text(json.dumps({"session_date": day.isoformat(), "board": {"symbols": {
        s: {"foreign_net_bn": v} for s, v in symbols.items()}}}), encoding="utf-8")


def test_the_board_reads_closes_bars_and_the_foreign_net_of_the_session_snapshots(tmp_path):
    store_closes(tmp_path, "AAA", ["10"] * 399 + ["11"])
    store_closes(tmp_path, "BBB", ["10"] * 400)
    for i in range(6):
        snapshot(tmp_path, LAST - timedelta(days=5 - i), {"AAA": "1.5", "BBB": "-0.2"})
    bars = {"AAA": [(LAST - timedelta(days=20 - i), Decimal(11000), Decimal(9000), Decimal(10500), 1000 if i < 20 else 3000) for i in range(21)]}
    out = flow_board(tmp_path, ["AAA", "BBB", "CCC"], held={"BBB"}, bars_for=lambda s: bars.get(s, []))
    rows = {r["symbol"]: r for r in out["rows"]}
    assert rows["AAA"]["volume_ratio"] == "3.00" and rows["AAA"]["foreign_run"] == 6 and "foreign_buy_5" in rows["AAA"]["flags"]
    assert rows["BBB"]["held"] is True and rows["BBB"]["foreign_run"] == -6 and rows["CCC"]["missing"] == ["closes", "foreign_20"]
    assert out["date"] == "2026-11-20" and out["counts"]["foreign_buy_5"] == 1 and out["counts"]["foreign_sell_5"] == 1
    assert [r["symbol"] for r in out["rows"]][0] == "BBB"  # held first


def test_the_chain_board_reads_each_members_closes(tmp_path):
    store_closes(tmp_path, "AAA", [str(100 + i) for i in range(400)])
    chains = [{"id": "x", "name": "X", "symbols": ["AAA", "ZZZ"]}]
    (row,) = chain_board(tmp_path, chains, today=LAST)
    assert row["priced"] == 1 and row["no_data"] == ["ZZZ"] and row["periods"]["w1"]["n"] == 1


def foreign_session(data, day, nets, skipped=()):
    """A stored VNDirect foreign session (data/foreign): nets in tỷ đồng, a seller's figure as sales, a buyer's as purchases."""
    (data / "foreign").mkdir(exist_ok=True)
    stocks = {s: {"buy_value": str(max(v, 0) * 10**9), "sell_value": str(max(-v, 0) * 10**9), "buy_volume": "1", "sell_volume": "1"} for s, v in nets.items()}
    (data / "foreign" / f"{day.isoformat()}.json").write_text(json.dumps({"date": day.isoformat(), "source": "vndirect", "stocks": stocks,
                                                                          **({"bo_qua": list(skipped)} if skipped else {})}), encoding="utf-8")


def test_foreign_selling_focused_on_a_ticker_owner_15_12_2026(tmp_path):
    """Khối ngoại xả tập trung (owner, 15/12/2026; CGBA buổi 3 mục 2.1, HPG a third of the foreign net selling): the ticker's foreign net
    sale over the 20 newest stored sessions with figures, as a share of every net-sold ticker's; 10% or more raises the flag."""
    start = LAST - timedelta(days=21)
    foreign_session(tmp_path, start, {"AAA": 1000})  # the 21st session back: outside the window
    for i in range(1, 21):
        foreign_session(tmp_path, start + timedelta(days=i), {"AAA": -30, "BBB": -60, "CCC": 10, "DDD": -5, "ZZZ": -5})
    (tmp_path / "foreign" / f"{(LAST + timedelta(days=1)).isoformat()}.json").write_text(json.dumps({"date": "x", "thieu": True}), encoding="utf-8")
    out = flow_board(tmp_path, ["AAA", "BBB", "CCC", "DDD"], held=set(), bars_for=lambda s: [])
    rows = {r["symbol"]: r for r in out["rows"]}
    assert (rows["AAA"]["foreign_sell_share"], rows["BBB"]["foreign_sell_share"], rows["DDD"]["foreign_sell_share"]) == ("0.3", "0.6", "0.05")
    assert rows["CCC"]["foreign_sell_share"] is None  # a net buyer
    assert "foreign_sell_focus" in rows["AAA"]["flags"] and "foreign_sell_focus" not in rows["DDD"]["flags"]
    assert out["counts"]["foreign_sell_focus"] == 2
    assert out["foreign_window"] == {"from": (start + timedelta(days=1)).isoformat(), "to": (start + timedelta(days=20)).isoformat(),
                                     "sessions": 20, "total_sell_bn": "2000"}


def test_foreign_selling_share_missing_with_too_few_sessions_or_an_empty_figure(tmp_path):
    for i in range(20):
        foreign_session(tmp_path, LAST - timedelta(days=19 - i), {"AAA": -30, "BBB": -60}, skipped=("BBB",) if i == 5 else ())
    out = flow_board(tmp_path, ["AAA", "BBB"], held=set(), bars_for=lambda s: [])
    rows = {r["symbol"]: r for r in out["rows"]}
    assert rows["AAA"]["foreign_sell_share"] is not None
    assert rows["BBB"]["foreign_sell_share"] is None and "foreign_20" in rows["BBB"]["missing"]  # VNDirect left a session's figure empty
    for f in sorted((tmp_path / "foreign").iterdir())[:2]:
        f.unlink()
    out = flow_board(tmp_path, ["AAA"], held=set(), bars_for=lambda s: [])
    assert out["foreign_window"] is None and out["rows"][0]["foreign_sell_share"] is None and "foreign_20" in out["rows"][0]["missing"]


def test_the_matched_value_comes_from_the_session_snapshots_owner_27_12_2026(tmp_path):
    """Dấu chân tiền lớn (DHE Bài 01): each session's matched value over the exchange's of the same snapshot, never price times volume."""
    store_closes(tmp_path, "AAA", ["10"] * 400)
    store_closes(tmp_path, "BBB", ["10"] * 400)
    (tmp_path / "brief").mkdir()
    for i in range(21):
        day = LAST - timedelta(days=20 - i)
        symbols = {"AAA": {"value_mn": "100000" if i < 20 else "300000"}, "BBB": {"value_mn": None}}
        (tmp_path / "brief" / f"{day.isoformat()}.json").write_text(json.dumps({"board": {"status": "ok", "value_matched_bn": "10000", "symbols": symbols}}), encoding="utf-8")
    out = flow_board(tmp_path, ["AAA", "BBB"], held=set(), bars_for=lambda s: [])
    rows = {r["symbol"]: r for r in out["rows"]}
    assert (rows["AAA"]["value_bn"], rows["AAA"]["value_share"], rows["AAA"]["usual_share"]) == ("300.0", "0.0300", "0.0100")
    assert "money_unusual" in rows["AAA"]["flags"] and out["counts"]["money_unusual"] == 1 and "value_20" not in rows["AAA"]["missing"]
    assert rows["BBB"]["value_bn"] is None and "value_20" in rows["BBB"]["missing"]
