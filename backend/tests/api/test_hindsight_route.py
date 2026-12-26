from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.domain.hindsight import lesson
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path, clock, repo=True):
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock,
                     personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()) if repo else None, data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def test_hindsight_reads_the_ledger_and_stored_closes(tmp_path):
    store = SeriesStore(tmp_path / "trend-sources")
    store.upsert("FPT-1d", [(datetime(2026, 1, 1) + timedelta(days=i), "50" if i < 100 else "60") for i in range(380)])
    store.upsert("VNINDEX-1d", [(datetime(2026, 1, 1) + timedelta(days=i), "1000") for i in range(380)])
    clock = Clock()  # 15/01/2027
    c = client(tmp_path, clock)
    call(c, clock, "POST", "/internal/ledger/events", {"event": {"event_id": "d1", "type": "deposit", "effective_at": "2026-02-02", "sequence": 0,
                                                                 "amount": "100000000"}, "expected_version": 0, "request_id": "l1"})
    call(c, clock, "POST", "/internal/ledger/events", {"event": {"event_id": "b1", "type": "buy", "effective_at": "2026-02-03", "sequence": 0,
                                                                 "security_id": "FPT", "quantity": 100, "price": "50000", "fee": "0", "tax": "0"},
                                                       "expected_version": 1, "request_id": "l2"})
    out = call(c, clock, "GET", "/internal/hindsight").json()
    buy = out["trades"][0]
    assert buy["symbol"] == "FPT" and buy["horizons"]["3"]["change"] == "0.2000" and buy["horizons"]["12"]["status"] == "not_yet"
    assert out["threshold"] == "0.30" and out["biases"]["disposition"]["enough"] is False


def test_without_personal_store_hindsight_is_unavailable(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock, repo=False), clock, "GET", "/internal/hindsight").status_code == 503


def test_the_owners_own_lesson_needs_five_past_holds():
    four = [{"held_on": True, "change": "-0.1000"}] * 4
    assert lesson(four) is None
    five = four + [{"held_on": True, "change": "0.0500"}, {"held_on": False, "change": "-0.5"}]
    assert lesson(five) == "5 lần trước bạn giữ tiếp sau khi điều kiện bị phá; so với bán ngay lúc báo đầu, trung bình −7,0% (đã xảy ra, không phải dự báo)."


def test_tickers_only_in_the_opening_balance_get_their_closes(tmp_path):
    store = SeriesStore(tmp_path / "trend-sources")
    store.upsert("HPG-1d", [(datetime(2026, 1, 1) + timedelta(days=i), "30" if i < 10 else "18") for i in range(380)])
    clock = Clock()
    c = client(tmp_path, clock)
    call(c, clock, "POST", "/internal/ledger/events", {"event": {"event_id": "o1", "type": "opening_balance", "effective_at": "2026-01-02",
                                                                 "sequence": 0, "cash": "10000000",
                                                                 "positions": [{"security_id": "HPG", "quantity": 100, "total_cost": "3000000"}]},
                                                       "expected_version": 0, "request_id": "l1"})
    out = call(c, clock, "GET", "/internal/hindsight").json()
    assert [h["symbol"] for h in out["loss_holds"]] == ["HPG"]  # 18 against the close of 30 on the opening day: down 40%


def test_hindsight_carries_the_pyramid_of_each_period_with_two_buys(tmp_path):
    store = SeriesStore(tmp_path / "trend-sources")
    store.upsert("FPT-1d", [(datetime(2026, 2, 1) + timedelta(days=i), "50" if i < 10 else "60") for i in range(60)])
    clock = Clock()
    c = client(tmp_path, clock)
    call(c, clock, "POST", "/internal/ledger/events", {"event": {"event_id": "d1", "type": "deposit", "effective_at": "2026-02-01", "sequence": 0,
                                                                 "amount": "100000000"}, "expected_version": 0, "request_id": "l1"})
    for i, (day, qty, price) in enumerate((("2026-02-02", 100, "50000"), ("2026-02-20", 300, "60000"))):
        call(c, clock, "POST", "/internal/ledger/events", {"event": {"event_id": f"b{i}", "type": "buy", "effective_at": day, "sequence": 0,
                                                                     "security_id": "FPT", "quantity": qty, "price": price, "fee": "0", "tax": "0"},
                                                           "expected_version": i + 1, "request_id": f"l{i + 2}"})
    out = call(c, clock, "GET", "/internal/hindsight").json()["pyramids"]
    assert out["rows"][0]["key"] == "FPT@2026-02-02" and out["rows"][0]["label"] == "inverted"
    assert out["summary"]["counts"] == {"upright": 0, "inverted": 1, "mixed": 0}


def test_a_second_buy_in_loss_is_told_before_and_after(tmp_path):
    store = SeriesStore(tmp_path / "trend-sources")
    store.upsert("HPG-1d", [(datetime(2026, 1, 1) + timedelta(days=i), "20" if i < 100 else "15") for i in range(380)])
    clock = Clock()  # 15/01/2027
    c = client(tmp_path, clock)
    trade = {"type": "buy", "sequence": 0, "security_id": "HPG", "quantity": 100, "fee": "0", "tax": "0"}
    for i, e in enumerate([{"event_id": "d1", "type": "deposit", "effective_at": "2026-02-02", "sequence": 0, "amount": "100000000"},
                           {**trade, "event_id": "b1", "effective_at": "2026-02-03", "price": "20000"}, {**trade, "event_id": "b2", "effective_at": "2026-06-03", "price": "15000"}]):
        call(c, clock, "POST", "/internal/ledger/events", {"event": e, "expected_version": i, "request_id": f"l{i}"})
    flag = call(c, clock, "GET", "/internal/buy-check/HPG/1500000").json()["flags"][0]
    assert (flag["kind"], flag["nth"], flag["loss"], flag["thesis"]["state"]) == ("average_down", 2, "-0.1429", "none")  # 15 against 17,5
    downs = call(c, clock, "GET", "/internal/hindsight").json()["average_downs"]
    assert [(r["date"], r["loss"]) for r in downs["rows"]] == [("2026-06-03", "-0.2500")] and downs["unexplained"] == 1
