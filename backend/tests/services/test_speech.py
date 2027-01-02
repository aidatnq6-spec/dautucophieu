"""Nghe giọng nói trên máy (02/01/2027): what was heard becomes a question only when it is sure which ticker was said."""

import sys

import pytest

from investment_agent.services import speech as s

WATCH = ["FPT", "HPG", "KDH", "VCB", "VHC", "VPB", "VHM"]


@pytest.mark.parametrize(("heard", "start"), [
    ("Định giá HPG.", None), ("cổ tức kdh", None),  # a watched ticker was written down: nothing to weigh
    ("Định giá vờ hờ mở", "Định giá"), ("Báo cáo LVB", "Báo cáo"), ("LVB", ""), ("Vừa bây giờ", ""),
    ("Giá vàng hôm nay", None), ("Mùa báo cáo đến đâu rồi?", None), ("Luận điểm cần xem lại", None), ("Cổ tức", None), ("", None),
    ("Một câu rất dài không có mã nào và cũng không hỏi điều gì bot biết", None)])
def test_only_what_may_hold_an_unread_ticker_is_weighed(heard, start):
    assert s.start_of(heard, WATCH) == start


def test_a_clear_lead_is_taken_a_close_one_is_asked_and_a_question_is_left_as_heard():
    assert s.decide("Định giá vờ hờ mở", "Định giá", [("VHM", -2.0), ("VHC", -9.0), ("VPB", -9.5)], -1.0) == {"text": "Định giá VHM", "choices": []}
    close = s.decide("Định giá vở cơ bở", "Định giá", [("VHC", -9.1), ("VCB", -9.4), ("VPB", -9.8), ("VHM", -12.0)], -1.5)
    assert close["text"] == "Định giá vở cơ bở" and close["choices"] == [{"symbol": t, "text": f"Định giá {t}"} for t in ("VHC", "VCB", "VPB", "VHM")]
    assert len(s.decide("LVB", "", [(f"T{i}", -5.0) for i in range(9)], -1.0)["choices"]) == s.CHOICES
    assert s.decide("LVB", "", [("VHC", -5.0), ("VPB", -6.0)], -1.0)["choices"][0] == {"symbol": "VHC", "text": "VHC"}
    assert s.decide("Tình hình sao rồi", "", [("VHC", -15.0), ("VPB", -22.0)], -0.1) == {"text": "Tình hình sao rồi", "choices": []}


@pytest.mark.parametrize(("heard", "text"), [("Mắc Vin đang thế nào?", "margin đang thế nào"), ("CỦ TỨC KDH", "cổ tức KDH"), ("Sổ nào sắp đóng hạ", "Sổ nào sắp đáo hạn"), (" Định giá HPG. ", "Định giá HPG"), ("V.I.D.", "VID")])
def test_words_it_often_writes_wrongly_are_put_right(heard, text):
    assert s.tidy(heard) == text


ECHO = "import sys,json\nfor l in sys.stdin:\n d=json.loads(l)\n print(json.dumps({'text':d['audio'],'choices':[]}),flush=True)"


def test_the_listener_process_answers_again_after_it_stopped():
    ears = s.Ears(command=[sys.executable, "-c", ECHO], timeout=20)
    assert ears.listen("YQ==", WATCH) == {"text": "YQ==", "choices": []} and ears.running
    ears.stop()
    assert not ears.running and ears.listen("Yg==", WATCH)["text"] == "Yg=="
    ears.stop()


@pytest.mark.parametrize("code", ["raise SystemExit(1)", "import time; time.sleep(30)", "print('x', flush=True); input(); print('not json', flush=True)"])
def test_a_listener_that_fails_is_said_and_stopped(code):
    ears = s.Ears(command=[sys.executable, "-c", code], timeout=2)
    with pytest.raises(s.NotHeard):
        ears.listen("YQ==", WATCH)
    assert not ears.running


def test_it_stops_by_itself_when_idle():
    import time
    ears = s.Ears(command=[sys.executable, "-c", ECHO], timeout=20, idle=0.3)
    ears.listen("YQ==", WATCH)
    for _ in range(50):
        if not ears.running:
            break
        time.sleep(0.1)
    assert not ears.running
