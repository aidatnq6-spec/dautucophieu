"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Point = { date: string; close: number };
type Leg = { kind: "rise" | "fall"; from: Point; to: Point; change: number; months: number };
type Spread = { count: number; shortest: number; longest: number } | null;
export type Cycles = { turn: number; legs: Leg[]; spread: { rise: Spread; fall: Spread }; low_gaps: number[];
  now: { kind: "rise" | "fall"; from: Point; extreme: Point; date: string; close: number; months: number; change: number; off: number; ends_at: number } };
type View = { reason: "no_index" } | ({ reason: null } & Cycles);

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const level = (v: number) => formatDecimal(String(v), 2);
const share = (v: number, digits = 1) => formatRatio(String(v), digits);
const signed = (v: number) => (v > 0 ? `+${share(v, 0)}` : share(v, 0));

export function nowText({ now: n, turn }: Cycles): string {
  const rise = n.kind === "rise", [start, end] = rise ? ["đáy", "đỉnh"] : ["đỉnh", "đáy"];
  const where = n.off === 0 ? `đúng ở ${end} của đợt` : `${rise ? "thấp" : "cao"} hơn ${share(Math.abs(n.off))} so với ${end} ${dmy(n.extreme.date)}`;
  return `Đợt ${rise ? "tăng" : "giảm"} bắt đầu từ ${start} ${dmy(n.from.date)} (${level(n.from.close)}) đã được ${n.months} tháng. VN-Index đang ở ${level(n.close)}, ${where}. `
    + `Đợt này chỉ khép lại khi đóng cửa ở ${level(n.ends_at)} hoặc ${rise ? "thấp" : "cao"} hơn (${rise ? "giảm" : "tăng"} ${share(turn, 0)} từ ${end}).`;
}

export function spreadText({ spread, low_gaps }: Cycles): string | null {
  if (!spread.rise || !spread.fall) return null;
  const range = (a: number, b: number) => (a === b ? `${a} tháng` : `từ ${a} đến ${b} tháng`);
  const gaps = low_gaps.length ? `, khoảng cách giữa hai đáy ${range(Math.min(...low_gaps), Math.max(...low_gaps))}` : "";
  return `${spread.rise.count} đợt tăng dài ${range(spread.rise.shortest, spread.rise.longest)}, ${spread.fall.count} đợt giảm dài ${range(spread.fall.shortest, spread.fall.longest)}${gaps}. `
    + "Quá ít lần và quá chênh nhau để đoán thời điểm đỉnh hay đáy kế tiếp.";
}

// Measured 30/12/2026 on turns of 10% (spec 2026-12-28-song-elliott-design.md, Bài 19); a fixed record, not worked out on the page.
export const TIMING_RECORD = "Lấy khoảng thời gian giữa hai đáy trước để đoán ngày có đáy kế tiếp thì không hơn đoán ngẫu nhiên. Với các nhịp đảo chiều từ 10%, đáy sau đến đúng hẹn (lệch không quá 20%) 17% trong 3.062 lần ở cổ phiếu VN100 từ 2016 "
  + "và 17% trong 30 lần ở VN-Index từ 2009; trên giá xáo trộn ngẫu nhiên cũng được 18% và 20%. Khoảng giữa hai đỉnh cũng vậy.";

// Measured 30/12/2026 on VN-Index since 2000 (same spec, Bài 24); a fixed record, not worked out on the page.
export const FIBONACCI_RECORD = "Bài học nói đỉnh lớn của chỉ số rơi vào dãy số Fibonacci (377, 610, 987, 1.597…). VN-Index từ 2000 không thấy vậy: 20% trong 15 đỉnh (giảm từ 20% sau đó) nằm trong 5% quanh một số như thế, còn phiên bất kỳ là 23%; "
  + "cộng thêm 110 điểm như bài thì 27%, phiên bất kỳ 28%. Vượt một số cũng không đi thẳng tới số kế tiếp: vượt 987 đầu năm 2007, chỉ số về 236 rồi tới 2022 mới gần 1.597. Đừng lấy số Fibonacci làm đích của VN-Index.";

/** Chu kỳ VN-Index bằng ngày thật (DHE Bài 02, 27/12/2026): the real dates of its large rises and falls, never a forecast. */
export function IndexCycles() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/cycles").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const v = view && view.reason === null ? view : null, spread = v && spreadText(v);
  return (
    <section className="surface" aria-label="Chu kỳ VN-Index bằng ngày thật">
      <h2>Chu kỳ VN-Index bằng ngày thật</h2>
      <p className="caption">Các đợt VN-Index tăng hoặc giảm từ 25% trở lên kể từ năm 2009, tính theo giá đóng cửa.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason === "no_index" && <p className="notice">Chưa có đủ lịch sử VN-Index.</p>}
      {v && <>
        <p data-testid="ic-now"><strong>{nowText(v)}</strong></p>
        {spread && <p data-testid="ic-spread">{spread}</p>}
        <p className="caption" data-testid="ic-timing"><strong>Đã đo:</strong> {TIMING_RECORD}</p>
        <p className="caption" data-testid="ic-fibonacci"><strong>Đã đo:</strong> {FIBONACCI_RECORD}</p>
        {v.legs.length > 0 && <table className="fv-table" aria-label="Các đợt tăng giảm của VN-Index">
          <thead><tr><th>Đợt</th><th className="num">Từ</th><th className="num">Đến</th><th className="num">Số tháng</th><th className="num">Thay đổi</th></tr></thead>
          <tbody>{v.legs.map((r) => <tr key={r.from.date}><td data-label="Đợt">{r.kind === "rise" ? "Tăng" : "Giảm"}</td>
            <td data-label="Từ" className="num">{dmy(r.from.date)}<div className="caption">{level(r.from.close)}</div></td><td data-label="Đến" className="num">{dmy(r.to.date)}<div className="caption">{level(r.to.close)}</div></td>
            <td data-label="Số tháng" className="num">{r.months}</td><td data-label="Thay đổi" className={`num ${r.change > 0 ? "positive" : "negative"}`}>{signed(r.change)}</td></tr>)}</tbody>
        </table>}
        <p className="caption">Đỉnh hoặc đáy chỉ biết được sau khi VN-Index đã đảo chiều 25%, nên bảng này không báo trước được gì. VN-Index chưa tính cổ tức. Tính đến phiên {dmy(v.now.date)}.</p>
      </>}
    </section>
  );
}
