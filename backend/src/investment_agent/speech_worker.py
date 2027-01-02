"""The process that listens (services.speech.Ears starts it): one JSON line in, {"audio": base64, "symbols": [...]}, one line out, {"text", "choices"} or {"error"}.

The model is the one already on this machine (Hugging Face cache, never downloaded from here). It ends when its input closes."""

import base64
import glob
import io
import json
import math
import os
import sys

from investment_agent.services.speech import decide, start_of, tidy

MODEL, LANGUAGE, BATCH, RATE, MAX_SECONDS = "large-v3", "vi", 16, 16000, 30


class Listener:
    def __init__(self):
        for folder in glob.glob(os.path.join(sys.prefix, "Lib", "site-packages", "nvidia", "*", "bin")):
            os.environ["PATH"] = folder + os.pathsep + os.environ["PATH"]  # CUDA's own libraries, installed beside the app
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer
        self.model = WhisperModel(MODEL, device="cuda", compute_type="int8_float16", local_files_only=True)
        self.tokens = Tokenizer(self.model.hf_tokenizer, True, task="transcribe", language=LANGUAGE)

    def _fits(self, audio, texts: list[str]) -> list[float]:
        """How well each text fits the sound (log probability; nearer 0 is better)."""
        import ctranslate2
        import numpy as np
        from faster_whisper.audio import pad_or_trim
        sound = self.model.encode(pad_or_trim(self.model.feature_extractor(audio)))
        sound = np.array(sound.to_device(ctranslate2.Device.cpu).to(ctranslate2.DataType.float32))
        coded, out = [self.tokens.encode(" " + t) for t in texts], []
        for at in range(0, len(coded), BATCH):
            part = coded[at:at + BATCH]
            batch = ctranslate2.StorageView.from_array(np.repeat(sound, len(part), 0))
            for tokens, r in zip(part, self.model.model.align(batch, self.tokens.sot_sequence, part, [min(3000, len(audio) // 160)] * len(part), median_filter_width=7)):
                out.append(sum(math.log(max(p, 1e-9)) for p in r.text_token_probs[:len(tokens) + 1]))
        return out

    def hear(self, recording: bytes, symbols: list[str]) -> dict:
        from faster_whisper.audio import decode_audio
        audio = decode_audio(io.BytesIO(recording), sampling_rate=RATE)[:RATE * MAX_SECONDS]
        segments, _ = self.model.transcribe(audio, language=LANGUAGE, beam_size=5, condition_on_previous_text=False, vad_filter=True)
        raw = " ".join(s.text.strip() for s in segments)
        heard = tidy(raw)
        start = start_of(heard, symbols)
        if start is None or not symbols:
            return {"text": heard, "choices": []}
        *fits, own = self._fits(audio, [*(f"{start} {s}".strip() for s in symbols), raw])
        return decide(heard, start, sorted(zip(symbols, fits), key=lambda r: -r[1]), own)


def main() -> int:
    answers, sys.stdout = sys.stdout, sys.stderr  # a library's own prints must not mix with the answers
    listener = None
    try:
        listener = Listener()
    except Exception as exc:  # noqa: BLE001 - no graphics card, no model, no memory left on the card
        print(json.dumps({"error": type(exc).__name__}), file=answers, flush=True)
        return 1
    for line in sys.stdin:
        try:
            asked = json.loads(line)
            result = listener.hear(base64.b64decode(asked["audio"]), asked["symbols"])
        except Exception as exc:  # noqa: BLE001 - named for the log; the recording is not
            result = {"error": type(exc).__name__}
        print(json.dumps(result), file=answers, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
