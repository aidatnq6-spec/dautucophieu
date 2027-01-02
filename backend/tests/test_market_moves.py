"""Nhắc khi giá dầu, vàng biến động mạnh (spec 2027-01-02-nhac-chien-su-design.md, bước 3). Synthetic prices."""

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from investment_agent.market.leading import OILPRICE_PAGE, MacroStore
from investment_agent.market.war_board import keep_headlines
from investment_agent.services.market_moves import check_market_moves

VN = ZoneInfo("Asia/Ho_Chi_Minh")
T0 = datetime(2027, 1, 5, 14, 0, tzinfo=VN)  # 02:00 in New York, the same day


class Source:
    """oilprice.com's table and Coinbase's stats; oil=(price, when it was taken), gold=(last, 24 hours before); None fails."""
    def __init__(self, oil=None, gold=None):
        self.oil, self.gold, self.asked = oil, gold, []

    def __call__(self, url):
        self.asked.append("oil" if url == OILPRICE_PAGE else "gold")
        if url == OILPRICE_PAGE:
            if self.oil is None:
                raise OSError("down")
            price, at = self.oil
            return f"<tr data-name='Brent-Crude'><td data-price='{price}'></td><td data-stamp='{int(at.timestamp())}'></td></tr>"
        if self.gold is None:
            raise OSError("down")
        return json.dumps({"last": self.gold[0], "open": self.gold[1]})


class Sent(list):
    answer = True

    def __call__(self, text):
        self.append(text)
        return self.answer


@pytest.fixture
def data(tmp_path):
    MacroStore(tmp_path).upsert("brent", [(date(2027, 1, 4), "100")], entry="auto")
    return tmp_path


def run(data, send, now, oil="100", gold=("3000", "3000"), oil_at=None):
    return check_market_moves(data, get=Source((oil, oil_at or now), gold), send=send, now=now)


def test_a_move_at_the_threshold_is_told_once_with_both_prices(data):
    send = Sent()
    assert run(data, send, T0, oil="104.9", gold=("3089", "3000"))["new"] == 0
    out = run(data, send, T0 + timedelta(minutes=15), oil="105", gold=("2910", "3000"))
    assert out["new"] == 2 and out["sent"] is True and len(send) == 1
    assert "Dầu Brent tăng 5,0%" in send[0] and "105 USD/thùng" in send[0] and "100 (04/01)" in send[0]
    assert "Vàng thế giới giảm 3,0%" in send[0] and "2.910 USD/oz" in send[0] and "24 giờ trước" in send[0]
    assert run(data, send, T0 + timedelta(minutes=30), oil="106", gold=("2900", "3000"))["new"] == 0


def test_one_more_whole_threshold_is_told_again_and_so_is_the_other_way(data):
    send = Sent()
    for i, price in enumerate(("105", "109.9", "110", "105", "95")):
        run(data, send, T0 + timedelta(minutes=15 * i), oil=price)
    assert [s.split("\n")[1] for s in send] == ["• Dầu Brent tăng 5,0%", "• Dầu Brent tăng 10,0%", "• Dầu Brent giảm 5,0%"]


def test_the_next_new_york_day_is_set_against_the_last_price_read_the_day_before(data):
    send = Sent()
    run(data, send, T0, oil="106")
    next_day = T0 + timedelta(days=1)
    assert run(data, send, next_day, oil="110")["new"] == 0  # 3.8% from 106
    assert run(data, send, next_day + timedelta(minutes=15), oil="112")["new"] == 1 and "106 (05/01)" in send[1]


def test_gold_is_told_again_after_a_day(data):
    send = Sent()
    for hours in (0, 23, 24):
        run(data, send, T0 + timedelta(hours=hours), gold=("3100", "3000"))
    assert len(send) == 2


def test_oil_is_asked_every_fifteen_minutes_and_gold_every_run(data):
    source = Source(("100", T0), ("3000", "3000"))
    for minutes in (0, 5, 10, 15):
        check_market_moves(data, get=source, send=Sent(), now=T0 + timedelta(minutes=minutes, seconds=-3 if minutes == 15 else 0))
    assert source.asked.count("oil") == 2 and source.asked.count("gold") == 4


def test_a_closed_market_or_an_old_reference_is_not_compared(data):
    send = Sent()
    assert run(data, send, T0, oil="120", oil_at=T0 - timedelta(hours=7))["new"] == 0
    later = T0 + timedelta(days=12)
    assert run(data, send, later, oil="140")["new"] == 0 and send == []


def test_the_night_waits_for_six_keeps_the_largest_and_gives_the_price_when_sent(data):
    send, night = Sent(), datetime(2027, 1, 5, 23, 0, tzinfo=VN)
    run(data, send, night, oil="105")
    run(data, send, night + timedelta(minutes=30), oil="111")
    assert send == []
    out = run(data, send, datetime(2027, 1, 6, 6, 0, tzinfo=VN), oil="104")
    assert out["sent"] is True and len(send) == 1 and "gom tin đêm" in send[0]
    assert "tăng 11,0%" in send[0] and "tăng 5,0%" not in send[0] and "Lúc gửi: 104" in send[0]


def test_a_failed_send_is_tried_again_and_delivery_off_keeps_nothing(data, tmp_path_factory):
    send = Sent()
    send.answer = False
    assert run(data, send, T0, oil="105")["waiting"] == 1
    send.answer = True
    assert run(data, send, T0 + timedelta(minutes=5), oil="105")["sent"] is True
    other = tmp_path_factory.mktemp("off")
    assert run(other, lambda t: None, T0, gold=("3100", "3000"))["waiting"] == 0


def test_war_headlines_two_papers_carried_stand_beside_it_without_being_called_the_cause(data):
    def item(source, title, at, kind):
        return {"title": title, "url": f"https://x.vn/{source}{kind}", "source": source, "published": at.isoformat(), "kinds": [kind]}
    at = T0 - timedelta(hours=1)
    keep_headlines(data, [item("BBC", "Iran closes Hormuz", at, "shipping"), item("NPR", "Hormuz shut", at, "shipping"),
                          item("BBC", "Only one paper", at, "oil_site"), item("BBC", "Too old", T0 - timedelta(hours=9), "iran_hit"),
                          item("NPR", "Too old too", T0 - timedelta(hours=9), "iran_hit")], [], now=T0)
    send = Sent()
    run(data, send, T0, oil="105")
    assert "Iran closes Hormuz" in send[0] and "Only one paper" not in send[0] and "Too old" not in send[0] and "không khẳng định là nguyên nhân" in send[0]


def test_a_source_silent_for_two_hours_is_a_failure(data):
    down = Source(None, ("3000", "3000"))
    first = check_market_moves(data, get=down, send=Sent(), now=T0)
    assert first["status"] == "ok" and first["unread"] == ["brent"]
    assert check_market_moves(data, get=down, send=Sent(), now=T0 + timedelta(hours=2, minutes=5))["status"] == "failed"
    assert run(data, Sent(), T0 + timedelta(hours=2, minutes=20))["status"] == "ok"


def test_the_command_runs_beside_war_news_within_the_tasks_limit_and_quietly(data, capsys):
    from investment_agent.cli import market_moves_cli
    from investment_agent.jobs.step import quiet
    from investment_agent.services.system_health import ALERTS_STEPS

    def never(data_dir):
        raise AssertionError("read without a note to send")
    assert market_moves_cli(data, get=Source(("100", T0), ("3000", "3000")), telegram=never, now=T0) == 0
    assert quiet(capsys.readouterr().out, 0, now=datetime(2027, 1, 5, 14, 10))
    script = (Path(__file__).resolve().parents[2] / "scripts" / "windows" / "run-war-news.ps1").read_text(encoding="utf-8-sig")
    assert "--timeout 140 --quiet war-news" in script and "--timeout 70 --quiet market-moves --data-dir $data" in script
    assert "market-moves exit=$LASTEXITCODE" in script and "market-moves" in ALERTS_STEPS
