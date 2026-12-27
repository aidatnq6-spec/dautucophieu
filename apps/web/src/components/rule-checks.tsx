"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Verdict = "yes" | "opposite" | "none" | "few" | "mixed";
type Outcome = { n: number; windows: number; median: number | null; usual: number | null; won: number | null; usual_won: number | null; gap: number | null; verdict: Verdict };
export type Rule = { id: string; lesson: string; scope: "stocks" | "index"; expect: "better" | "worse"; text: string; h: Record<"20" | "60", Outcome>; verdict: Verdict };
type Strategy = { id: "hold" | "not_down" | "only_up"; grew: number; worst: number; changes: number; inside: number };
type View = { reason: "not_yet" } | { reason: null; month: string; tickers: number; missing: number; group_as_of: string | null; from: string; to: string; index_from: string; index_to: string;
  rules: Rule[]; strategies: Strategy[] };

const WORD: Record<Verdict, string> = { yes: "Có", opposite: "Ngược lại", none: "Không thấy", few: "Chưa đủ lần", mixed: "Lẫn lộn" };
const TONE: Record<Verdict, string> = { yes: "positive", opposite: "negative", none: "", few: "muted", mixed: "" };
const WAY: Record<Strategy["id"], string> = { hold: "Mua rồi giữ", not_down: "Ra khi xu hướng giảm", only_up: "Chỉ giữ khi xu hướng tăng" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: number, digits = 1) => { const text = formatRatio(String(v), digits); return v > 0 ? `+${text}` : text; };

export function ruleLead(rules: Rule[]): string {
  const count = (v: Verdict) => rules.filter((r) => r.verdict === v).length;
  const parts = [count("yes") ? `${count("yes")} có như bài nói` : "không quy tắc nào cho kết quả như bài nói", count("opposite") && `${count("opposite")} ngược lại`,
    count("mixed") && `${count("mixed")} lẫn lộn`, count("none") && `${count("none")} không thấy khác biệt`, count("few") && `${count("few")} chưa đủ lần gặp`];
  return `${rules.length} quy tắc: ${parts.filter(Boolean).join(", ")}.`;
}

/** Each comparison at the 5% level is "different" one time in twenty by luck alone. */
export function byChance(rules: Rule[]): { tests: number; luck: string } {
  const tests = rules.flatMap((r) => Object.values(r.h)).filter((o) => o.verdict !== "few").length;
  return { tests, luck: formatDecimal(String(tests * 0.05), 1) };
}

function After({ o }: { o: Outcome }) {
  if (o.median === null || o.usual === null) return <span className="muted">chưa gặp</span>;
  return <>{signed(o.median)}<div className="caption">thường {signed(o.usual)}</div>
    {o.gap !== null && <div className="caption">trung bình hơn kém {signed(o.gap)}{o.verdict === "yes" || o.verdict === "opposite" ? ", rõ" : ""}</div>}</>;
}

/** Kiểm chứng quy tắc kỹ thuật (27/12/2026): what followed each rule of the course on HOSE prices, recomputed once a month. */
export function RuleChecks() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/rules").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const kept = view && view.reason === null ? view : null, luck = kept && byChance(kept.rules);
  return (
    <section className="surface" aria-label="Kiểm chứng quy tắc kỹ thuật">
      <h2>Kiểm chứng quy tắc kỹ thuật</h2>
      <p className="caption">Mỗi quy tắc trong khóa Phân tích kỹ thuật trung cấp được thử trên giá thật của HOSE: sau khi gặp, 20 và 60 phiên tiếp theo ra sao so với bình thường.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view?.reason === "not_yet" && <p className="notice">Chưa tính lần nào. Lượt 08:30 tính lại mỗi tháng một lần.</p>}
      {kept && luck && <>
        <p data-testid="rc-lead"><strong>{ruleLead(kept.rules)}</strong></p>
        <p>So {luck.tests} lần cùng lúc thì riêng may rủi cũng cho khoảng {luck.luck} lần khác biệt rõ, nên một kết luận đơn lẻ chưa phải bằng chứng chắc.</p>
        <table className="fv-table" aria-label="Kết quả từng quy tắc">
          <thead><tr><th>Quy tắc</th><th>Bài nói</th><th className="num">Số lần</th><th className="num">Sau 20 phiên</th><th className="num">Sau 60 phiên</th><th>Kết luận</th></tr></thead>
          <tbody>{kept.rules.map((r) => <tr key={r.id}>
            <td data-label="Quy tắc">{r.text}<div className="caption">{r.lesson}, {r.scope === "stocks" ? "cổ phiếu, so với VN-Index" : "VN-Index"}</div></td>
            <td data-label="Bài nói">{r.expect === "better" ? "tốt hơn thường" : "kém hơn thường"}</td>
            <td data-label="Số lần" className="num">{formatDecimal(String(r.h["20"].n), 0)}<div className="caption">{r.h["20"].windows} đợt tách nhau</div></td>
            <td data-label="Sau 20 phiên" className="num"><After o={r.h["20"]} /></td>
            <td data-label="Sau 60 phiên" className="num"><After o={r.h["60"]} /></td>
            <td data-label="Kết luận"><strong className={TONE[r.verdict]} style={{ whiteSpace: "nowrap" }}>{WORD[r.verdict]}</strong></td></tr>)}</tbody>
        </table>
        <h3>Theo xu hướng Dow của VN-Index hay mua rồi giữ</h3>
        <table className="fv-table" aria-label="Theo xu hướng so với mua rồi giữ">
          <thead><tr><th>Cách làm</th><th className="num">1 đồng thành</th><th className="num">Lần sụt sâu nhất</th><th className="num">Số lần ra vào</th><th className="num">Thời gian giữ</th></tr></thead>
          <tbody>{kept.strategies.map((s) => <tr key={s.id}><td data-label="Cách làm">{WAY[s.id]}</td><td data-label="1 đồng thành" className="num">{formatDecimal(String(s.grew), 2)}</td>
            <td data-label="Lần sụt sâu nhất" className="num negative">{formatRatio(String(s.worst), 0)}</td><td data-label="Số lần ra vào" className="num">{s.changes}</td>
            <td data-label="Thời gian giữ" className="num">{formatRatio(String(s.inside), 0)}</td></tr>)}</tbody>
        </table>
        <p className="caption">VN-Index từ {dmy(kept.index_from)} đến {dmy(kept.index_to)}, mỗi lần ra hoặc vào mất 0,2%, chưa tính cổ tức và lãi tiền gửi khi đứng ngoài.</p>
        <details>
          <summary>Cách tính</summary>
          <ul>
            <li>Cổ phiếu: {kept.tickers} mã VN100 hiện hành{kept.group_as_of ? ` (danh sách ${dmy(kept.group_as_of)})` : ""}, {dmy(kept.from)} đến {dmy(kept.to)}, giá đã điều chỉnh, chỉ lúc mã giao dịch từ 10 tỷ đồng mỗi phiên.
              {kept.missing > 0 && ` ${kept.missing} mã không đọc được giá.`} Danh sách này gồm các mã còn trụ lại đến nay, nên quá khứ trông đẹp hơn thực tế.</li>
            <li>Số lớn là mức đứng giữa. &quot;Thường&quot; là mức đứng giữa của mọi mã, cứ 20 phiên lấy một lần; với VN-Index là các phiên không gặp quy tắc.</li>
            <li>Các mã tăng giảm cùng nhau, nên các lần gặp trong cùng một đợt 20 (hoặc 60) phiên chỉ tính là một lần khi kết luận. &quot;Rõ&quot; là khác biệt khó do may rủi (mức 5%).</li>
            <li>Kết luận là &quot;Có&quot; hoặc &quot;Ngược lại&quot; khi ít nhất một trong hai mốc khác biệt rõ.</li>
            <li>Đỉnh, đáy: giá đóng cửa đảo chiều từ 10%, chỉ dùng những gì đã biết vào ngày đó. Sát đỉnh, đáy cũ là trong 2%.</li>
          </ul>
        </details>
        <p className="caption">Tính tháng {kept.month.split("-").reverse().join("/")}, mỗi tháng một lần. Đây là quá khứ, chưa trừ phí giao dịch của cổ phiếu, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
