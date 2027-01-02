/** One short recording from the microphone. It ends by itself after the speaker falls silent, or after MAX_MS. Nothing is kept. */
const MAX_MS = 15_000, QUIET_MS = 1_300, LOOK_MS = 100, LOUD = 0.02;

export class MicError extends Error {}

export type Recording = { stop: () => void; cancel: () => void; sound: Promise<Blob | null> };

export async function record(): Promise<Recording> {
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") throw new MicError("Trình duyệt này không thu âm được.");
  let stream: MediaStream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) {
    throw new MicError((e as Error).name === "NotFoundError" ? "Máy này chưa có micro." : "Chưa được dùng micro. Bấm biểu tượng bên trái thanh địa chỉ để cho phép.");
  }
  const recorder = new MediaRecorder(stream, { audioBitsPerSecond: 32_000 });
  const parts: Blob[] = [];
  let dropped = false, spoke = false, loudAt = 0;
  const started = Date.now();
  const audio = typeof AudioContext === "undefined" ? null : new AudioContext();
  const meter = audio?.createAnalyser();
  if (audio && meter) audio.createMediaStreamSource(stream).connect(meter);
  const wave = new Float32Array(meter?.fftSize ?? 0);
  const stop = () => { if (recorder.state !== "inactive") recorder.stop(); };
  const timer = setInterval(() => {
    const now = Date.now();
    if (meter) {
      meter.getFloatTimeDomainData(wave);
      if (Math.sqrt(wave.reduce((sum, v) => sum + v * v, 0) / wave.length) > LOUD) { spoke = true; loudAt = now; }
    }
    if (now - started > MAX_MS || (spoke && now - loudAt > QUIET_MS)) stop();
  }, LOOK_MS);
  const sound = new Promise<Blob | null>((done) => {
    recorder.ondataavailable = (e) => { if (e.data.size) parts.push(e.data); };
    recorder.onstop = () => {
      clearInterval(timer);
      stream.getTracks().forEach((t) => t.stop());
      void audio?.close();
      done(dropped || !parts.length ? null : new Blob(parts, { type: recorder.mimeType }));
    };
  });
  recorder.start();
  return { stop, cancel: () => { dropped = true; stop(); }, sound };
}

export async function base64(sound: Blob): Promise<string> {
  const bytes = new Uint8Array(await sound.arrayBuffer());
  let text = "";
  for (let i = 0; i < bytes.length; i += 0x8000) text += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(text);
}
