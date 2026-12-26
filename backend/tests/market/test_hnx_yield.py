from datetime import date

from investment_agent.market.hnx_yield import parse_ten_year, refresh_yield_months, yield_months

SESSIONS = [date(2026, 9, 29), date(2026, 9, 30), date(2026, 10, 29), date(2026, 10, 30), date(2026, 11, 30), date(2026, 12, 25)]
EMPTY = "<table><tr><td>Không tìm thấy dữ liệu</td></tr></table>"


def page(par):
    return f"<table><tr><td>7 năm</td><td>4,29</td><td>4,36</td><td>4,39</td></tr><tr>\n<td>10 năm</td><td>4,4268819258</td><td>{par}</td><td>4,526</td></tr></table>"


def test_the_ten_year_par_yield_is_read_from_the_curve_of_a_day():
    assert parse_ten_year(page("4,48754817785477")) == "4.4875"
    assert parse_ten_year(page("4,48754817785477").replace("năm", "n&#259;m")) == "4.4875"
    assert parse_ten_year(EMPTY) is None


def test_each_ended_month_is_asked_once_at_its_last_session_or_the_one_before(tmp_path):
    asked = []

    def post(day):
        asked.append(day)
        return EMPTY if day == date(2026, 10, 30) else page("4,5")
    out = refresh_yield_months(tmp_path, sessions=SESSIONS, post=post, today=date(2026, 12, 26), sleep=lambda s: None)
    assert out == {"status": "ok", "read": 3, "left": 0}
    assert asked == [date(2026, 11, 30), date(2026, 10, 30), date(2026, 10, 29), date(2026, 9, 30)]
    assert yield_months(tmp_path) == [(date(2026, 9, 30), "4.5000"), (date(2026, 10, 29), "4.5000"), (date(2026, 11, 30), "4.5000")]
    assert refresh_yield_months(tmp_path, sessions=SESSIONS, post=post, today=date(2026, 12, 26), sleep=lambda s: None) == "fresh" and len(asked) == 4


def test_a_failure_keeps_what_was_read_and_a_run_stops_at_its_most(tmp_path):
    def post(day):
        if day.month == 10:
            raise OSError("down")
        return page("4,5")
    assert refresh_yield_months(tmp_path, sessions=SESSIONS, post=post, today=date(2026, 12, 26), sleep=lambda s: None) == {"status": "error", "read": 1, "left": 2}
    assert len(yield_months(tmp_path)) == 1
    assert refresh_yield_months(tmp_path, sessions=SESSIONS, post=lambda d: page("4,6"), today=date(2026, 12, 26), sleep=lambda s: None, most=1) == {"status": "ok", "read": 1, "left": 1}
