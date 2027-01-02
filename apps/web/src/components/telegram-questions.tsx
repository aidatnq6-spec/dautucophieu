"use client";
import { useEffect, useState } from "react";
import { ApiError, api, type ApiFailure } from "../lib/api";
import { FormErrors } from "./form-errors";

type Questions = {
  unknown: { id: string; text: string; count: number; last: string }[];
  answers: { kind: string; label: string }[];
  taught: { id: string; text: string; kind: string; label: string }[];
};
const day = (iso: string) => new Date(iso).toLocaleDateString("vi-VN");

/** The questions the bot did not understand: the owner picks the answer each one should get. */
export function TelegramQuestions() {
  const [data, setData] = useState<Questions | null>(null);
  const [picked, setPicked] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<ApiFailure | null>(null);
  const failed = (e: unknown) => { if (e instanceof ApiError) setFailure(e.failure); };
  useEffect(() => { void api<Questions>("notifications/chat/questions").then(setData, failed); }, []);
  const act = (path: "teach" | "drop" | "forget", body: { id: string; kind?: string }) => {
    setFailure(null);
    setBusy(true);
    return api<Questions>(`notifications/chat/questions/${path}`, { method: "POST", body }).then(setData, failed).finally(() => setBusy(false));
  };
  return (
    <>
      <h3>Câu bot chưa hiểu</h3>
      <p className="caption">Chỉ lưu trên máy này, không gửi cho AI. Chọn câu trả lời rồi bấm Dạy, bot hiểu ngay, kể cả khi câu đó nằm trong một câu dài hơn.</p>
      <FormErrors failure={failure} />
      {data?.unknown.length === 0 && <p className="muted">Không có câu nào đang chờ.</p>}
      {data && data.unknown.length > 0 && <ul aria-label="Câu đang chờ dạy">{data.unknown.map((q) => (
        <li key={q.id}>
          <strong>{q.text}</strong> <span className="muted">hỏi {q.count} lần, gần nhất {day(q.last)}</span>
          <div className="actions">
            <select aria-label={`Câu trả lời cho “${q.text}”`} value={picked[q.id] ?? ""} onChange={(e) => setPicked({ ...picked, [q.id]: e.target.value })}>
              <option value="">Chọn câu trả lời</option>
              {data.answers.map((a) => <option key={a.kind} value={a.kind}>{a.label}</option>)}
            </select>
            <button type="button" className="btn" disabled={busy || !picked[q.id]} onClick={() => void act("teach", { id: q.id, kind: picked[q.id] })}>Dạy</button>
            <button type="button" className="btn" disabled={busy} onClick={() => void act("drop", { id: q.id })}>Bỏ câu này</button>
          </div>
        </li>))}</ul>}
      {data && data.taught.length > 0 && <>
        <h4>Đã dạy</h4>
        <ul aria-label="Câu đã dạy">{data.taught.map((q) => (
          <li key={q.id}>{q.text} → {q.label} <button type="button" className="btn" disabled={busy} onClick={() => void act("forget", { id: q.id })}>Quên</button></li>))}</ul>
      </>}
    </>
  );
}
