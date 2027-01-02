import base64

from investment_agent.services.speech import NotHeard

from signed_client import Clock, call, make_client


class Ears:
    def __init__(self, result):
        self.result, self.asked, self.ready = result, [], 0

    def listen(self, audio, symbols):
        self.asked.append((audio, list(symbols)))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    def warm(self):
        self.ready += 1


def test_a_recording_becomes_words(tmp_path):
    clock = Clock()
    client = make_client(clock)
    client.app.state.data_dir = tmp_path
    ears = client.app.state.ears = Ears({"text": "Định giá HPG", "choices": []})
    audio = base64.b64encode(b"OggS").decode()
    assert call(client, clock, "POST", "/internal/speech", {"audio": audio}).json() == {"text": "Định giá HPG", "choices": []}
    assert ears.asked[0][0] == audio
    assert call(client, clock, "POST", "/internal/speech", {"audio": "không phải base64"}).status_code == 422
    assert call(client, clock, "POST", "/internal/speech/ready", {}).status_code == 200 and ears.ready == 1
    client.app.state.ears = Ears(NotHeard("x"))
    failed = call(client, clock, "POST", "/internal/speech", {"audio": audio})
    assert failed.status_code == 503 and failed.json()["code"] == "speech_unavailable"
