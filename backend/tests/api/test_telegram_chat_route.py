from datetime import datetime, timezone

from investment_agent.services import telegram_pairing as pairing

from signed_client import NOW, Clock, call, make_client

AT = datetime.fromtimestamp(NOW, timezone.utc)


def test_the_owner_pairs_and_unpairs_from_settings(tmp_path):
    clock = Clock()
    client = make_client(clock)
    client.app.state.data_dir = tmp_path
    get = lambda: call(client, clock, "GET", "/internal/notifications/chat").json()  # noqa: E731
    assert get() == {"paired_at": None, "code_until": None, "listening": False, "bot_token_configured": False}
    assert call(client, clock, "POST", "/internal/notifications/chat/code", {}).status_code == 503  # no bot to send it to
    client.app.state.telegram = object()
    made = call(client, clock, "POST", "/internal/notifications/chat/code", {}).json()
    assert len(made["code"]) == 6 and made["code_until"] and "code" not in get()
    assert pairing.try_code(tmp_path, made["code"], 1001, now=AT)
    assert get()["paired_at"] == AT.isoformat() and "1001" not in str(get())
    assert call(client, clock, "POST", "/internal/notifications/chat/unpair", {}).json()["paired_at"] is None
    assert pairing.owner_id(tmp_path) is None


def test_the_owner_teaches_drops_and_forgets_questions(tmp_path):
    from investment_agent.services import telegram_questions as questions
    clock = Clock()
    client = make_client(clock)
    client.app.state.data_dir = tmp_path
    for t in ("câu một", "câu hai"):
        questions.keep(tmp_path, t, chat_id=5, now=AT)
    base = "/internal/notifications/chat/questions"
    post = lambda action, **body: call(client, clock, "POST", f"{base}/{action}", body)  # noqa: E731
    one, two = [u["id"] for u in sorted(call(client, clock, "GET", base).json()["unknown"], key=lambda u: u["text"], reverse=True)]
    assert post("teach", id=one, kind="gold").json()["taught"][0]["kind"] == "gold"
    assert post("drop", id=two).json()["unknown"] == []
    assert post("teach", id="0" * 12, kind="gold").status_code == 404 and post("teach", id=one, kind="nope").status_code == 422
    assert post("forget", id=one).json()["taught"] == [] and post("forget", id=one).status_code == 404
