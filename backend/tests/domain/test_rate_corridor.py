"""Hành lang lãi suất điều hành (MAI buổi 3, owner 19/12/2026): the overnight interbank rate against the refinancing rate, tight from 10 of the
last 20 sessions above it. Made-up figures."""

from datetime import date, timedelta

from investment_agent.domain.rate_corridor import corridor

D = [date(2026, 11, 2) + timedelta(days=i) for i in range(30)]


def rate(value, decided="2023-06-16", applied="2023-06-19"):
    return {"value": value, "decision": "1/QĐ-NHNN", "decided": decided, "applied": applied}


def run(over, total=20, **more):
    on = [(D[i], "5" if i < over else "4.5") for i in range(total)]
    return corridor(**{"refinancing": [rate("4.5")], "discount": [rate("3")], "reserve": [], "on": on, "w1": [], "m1": [], "omo": [], **more})


def test_ten_of_the_last_twenty_sessions_above_the_ceiling_is_tight():
    assert run(10)["nhan"] == "căng thẳng" and run(9)["nhan"] == "chưa căng thẳng"
    assert (run(10)["so_phien_vuot"], run(10)["so_phien"]) == (10, 20)  # a rate at the ceiling is not above it
    few = run(10, total=19)
    assert few["nhan"] is None and few["ly_do_nhan"] == "Cần 20 phiên có cả lãi suất qua đêm và trần, kho có 19"


def test_each_session_meets_the_ceiling_in_force_that_day():
    out = run(0, refinancing=[rate("4.5"), rate("4", decided="2026-11-10", applied="2026-11-12")])
    by_day = {r["ngay"]: r for r in out["cac_phien"]}
    assert by_day["2026-11-11"]["vuot"] is False and by_day["2026-11-12"]["tran"] == "4" and by_day["2026-11-12"]["chenh"] == "0.5"
    assert out["tran"]["value"] == "4" and out["nhan"] == "căng thẳng"


def test_a_date_before_its_own_decision_is_said_and_the_decision_day_is_used():
    out = run(0, refinancing=[rate("4.5", decided="2026-11-06", applied="2026-03-19")])
    assert out["tran"]["ngay_lech"] is True and out["cac_phien"][0]["ngay"] == "2026-11-06"
    assert run(0)["tran"]["ngay_lech"] is False


def test_the_floor_is_the_last_bill_sale_and_missing_without_one():
    repo = {"kind": "repo", "term_days": 7, "volume": "100", "rate": "4.5"}
    sessions = [{"date": "2026-11-13", "rows": [repo, {**repo, "kind": "bill", "volume": "0", "rate": "0"}]}]
    out = run(0, omo=sessions)
    assert out["san"] is None and out["ly_do_san"] == "Kho OMO từ 13/11/2026 không có phiên bán tín phiếu nào nên chưa có sàn"
    assert out["omo"] == {"ngay": "2026-11-13", "lai_suat": "4.5"}
    out = run(0, omo=[*sessions, {"date": "2026-11-16", "rows": [{**repo, "kind": "bill", "rate": "3.1", "term_days": 28}]}])
    assert out["san"] == {"ngay": "2026-11-16", "lai_suat": "3.1"} and out["omo"]["ngay"] == "2026-11-13"
    assert run(0)["ly_do_san"] == "Chưa có phiên OMO nào trong kho"


def test_each_term_counts_its_sessions_above_the_ceiling():
    out = run(3, m1=[(D[0], "7"), (D[1], "8"), (D[2], "4")])
    assert out["cac_ky_han"] == [{"ky_han": "Qua đêm", "ngay": D[19].isoformat(), "lai_suat": "4.5", "chenh": "0", "so_phien": 20, "so_phien_vuot": 3},
                                 {"ky_han": "1 tháng", "ngay": D[2].isoformat(), "lai_suat": "4", "chenh": "-0.5", "so_phien": 3, "so_phien_vuot": 2}]


def test_no_refinancing_rate_stored_says_so():
    assert run(0, refinancing=[]) == {"ly_do": "Chưa có lãi suất tái cấp vốn trong kho"}
