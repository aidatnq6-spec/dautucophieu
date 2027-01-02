"use client";
import { useCallback, useEffect, useState } from "react";
import { MessageCircle } from "lucide-react";
import { ApiError, api, type ApiFailure } from "../lib/api";
import { FormErrors } from "./form-errors";
import { TelegramQuestions } from "./telegram-questions";

type Chat = { paired_at: string | null; code_until: string | null; listening: boolean; bot_token_configured: boolean; code?: string };
const when = (iso: string) => new Date(iso).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
const LOOK_MS = 4000;

/** Pair the owner's own Telegram account, the only one the bot answers. */
export function TelegramChat() {
  const [chat, setChat] = useState<Chat | null>(null);
  const [code, setCode] = useState<string | null>(null);
  const [failure, setFailure] = useState<ApiFailure | null>(null);
  const failed = (e: unknown) => { if (e instanceof ApiError) setFailure(e.failure); };
  const look = useCallback(() => api<Chat>("notifications/chat").then(setChat, failed), []);
  useEffect(() => { void look(); }, [look]);
  const waiting = Boolean(code && chat?.code_until);
  useEffect(() => {  // until the code is used or runs out
    if (!waiting) return;
    const timer = setInterval(() => void look(), LOOK_MS);
    return () => clearInterval(timer);
  }, [waiting, look]);
  const act = (path: "code" | "unpair") => {
    setFailure(null);
    return api<Chat>(`notifications/chat/${path}`, { method: "POST", body: {} }).then((c) => { setChat(c); setCode(c.code ?? null); }, failed);
  };
  return (
    <section className="surface" aria-label="Hỏi đáp qua Telegram">
      <h2>Hỏi đáp qua Telegram</h2>
      <p className="caption">Nhắn cho bot một mã hoặc bấm nút, phần mềm trên máy này trả lời. Bot chỉ trả lời tài khoản đã ghép, trong chat riêng hoặc trong nhóm chỉ có bạn và bot; nhóm có người khác thì không đưa số.
        Không dùng AI; câu trả lời đi qua máy chủ Telegram. Máy tắt hoặc ngủ thì bot im lặng, bật lại sẽ trả lời tin còn chờ trong 24 giờ.</p>
      <FormErrors failure={failure} />
      {chat && <>
        <p>{chat.paired_at ? `Đã ghép lúc ${when(chat.paired_at)}.` : "Chưa ghép tài khoản nào."} {chat.listening ? "Đang nghe tin nhắn." : "Chưa nghe tin nhắn (tác vụ InvestmentAgent-TelegramChat chưa chạy)."}</p>
        {waiting && <p className="notice" role="status">Nhắn mã <strong>{code}</strong> cho bot, trong chat riêng hoặc trong nhóm chỉ có bạn và bot. Mã dùng một lần, đến {when(chat.code_until!)}.</p>}
        {!chat.bot_token_configured && <p className="muted">Cần đặt TELEGRAM_BOT_TOKEN trong .env.local trước.</p>}
        <div className="actions">
          <button type="button" className="btn primary" disabled={!chat.bot_token_configured} onClick={() => void act("code")}><MessageCircle size={16} aria-hidden="true" />{chat.paired_at ? "Ghép tài khoản khác" : "Tạo mã ghép"}</button>
          {chat.paired_at && <button type="button" className="btn" onClick={() => void act("unpair")}>Bỏ ghép</button>}
        </div>
      </>}
      <TelegramQuestions />
    </section>
  );
}
