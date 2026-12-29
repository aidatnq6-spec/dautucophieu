"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { Short, shortRecord } from "./chart-notes";
import type { Rule } from "./rule-checks";
import { measured } from "./swing-marks";

type Case = "pos_up" | "pos_down" | "neg_up" | "neg_down";
type Now = { case: Case; since: string; bar: string; line: number; signal: number };
export type MacdState = { symbol: string; reason: string | null; day: Now | null; week: Now | null; month_rising: boolean | null; spell: { from: string; open: boolean; weeks: number } | null; record: Rule | null; tired: { since: string; record: Rule | null } | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
/** The lesson's name for each case, with what the lines do. */
const CASE: Record<Case, { name: string; why: string; moment: string; tone: string }> = {
  pos_up: { name: "tăng rất mạnh", why: "MACD dương và trên Signal", moment: "có MACD dương và trên Signal", tone: "positive" },
  pos_down: { name: "giảm điều chỉnh", why: "MACD dương nhưng dưới Signal", moment: "có MACD dương nhưng dưới Signal", tone: "" },
  neg_up: { name: "tăng hồi", why: "MACD âm nhưng trên Signal", moment: "có MACD âm nhưng trên Signal", tone: "" },
  neg_down: { name: "giảm rất mạnh", why: "MACD âm và dưới Signal", moment: "có MACD âm và dưới Signal", tone: "negative" },
};

// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-trang-thai-macd-design.md); a fixed record, not worked out on the page.
export const SPELL_RECORD = "Đã đo 294 nhịp tăng tháng đã xong của các mã VN100 từ 2016: 38% có không quá 1 nhịp tuần, 35% có 2 đến 3, 26% có từ 4 trở lên, nên đếm nhịp không cho biết khi nào hết.";

export function spellText(d: MacdState): string {
  if (d.month_rising === null) return "Khung tháng: chưa đủ nến để tính.";
  if (!d.month_rising) return "Khung tháng: MACD đang dưới Signal, không có nhịp tăng nào đang chạy.";
  if (!d.spell) return "Khung tháng: MACD đang trên Signal từ trước khi có dữ liệu, nên không đếm được nhịp tuần.";
  return `Khung tháng: nhịp tăng bắt đầu từ tháng ${d.spell.from.slice(5, 7)}/${d.spell.from.slice(0, 4)}, đến nay đã có ${d.spell.weeks} nhịp tăng tuần.`;
}

export function caseText(frame: "Ngày" | "Tuần", n: Now): string {
  return `, ${CASE[n.case].why}, từ ${frame === "Tuần" ? "tuần " : ""}${dmy(n.since)}.`;
}

export function useMacdState(symbol: string, on: boolean) {
  const [got, setGot] = useState<{ symbol: string; data: MacdState | null } | null>(null);
  useEffect(() => {
    if (!on) return;
    let alive = true;
    api<MacdState>(`trend/macd/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, on]);
  const mine = on && got?.symbol === symbol ? got : null;
  return { data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Elliott, Bài 12: said beside the state while it lasts, so that a holder sees it without opening anything. */
function Tired({ since, record }: NonNullable<MacdState["tired"]>) {
  const told = (["20", "60"] as const).map((h) => shortRecord(record, h)).filter(Boolean).join(", ");
  return <p className="caption"><strong>Xu hướng tăng đang suy yếu</strong> từ {dmy(since)}: đỉnh, đáy giá còn tăng mà MACD ngày dưới Signal và đi xuống. Bài: rủi ro giảm mạnh. {told ? `Đã đo: ${told}.` : "Chưa có số đo cho mã này."} Lúc xem lại, không phải lệnh bán.</p>;
}

/** Trạng thái MACD theo bài (DHE Bài 04, 27/12/2026): the lesson's case by day and week beside what was measured. Not a buy or sell signal. */
export function MacdStateLine({ macd }: { macd: ReturnType<typeof useMacdState> }) {
  const { data: d, failed } = macd;
  return (
    <div className="tb-channels tb-line" role="group" aria-label="Trạng thái MACD">
      <span className="caption">MACD theo bài</span>
      {!d && !failed && <span className="caption fx-loading" role="status">Đang tính…</span>}
      {failed && <span className="caption">Chưa tính được trạng thái MACD.</span>}
      {d?.reason && <span className="caption">{d.reason}.</span>}
      {d && !d.reason && <details data-testid="macd-state">
        <summary>{d.day ? <>Ngày: <strong className={CASE[d.day.case].tone}>{CASE[d.day.case].name}</strong></> : "Ngày: chưa đủ nến"}{" · "}
          {d.week ? <>Tuần: <strong className={CASE[d.week.case].tone}>{CASE[d.week.case].name}</strong></> : "Tuần: chưa đủ nến"}</summary>
        <ul>
          {d.day && <li>Khung ngày: {CASE[d.day.case].name}{caseText("Ngày", d.day)}</li>}
          {d.week && <li>Khung tuần: {CASE[d.week.case].name}{caseText("Tuần", d.week)}</li>}
          <li>{spellText(d)}</li>
        </ul>
      </details>}
      {d && !d.reason && d.day && <Short text={shortRecord(d.record, "20")} />}
      {d && !d.reason && d.tired && <Tired {...d.tired} />}
    </div>
  );
}

export function macdNotes(d: MacdState | null) {
  const record = d?.record && d.day ? measured(d.record, "20", CASE[d.day.case].moment) : null, rose = d?.record?.h["20"];
  return d && !d.reason ? <>
    {record && <p>{record}{rose?.rose != null && rose.usual_rose != null && ` Giá cao hơn ${Math.round(rose.rose * 100)}% số lần, bình thường ${Math.round(rose.usual_rose * 100)}%.`}</p>}
    {d.spell && <p>{SPELL_RECORD}</p>}
    {d.tired && <p>Xu hướng tăng suy yếu (Elliott, Bài 12): đỉnh, đáy tính theo mức đảo chiều 5%, nhạy hơn mức 10% của dòng Đỉnh, đáy, nên hai dòng có thể khác nhau; MACD đi xuống ít nhất hai phiên liền.
      {(["20", "60"] as const).map((h) => { const o = d.tired!.record?.h[h]; return o && o.gap !== null ? ` Sau ${h} phiên chênh ${(o.gap * 100).toFixed(1).replace(".", ",").replace("-", "−")} điểm % so với ngày thường (${o.n.toLocaleString("vi-VN")} lần).` : ""; })}</p>}
    <p>Tên bốn trường hợp là cách gọi của bài, không phải dự báo. Chỉ tính phiên, tuần và tháng đã xong{d.day && `; đến phiên ${dmy(d.day.bar)}`}.</p>
  </> : null;
}
