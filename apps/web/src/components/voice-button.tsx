"use client";
import { useEffect, useRef, useState } from "react";
import { Mic, Square } from "lucide-react";
import { ApiError, api } from "../lib/api";
import { MicError, base64, record, type Recording } from "../lib/recorder";

export type Heard = { text: string; choices: { symbol: string; text: string }[] };
type State = "idle" | "listening" | "reading";

/** Speak instead of typing: the sound goes to the listener on this machine only. What it does is told through onNote, for the box around it to show. */
export function VoiceButton({ label, disabled = false, onHeard, onNote }: { label: string; disabled?: boolean; onHeard: (heard: Heard) => void; onNote: (note: string) => void }) {
  const [state, setState] = useState<State>("idle");
  const current = useRef<Recording | null>(null), alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; current.current?.cancel(); }; }, []);
  const end = (note: string) => { current.current = null; if (alive.current) { setState("idle"); onNote(note); } };
  const listen = async () => {
    if (state === "listening") return current.current?.stop();
    if (state === "reading") return;
    setState("listening");
    onNote("Đang nghe… nói xong thì dừng, hoặc bấm lại nút micro.");
    try {
      const recording = current.current = await record();
      if (!alive.current) return recording.cancel();  // the box was closed while the browser asked for the microphone
      void api("speech/ready", { method: "POST", body: {} }).catch(() => undefined);
      const sound = await recording.sound;
      if (!sound || !alive.current) return end("");
      setState("reading");
      onNote("Đang chuyển thành chữ trên máy này… lần đầu mất thêm vài giây.");
      const heard = await api<Heard>("speech", { method: "POST", body: { audio: await base64(sound) } });
      if (!alive.current) return;
      end(heard.text || heard.choices.length ? "" : "Không nghe thấy tiếng nói nào. Nói lại gần micro hơn.");
      onHeard(heard);
    } catch (e) {
      end(e instanceof MicError ? e.message : e instanceof ApiError ? e.failure.message : "Chưa nghe được. Gõ chữ, hoặc thử lại.");
    }
  };
  return (
    <button type="button" className={`btn text voice ${state}`} aria-label={state === "listening" ? "Dừng nghe" : label} aria-pressed={state === "listening"}
      disabled={state === "reading" || (disabled && state === "idle")} onClick={() => void listen()}>{state === "listening" ? <Square size={18} aria-hidden="true" /> : <Mic size={18} aria-hidden="true" />}</button>
  );
}
