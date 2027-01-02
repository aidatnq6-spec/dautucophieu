"""Nhắc chiến sự (spec 2027-01-02-nhac-chien-su-design.md). The headlines are real ones of 31/12/2026 - 02/01/2027."""

import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from investment_agent.market.war_news import FEEDS, fetch_war_news, kinds_of
from investment_agent.services.war_alerts import check_war_news

VN = ZoneInfo("Asia/Ho_Chi_Minh")
NOON = datetime(2027, 1, 2, 12, 0, tzinfo=VN)


@pytest.mark.parametrize("title,kinds", [
    ("US and Israel launch strikes on Iran, Tehran responds with missiles", {"iran_hit", "iran_attacks"}),
    ("The U.S. and Israel have launched new strikes against Iran", {"iran_hit"}),
    ("Nóng: Mỹ - Israel tấn công quy mô lớn vào Iran", {"iran_hit"}),
    ("Mỹ tấn công Iran, Bộ trưởng Chiến tranh Mỹ lên tiếng: Iran lên kế hoạch ám sát, dùng vũ khí hóa học tại Mỹ", {"iran_hit"}),
    ("Iran tuyên bố tấn công Hạm đội 5 của Mỹ; Loạt tên lửa mới bay vào Israel", {"iran_attacks"}),
    ("Iran tấn công đáp trả, tuyên bố mở rộng chiến sự 'vượt biên giới'", {"iran_attacks"}),
    ("Live: US embassy in Riyadh hit by drones as Iran launches counterattack on US and Israel", {"iran_attacks"}),
    ("Iran trả đũa Mỹ, tấn công các cơ sở quân sự tại Kuwait và Bahrain", {"iran_attacks"}),
    ("Chiến sự Trung Đông leo thang, Iran cấm tàu dầu cập cảng vùng Vịnh", {"shipping"}),
    ("Tanker hit at Saudi Arabian port", {"shipping"}),
    ("Iran closes Strait of Hormuz to all shipping", {"shipping"}),
    ("Drones hit Saudi oil refinery", {"oil_site"}),
    ("Nhà máy lọc dầu của Kuwait trúng tên lửa", {"oil_site"}),
    ("UK joins war against Iran", {"joins"}),
    ("Iran and US agree ceasefire", {"ceasefire"}),
    ("Mỹ và Iran đồng ý ngừng bắn", {"ceasefire"}),
])
def test_a_headline_that_says_it_happened_gets_its_kinds(title, kinds):
    assert kinds_of(title) == kinds


@pytest.mark.parametrize("title", [
    "Rộ tin ông Trump cân nhắc tấn công Iran, Israel cảnh giác cao độ", "Trump weighs new attacks on Iran. And, what the world can expect for the year ahead",
    "Tổng thống Trump khẳng định chưa có kế hoạch tấn công Iran", "Trump has 'no immediate plan' for new strikes on Iran after meeting Eisenkot",
    "Trước khả năng Mỹ không kích trở lại, Iran tuyên bố cứng rắn 'sẵn sàng chiến đấu'", "Iran warns it is 'locked and loaded', as Trump reportedly weighs major US strikes",
    "Iran thừa nhận khó bán dầu, cảnh báo đáp trả mạnh nếu Mỹ tấn công", "Burnham urged alternative to Iran strikes in Trump call, No 10 says",
    "What we know about US and Israel's latest strikes on Iran", "Watch: Moment strikes hit Iran, sending clouds of smoke into sky",
    "Nghị sĩ Mỹ đòi luận tội ông Trump sau đợt tấn công Iran, Nhà Trắng phản pháo", "Mỹ lần đầu sử dụng 'mẹ của mọi loại bom' trong xung đột với Iran?",
    "Lưới phòng không 3 tầng của Israel có gì đối phó Iran?", "Israeli strikes in Gaza kill at least 18, including two children, in grisly start to 2027",
    "Gaza đón năm mới trong đau thương: Israel tấn công, ít nhất 18 người thiệt mạng", "Nga - Ukraine tố nhau vi phạm lệnh ngừng bắn năm mới hàng nghìn lần",
    "Tin tức thế giới 2-1: Lệnh ngừng bắn Nga - Ukraine kết thúc; Anh rút nhân viên ngoại giao khỏi Iran",
    "Tin tức quốc tế ngày 2.1: Rộ tin Israel muốn hạ lãnh tụ tối cao Iran", "Analysis: Trump reignites Iran war and readies for fight with Congress",
    "EU khóa van mua khí tự nhiên hóa lỏng từ Nga", "Trung Quốc cam kết tiếp tục hỗ trợ Cuba sau cuộc tấn công của Mỹ",
    "Iranians take to streets in show of defiance following US-Israel strikes", "Anh kêu gọi Mỹ và Iran ngừng bắn",
    "Bị Ukraine đánh trúng 8 nhà máy lọc dầu lớn nhất, thị trường nhiên liệu Nga chao đảo",
])
def test_talk_opinion_digests_and_other_wars_are_left_out(title):
    assert kinds_of(title) == set()


def rss(*rows):
    return "<rss>" + "".join(f"<item><title><![CDATA[{t}]]></title><link>https://x.vn/{i}</link><pubDate>{d}</pubDate></item>" for i, (t, d) in enumerate(rows)) + "</rss>"


def stamp(at):
    return at.strftime("%a, %d %b %Y %H:%M:%S +0700")


def feeds(**by_source):
    """get(url) from {source: [(title, published), …]}; None makes that source fail, a source not named answers empty."""
    def get(url):
        source = next(s for s, u in FEEDS if u == url).replace(" ", "_")
        rows = by_source.get(source, [])
        if rows is None:
            raise OSError("down")
        return rss(*((t, stamp(d)) for t, d in rows))
    return get


class Sent(list):
    ok = True

    def __call__(self, text):
        self.append(text)
        return self.ok


HIT_EN, HIT_VN = "US and Israel launch strikes on Iran", "Mỹ tấn công Iran"


def run(tmp_path, send, now, **by_source):
    return check_war_news(tmp_path, get=feeds(**by_source), send=send, now=now)


def test_tuoi_tre_writes_american_dates_in_vietnam_time():
    def get(url):
        return rss((HIT_VN, "1/2/2027 2:58:00\u202fPM")) if "tuoitre" in url else rss()
    items, failed = fetch_war_news(get)
    assert [i["published"] for i in items] == ["2027-01-02T14:58:00+07:00"] and failed == []


def test_one_paper_is_not_enough_and_two_are_told_once(tmp_path):
    send, at = Sent(), NOON - timedelta(minutes=10)
    assert run(tmp_path, send, NOON, BBC=[(HIT_EN, at)])["sent"] is False and send == []
    both = {"BBC": [(HIT_EN, at)], "Thanh_Niên": [(HIT_VN, at)]}
    out = run(tmp_path, send, NOON + timedelta(minutes=5), **both)
    assert out["status"] == "ok" and out["new"] == 1 and out["sent"] is True
    assert HIT_EN in send[0] and HIT_VN in send[0] and "BBC" in send[0] and "11:50 02/01" in send[0] and "https://x.vn/0" in send[0]
    later = NOON + timedelta(hours=3)
    out = run(tmp_path, send, later, **both, NPR=[(HIT_EN, later)], France_24=[(HIT_EN, later)])
    assert out["new"] == 0 and len(send) == 1


def test_the_same_kind_again_after_six_hours_is_a_new_event(tmp_path):
    send, at, later = Sent(), NOON - timedelta(hours=4), NOON + timedelta(hours=7)
    run(tmp_path, send, NOON, BBC=[(HIT_EN, at)], NPR=[(HIT_EN, at)])
    run(tmp_path, send, later, BBC=[(HIT_EN, later)], NPR=[(HIT_EN, later)])
    assert len(send) == 2


def test_two_papers_more_than_six_hours_apart_are_not_one_event(tmp_path):
    send = Sent()
    run(tmp_path, send, NOON, BBC=[(HIT_EN, NOON - timedelta(hours=8))], NPR=[(HIT_EN, NOON - timedelta(hours=1))])
    run(tmp_path, send, NOON, BBC=[(HIT_EN, NOON - timedelta(hours=14))], NPR=[(HIT_EN, NOON - timedelta(hours=13))])
    assert send == []


def test_the_night_is_gathered_into_one_note_at_six(tmp_path):
    send, night = Sent(), datetime(2027, 1, 2, 22, 0, tzinfo=VN)
    run(tmp_path, send, night, BBC=[(HIT_EN, night)], NPR=[(HIT_EN, night)])
    dawn = datetime(2027, 1, 3, 5, 55, tzinfo=VN)
    run(tmp_path, send, dawn, BBC=[("Iran closes Strait of Hormuz", dawn)], NPR=[("Iran closes Strait of Hormuz", dawn)])
    assert send == []
    out = run(tmp_path, send, datetime(2027, 1, 3, 6, 0, tzinfo=VN))
    assert out["sent"] is True and len(send) == 1 and HIT_EN in send[0] and "Hormuz" in send[0] and "gom" in send[0].lower()
    assert run(tmp_path, send, datetime(2027, 1, 3, 6, 5, tzinfo=VN))["sent"] is False


def test_a_note_telegram_did_not_take_goes_again_next_time(tmp_path):
    send = Sent()
    send.ok = False
    both = {"BBC": [(HIT_EN, NOON)], "NPR": [(HIT_EN, NOON)]}
    assert run(tmp_path, send, NOON, **both)["sent"] is False
    send.ok = True
    assert run(tmp_path, send, NOON + timedelta(minutes=5), **both)["sent"] is True
    assert len(send) == 2 and send[0] == send[1]


def test_delivery_switched_off_keeps_nothing_for_later(tmp_path):
    both = {"BBC": [(HIT_EN, NOON)], "NPR": [(HIT_EN, NOON)]}
    out = run(tmp_path, lambda text: None, NOON, **both)
    assert out["sent"] is False and out["waiting"] == 0


def test_six_notes_a_day_and_the_rest_waits_for_six_in_the_morning(tmp_path):
    (tmp_path / "alerts").mkdir()
    (tmp_path / "alerts" / "war-news.json").write_text(json.dumps({"told": {}, "queue": [], "day": "2027-01-02", "sent": 6}), encoding="utf-8")
    send, both = Sent(), {"BBC": [(HIT_EN, NOON)], "NPR": [(HIT_EN, NOON)]}
    assert run(tmp_path, send, NOON, **both)["waiting"] == 1 and send == []
    assert run(tmp_path, send, datetime(2027, 1, 3, 0, 5, tzinfo=VN))["sent"] is False
    assert run(tmp_path, send, datetime(2027, 1, 3, 6, 0, tzinfo=VN))["sent"] is True


def test_a_paper_that_did_not_answer_is_named_and_fewer_than_two_is_a_failure(tmp_path):
    send = Sent()
    out = run(tmp_path, send, NOON, BBC=[(HIT_EN, NOON)], NPR=[(HIT_EN, NOON)], Tuổi_Trẻ=None)
    assert out["unread"] == ["Tuổi Trẻ"] and "Không đọc được: Tuổi Trẻ" in send[0]
    out = run(tmp_path, send, NOON, BBC=[], NPR=None, Tuổi_Trẻ=None, Thanh_Niên=None, France_24=None)
    assert out["status"] == "failed"


def test_the_five_minute_run_with_nothing_new_is_not_logged(tmp_path):
    from investment_agent.jobs.step import quiet
    out = run(tmp_path, Sent(), NOON, NPR=None)
    assert quiet(json.dumps(out), 0, now=datetime(2027, 1, 2, 12, 10))


def test_it_has_its_own_all_day_task_and_is_not_a_step_of_the_after_close_run():
    from pathlib import Path

    from investment_agent.services.system_health import ALERTS_STEPS
    root = Path(__file__).resolve().parents[2] / "scripts" / "windows"
    script = (root / "run-war-news.ps1").read_text(encoding="utf-8-sig")
    assert "investment_agent.jobs.step --timeout 140 --quiet war-news --data-dir $data" in script and "war-news exit=$LASTEXITCODE" in script
    tasks = (root / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    assert "'InvestmentAgent-WarNews'" in tasks and "$warName" in tasks.split("if ($Unregister)")[1].split("return")[0]
    assert "war-news" in ALERTS_STEPS


def test_the_command_reads_delivery_settings_only_for_a_note_and_fails_when_the_papers_do_not_answer(tmp_path, capsys):
    from investment_agent.cli import war_news_cli

    def never(data_dir):
        raise AssertionError("read without a note to send")
    assert war_news_cli(tmp_path, get=feeds(), telegram=never, now=NOON) == 0
    both, sent = feeds(BBC=[(HIT_EN, NOON)], NPR=[(HIT_EN, NOON)]), Sent()
    assert war_news_cli(tmp_path, get=both, telegram=lambda d: (sent, None, None), now=NOON) == 0 and len(sent) == 1
    assert war_news_cli(tmp_path / "off", get=both, telegram=lambda d: None, now=NOON) == 0
    assert war_news_cli(tmp_path, get=feeds(BBC=None, NPR=None, Tuổi_Trẻ=None, Thanh_Niên=None, France_24=None), telegram=never, now=NOON) == 1
    capsys.readouterr()


def test_every_run_keeps_the_sorted_headlines_for_the_page(tmp_path):
    from investment_agent.market.war_board import war_view
    run(tmp_path, Sent(), NOON, BBC=[(HIT_EN, NOON), ("Beirut flights to resume", NOON)], NPR=None)
    out = war_view(tmp_path, get=lambda url: "{}", now=NOON)
    assert [h["title"] for h in out["headlines"]] == [HIT_EN] and out["unread"] == ["NPR"]
