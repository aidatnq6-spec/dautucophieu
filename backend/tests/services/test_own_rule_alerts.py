"""Nhắc nhiều quy tắc xấu riêng (spec 2026-12-27-quy-tac-ro-design.md)."""

from investment_agent.market.clear_rules import save_board
from investment_agent.services.own_rule_alerts import check_own_rules

IDS = ["ma20_below", "ma50_below", "ma200_below", "macd_neg_down", "low_near", "room_narrow"]
CHECKS = {"month": "2026-12", "rules": [{"id": i, "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": f"quy tắc {i}", "verdict": "yes",
                                          "h": {h: {"verdict": "yes", "gap": -0.01} for h in ("20", "60")}} for i in IDS]}


def evening(tmp_path, day, counts, no_candles=()):
    save_board(tmp_path, {"date": day, "month": "2026-12", "rules": dict.fromkeys(IDS, {}), "no_candles": list(no_candles),
                          "rows": [{"symbol": s, "matches": [{"id": i} for i in IDS[:n]]} for s, n in counts.items()]})


def quiet_evenings(tmp_path, counts, n=20):
    for d in range(1, n + 1):
        evening(tmp_path, f"2026-11-{d:02}", counts)


def run(tmp_path, sent, ok=True, held=("AAA", "BBB")):
    return check_own_rules(tmp_path, held=set(held), checks=CHECKS, send=lambda text: sent.append(text) or ok)


def test_the_first_evening_only_records_and_an_arrival_on_a_held_ticker_is_told_once(tmp_path):
    sent = []
    assert run(tmp_path, sent)["status"] == "nothing"
    quiet_evenings(tmp_path, {"AAA": 4, "BBB": 6, "CCC": 0}, n=19)
    evening(tmp_path, "2026-12-01", {"AAA": 4, "BBB": 6, "CCC": 0})
    assert run(tmp_path, sent) == {"status": "baseline", "new": 0, "sent": False}
    evening(tmp_path, "2026-12-02", {"AAA": 5, "BBB": 6, "CCC": 6})
    assert run(tmp_path, sent) == {"status": "ok", "new": 1, "sent": True}
    assert "AAA: 5 quy tắc" in sent[0] and "BBB" not in sent[0] and "CCC" not in sent[0] and "quy tắc low_near" in sent[0]
    assert "02/12/2026" in sent[0] and "không phải lệnh bán" in sent[0]
    assert "vừa chạm mức này" in sent[0] and "0,8 điểm %" in sent[0] and "trước 7/2021 thì chưa rõ" in sent[0]
    assert run(tmp_path, sent)["status"] == "kept" and len(sent) == 1  # the same session again
    evening(tmp_path, "2026-12-03", {"AAA": 4, "BBB": 6, "CCC": 6})
    run(tmp_path, sent)
    evening(tmp_path, "2026-12-04", {"AAA": 6, "BBB": 6, "CCC": 6})
    assert run(tmp_path, sent)["new"] == 0 and len(sent) == 1  # back within twenty evenings


def test_it_is_told_again_after_twenty_quiet_evenings(tmp_path):
    sent = []
    evening(tmp_path, "2026-11-01", {"AAA": 6})
    for d in range(1, 21):
        evening(tmp_path, f"2026-12-{d:02}", {"AAA": 1})
    evening(tmp_path, "2026-12-21", {"AAA": 5})
    assert run(tmp_path, sent)["sent"] is True


def test_a_note_telegram_did_not_take_is_tried_again_while_the_ticker_is_still_there(tmp_path):
    sent = []
    quiet_evenings(tmp_path, {"AAA": 1, "BBB": 1})
    evening(tmp_path, "2026-12-02", {"AAA": 5, "BBB": 5})
    assert run(tmp_path, sent, ok=False) == {"status": "ok", "new": 2, "sent": False}
    evening(tmp_path, "2026-12-03", {"AAA": 5, "BBB": 2})
    assert run(tmp_path, sent) == {"status": "ok", "new": 1, "sent": True} and "AAA" in sent[1] and "BBB" not in sent[1]
    assert run(tmp_path, sent)["status"] == "kept"


def test_a_ticker_new_to_the_list_or_without_candles_before_is_not_an_arrival(tmp_path):
    sent = []
    for d in range(1, 21):
        evening(tmp_path, f"2026-11-{d:02}", {"AAA": 1, "CCC": 0}, no_candles=["AAA"])
    evening(tmp_path, "2026-12-02", {"AAA": 5, "BBB": 5, "CCC": 0})
    assert run(tmp_path, sent)["new"] == 0 and sent == []


def test_nothing_is_told_before_twenty_earlier_evenings_are_kept(tmp_path):
    sent = []
    quiet_evenings(tmp_path, {"AAA": 1}, n=19)
    evening(tmp_path, "2026-12-02", {"AAA": 6})
    assert run(tmp_path, sent) == {"status": "baseline", "new": 0, "sent": False} and sent == []


def test_a_note_too_long_for_telegram_names_the_tickers_and_leaves_the_rules_out(tmp_path):
    sent, many = [], [f"T{i:02}" for i in range(45)]
    quiet_evenings(tmp_path, dict.fromkeys(many, 1))
    evening(tmp_path, "2026-12-02", dict.fromkeys(many, 5) | {f"Z{i:02}": 0 for i in range(60)})
    assert run(tmp_path, sent, held=many)["sent"] is True
    assert len(sent[0]) <= 4096 and "T44: 5 quy tắc" in sent[0] and "low_near" not in sent[0]


def test_the_note_marks_the_rules_no_longer_clear_and_counts_them_the_same(tmp_path):
    part = {h: {"verdict": "none"} for h in ("20", "60")}
    checks = {"month": "2026-12", "split": "2021-07-01", "rules": [r | ({"periods": {"since": part}} if r["id"] in IDS[:2] else {}) for r in CHECKS["rules"]]}
    sent = []
    quiet_evenings(tmp_path, {"AAA": 1, "BBB": 1})
    evening(tmp_path, "2026-12-02", {"AAA": 5, "BBB": 1})
    assert check_own_rules(tmp_path, held={"AAA"}, checks=checks, send=lambda text: sent.append(text) or True)["new"] == 1
    lines = sent[0].split("\n")
    assert "• AAA: 5 quy tắc, 2 không còn rõ từ 7/2021" in lines
    assert "   – quy tắc ma20_below (không còn rõ từ 7/2021)" in lines and "   – quy tắc low_near" in lines
    assert "phần lớn vẫn cùng chiều nhưng nhẹ hơn" in sent[0]


def test_a_note_without_faded_rules_does_not_speak_of_them(tmp_path):
    sent = []
    quiet_evenings(tmp_path, {"AAA": 1})
    evening(tmp_path, "2026-12-02", {"AAA": 5})
    run(tmp_path, sent)
    assert "không còn rõ" not in sent[0]


def test_a_note_resting_on_one_clear_rule_or_none_says_so(tmp_path):
    part = {h: {"verdict": "none"} for h in ("20", "60")}
    checks = {"month": "2026-12", "split": "2021-07-01", "rules": [r | ({"periods": {"since": part}} if r["id"] in IDS[:4] else {}) for r in CHECKS["rules"]]}
    sent = []
    quiet_evenings(tmp_path, {"AAA": 1, "BBB": 1})
    evening(tmp_path, "2026-12-02", {"AAA": 5, "BBB": 6})
    assert check_own_rules(tmp_path, held={"AAA", "BBB"}, checks=checks, send=lambda text: sent.append(text) or True)["new"] == 2
    lines = sent[0].split("\n")
    assert "• AAA: 5 quy tắc, 4 không còn rõ từ 7/2021. Phần lớn dựa vào quy tắc đã yếu." in lines  # one still clear
    assert "• BBB: 6 quy tắc, 4 không còn rõ từ 7/2021" in lines  # two still clear
