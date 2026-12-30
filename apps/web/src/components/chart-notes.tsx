import { Fragment, type ReactNode } from "react";
import type { Rule } from "./rule-checks";

/** What a monthly check found, in a few words; the numbers are under Số đo và cách tính. */
export function shortRecord(rule: Rule | null | undefined, h: "20" | "60"): string | null {
  const o = rule?.h[h];
  if (!o) return null;
  if (o.verdict === "none") return `không khác thường rõ sau ${h} phiên`;
  if ((o.verdict !== "yes" && o.verdict !== "opposite") || o.gap === null) return "chưa đủ lần để kết luận";
  return `${o.gap > 0 ? "tốt hơn" : "kém hơn"} thường sau ${h} phiên${o.verdict === "opposite" ? ", ngược với bài" : ""}`;
}
export const NOT_FOR_HOURS = "chỉ đo ở nến ngày và nến tuần, chưa đo cho khung 1 giờ";
export const HOURS_LIMIT = "Dòng này chưa có số đo ở khung 1 giờ: nguồn chỉ giữ khoảng 6 tháng nến giờ, chưa đủ để biết dòng này đúng được bao nhiêu.";
export const NOT_FOR_INDEX = "chỉ đo trên cổ phiếu, chưa đo cho chỉ số";

/** The one conclusion that stays beside a state, so that a state is not read as advice. */
export function Short({ text }: { text: string | null }) {
  return text && <p className="caption"><strong>Đã đo:</strong> {text}.</p>;
}

/** The records and definitions of one block, closed at first. */
export function NotesButton({ children, testId = "notes" }: { children: ReactNode; testId?: string }) {
  return <details className="tb-notes" data-testid={testId}><summary className="btn">Số đo và cách tính</summary>{children}</details>;
}

export type Note = readonly [title: string, body: ReactNode];

/** Số đo và cách tính (spec 2026-12-28-gom-chu-bieu-do-design.md): the records and definitions of every block shown with the chart, behind one button. */
export function ChartNotes({ notes }: { notes: Note[] }) {
  const told = notes.filter(([, body]) => body);
  return (
    <NotesButton testId="chart-notes">
      {told.map(([title, body]) => <Fragment key={title}><h3>{title}</h3>{body}</Fragment>)}
    </NotesButton>
  );
}
