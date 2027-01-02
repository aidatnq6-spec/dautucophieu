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
