from datetime import datetime, timedelta, timezone

from investment_agent.services import telegram_pairing as p

NOW = datetime(2027, 1, 2, 14, 0, tzinfo=timezone.utc)
ME = 1001


def wrong(code):
    return f"{(int(code) + 1) % 1_000_000:06d}"


def test_the_code_pairs_the_account_that_sends_it_once(tmp_path):
    assert p.owner_id(tmp_path) is None and p.try_code(tmp_path, "123456", ME, now=NOW) is None  # no code was asked for
    code = p.new_code(tmp_path, now=NOW)
    assert len(code) == 6 and code.isdigit()
    assert p.try_code(tmp_path, "xin chào", ME, now=NOW) is None
    assert p.try_code(tmp_path, f" {code} ", ME, now=NOW + timedelta(minutes=9)) is True
    assert p.owner_id(tmp_path) == ME
    assert p.try_code(tmp_path, code, 2002, now=NOW + timedelta(minutes=9)) is None and p.owner_id(tmp_path) == ME


def test_a_late_code_does_not_pair(tmp_path):
    code = p.new_code(tmp_path, now=NOW)
    assert p.try_code(tmp_path, code, ME, now=NOW + timedelta(minutes=11)) is None
    assert p.owner_id(tmp_path) is None


def test_five_wrong_tries_end_the_code(tmp_path):
    code = p.new_code(tmp_path, now=NOW)
    assert [p.try_code(tmp_path, wrong(code), ME, now=NOW) for _ in range(5)] == [False] * 5
    assert p.try_code(tmp_path, code, ME, now=NOW) is None and p.owner_id(tmp_path) is None


def test_the_code_is_not_kept_readable_and_the_status_names_no_account(tmp_path):
    code = p.new_code(tmp_path, now=NOW)
    kept = "".join(f.read_text(encoding="utf-8") for f in (tmp_path / "telegram-chat").iterdir())
    assert code not in kept
    assert p.status(tmp_path, now=NOW)["code_until"] == (NOW + timedelta(minutes=10)).isoformat()
    p.try_code(tmp_path, code, ME, now=NOW)
    status = p.status(tmp_path, now=NOW)
    assert status["paired_at"] == NOW.isoformat() and status["code_until"] is None and str(ME) not in str(status)


def test_unpairing_forgets_the_account_and_a_waiting_code(tmp_path):
    p.try_code(tmp_path, p.new_code(tmp_path, now=NOW), ME, now=NOW)
    code = p.new_code(tmp_path, now=NOW)
    p.unpair(tmp_path)
    assert p.owner_id(tmp_path) is None and p.try_code(tmp_path, code, ME, now=NOW) is None


def test_a_listener_is_silent_after_five_minutes_only_once_paired(tmp_path):
    assert not p.silent(tmp_path, now=NOW)
    p.try_code(tmp_path, p.new_code(tmp_path, now=NOW), ME, now=NOW)
    assert p.silent(tmp_path, now=NOW)  # never listened
    p.beat(tmp_path, now=NOW)
    assert not p.silent(tmp_path, now=NOW + timedelta(minutes=5)) and p.silent(tmp_path, now=NOW + timedelta(minutes=6))


def test_the_brief_gets_buttons_once_someone_can_be_answered(tmp_path):
    assert p.ask_buttons(tmp_path) is None  # nobody is paired: a press would get no answer
    p.try_code(tmp_path, p.new_code(tmp_path, now=NOW), ME, now=NOW)
    rows = p.ask_buttons(tmp_path)["inline_keyboard"]
    assert [b["callback_data"] for r in rows for b in r] == ["q:today", "q:portfolio", "q:menu"]
