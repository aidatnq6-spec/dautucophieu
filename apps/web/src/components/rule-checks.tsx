"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Verdict = "yes" | "opposite" | "none" | "few" | "mixed";
type Outcome = { n: number; windows: number; median: number | null; usual: number | null; won: number | null; usual_won: number | null; gap: number | null; verdict: Verdict; rose?: number | null; usual_rose?: number | null;
  /** Starts the time is cut from, and how many find the difference clear; stocks only, absent from a result kept before 30/12/2026. */
  cuts?: number; clear?: number };
type Part = Pick<Outcome, "n" | "windows" | "gap" | "verdict">;
export type Rule = { id: string; lesson: string; scope: "stocks" | "index"; expect: "better" | "worse"; text: string; h: Record<"20" | "60", Outcome>; verdict: Verdict;
  /** The same test before and from the split day; absent from a result kept before 30/12/2026. */
  periods?: Record<"before" | "since", Record<"20" | "60", Part>> };
type Way = "hold" | "not_down" | "only_up" | "ma20" | "ma50" | "ma200" | "ma50_200" | "week10" | "week_order" | "macd_up" | "macd_pos_up" | "macd_week_pos";
export type Strategy = { id: Way; grew: number; worst: number; changes: number; inside: number };
type View = { reason: "not_yet" } | { reason: null; month: string; tickers: number; missing: number; group_as_of: string | null; from: string; to: string; index_from: string; index_to: string;
  split?: string; rules: Rule[]; strategies: Strategy[]; recent_from?: string; recent?: Strategy[] };

const WORD: Record<Verdict, string> = { yes: "Có", opposite: "Ngược lại", none: "Không thấy", few: "Chưa đủ lần", mixed: "Lẫn lộn" };
const TONE: Record<Verdict, string> = { yes: "positive", opposite: "negative", none: "", few: "muted", mixed: "" };
const WAY: Record<Way, string> = { hold: "Mua rồi giữ", not_down: "Ra khi xu hướng Dow giảm", only_up: "Chỉ giữ khi xu hướng Dow tăng", ma20: "Giữ khi giá trên MA20", ma50: "Giữ khi giá trên MA50",
  ma200: "Giữ khi giá trên MA200", ma50_200: "Giữ khi MA50 trên MA200", week10: "Giữ khi giá tuần trên MA10 tuần", week_order: "Vào khi tuần xác nhận tăng, ra khi xác nhận giảm",
  macd_up: "Giữ khi MACD trên Signal", macd_pos_up: "Giữ khi MACD dương và trên Signal", macd_week_pos: "Giữ khi MACD tuần dương" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: number, digits = 1) => { const text = formatRatio(String(v), digits); return v > 0 ? `+${text}` : text; };

export function ruleLead(rules: Rule[]): string {
  const count = (v: Verdict) => rules.filter((r) => r.verdict === v).length;
  const parts = [count("yes") ? `${count("yes")} có như bài nói` : "không quy tắc nào cho kết quả như bài nói", count("opposite") && `${count("opposite")} ngược lại`,
    count("mixed") && `${count("mixed")} lẫn lộn`, count("none") && `${count("none")} không thấy khác biệt`, count("few") && `${count("few")} chưa đủ lần gặp`];
  return `${rules.length} quy tắc: ${parts.filter(Boolean).join(", ")}.`;
}

const ofCourse = (lesson: string) => lesson.startsWith("Bài ");
/** The lessons of the first course by number, then the other sources by their own name. */
export const lessonsOf = (rules: Pick<Rule, "lesson">[]): string[] => [...new Set(rules.flatMap((r) => (ofCourse(r.lesson) && r.lesson.match(/\d+/g)) || [r.lesson]))].sort();
export const inLesson = (r: Pick<Rule, "lesson">, picked: string) => (ofCourse(r.lesson) ? /^\d/.test(picked) && r.lesson.includes(picked) : r.lesson === picked);

/** Clearly different from usual at 20 or 60 sessions, whichever way; the rest is folded at first (28/12/2026). */
export const isClear = (r: Pick<Rule, "verdict">) => r.verdict === "yes" || r.verdict === "opposite" || r.verdict === "mixed";
const NEAR = { cuts: 20, from: 9, to: 12 };  // clear from 11 of 20; the width was measured on six month ends (30/12/2026, spec 2026-12-27-kiem-chung-quy-tac-design.md)
/** Its conclusion hangs on a horizon near half of the starts: every clear horizon only just so, or none clear and one only just not. */
export function isNear(r: Pick<Rule, "h" | "verdict">): boolean {
  if (r.verdict === "few") return false;
  const counts = Object.values(r.h).filter((o) => o.cuts === NEAR.cuts && o.clear !== undefined && o.verdict !== "few").map((o) => o.clear!);
  const most = Math.max(...counts, 0);
  return most >= NEAR.from && most <= NEAR.to;
}
export function nearText(rules: Rule[]): string | null {
  const near = rules.filter(isNear), clear = near.filter(isClear).length, none = near.length - clear;
  return near.length === 0 ? null : `${near.length} quy tắc sát ngưỡng: ${[clear && `${clear} đang ghi là rõ`, none && `${none} đang ghi là không thấy`].filter(Boolean).join(", ")}. Lần tính sau có thể đổi kết luận dù giá hầu như không đổi.`;
}
/** What the short list leaves out, so that its rows are not read as the usual outcome; null when nothing is left out. */
export function hiddenText(rules: Rule[], ofLesson: boolean): string | null {
  const clear = rules.filter(isClear).length, hidden = rules.length - clear, whose = ofLesson ? " của bài này" : "";
  if (hidden === 0) return null;
  return clear === 0 ? `Không quy tắc nào${whose} cho kết quả rõ; ${hidden} quy tắc đang ẩn.` : `Đang ẩn ${hidden} trong ${rules.length} quy tắc${whose} vì không thấy khác biệt rõ hoặc chưa đủ lần gặp.`;
}

const HORIZONS = ["20", "60"] as const;
const told = (v: Verdict) => v === "yes" || v === "opposite";
const opposite = (r: Pick<Rule, "periods">, h: "20" | "60") => {
  const before = r.periods?.before[h].verdict, since = r.periods?.since[h].verdict;
  return !!before && !!since && told(before) && told(since) && before !== since;
};
/** Clear in both periods and the other way round, at the same horizon: the whole period can then read as "no difference" (30/12/2026). */
export const flips = (r: Pick<Rule, "periods">) => HORIZONS.some((h) => opposite(r, h));
/** Clear over the whole period, but at none of those horizons once only one of the two is counted. */
export const faded = (r: Pick<Rule, "h" | "periods">, within: "before" | "since") => {
  const clear = HORIZONS.filter((h) => told(r.h[h].verdict));
  return !!r.periods && clear.length > 0 && clear.every((h) => r.periods![within][h].verdict === "none");
};
const monthOf = (iso: string) => `${Number(iso.slice(5, 7))}/${iso.slice(0, 4)}`;
/** Beside a rule wherever it is named: what it did in each period, when the two are clear and opposite. */
export function opposedText(r: Pick<Rule, "periods"> | null | undefined, split: string | null | undefined): string | null {
  if (!r?.periods || !split) return null;
  const { before, since } = r.periods, points = (v: number) => formatRatio(String(Math.abs(v))).slice(0, -1), way = (v: number) => (v > 0 ? "hơn" : "kém");
  const said = HORIZONS.filter((h) => opposite(r, h)).map((h) => { const a = before[h].gap!, z = since[h].gap!;
    return `sau ${h} phiên, trước ${monthOf(split)} ${way(a)} ngày thường ${points(a)} điểm %, từ đó ${way(z)} ${points(z)}`; });
  return said.length ? `hai giai đoạn trái nhau: ${said.join("; ")}` : null;
}
export function periodLead(rules: Rule[], split: string | undefined): string | null {
  const parted = rules.filter((r) => r.periods);
  if (!split || parted.length === 0) return null;
  const turned = parted.filter(flips), unseen = turned.filter((r) => r.verdict === "none").length, clear = parted.filter(isClear), lost = (k: "before" | "since") => clear.filter((r) => faded(r, k)).length, at = monthOf(split);
  return `Tách ở ${at}: ${turned.length || "không"} quy tắc${turned.length ? "" : " nào"} cho hai kết quả rõ mà trái nhau${unseen ? `, trong đó ${unseen} đang đọc là không thấy khác biệt` : ""}.`
    + (clear.length ? ` Trong ${clear.length} quy tắc có kết quả rõ, ${lost("before")} không còn rõ khi chỉ tính trước ${at} và ${lost("since")} không còn rõ khi chỉ tính từ ${at}.` : "");
}

/** Each comparison at the 5% level is "different" one time in twenty by luck alone. */
export function byChance(rules: Rule[]): { tests: number; luck: string } {
  const tests = rules.flatMap((r) => Object.values(r.h)).filter((o) => o.verdict !== "few").length;
  return { tests, luck: formatDecimal(String(tests * 0.05), 1) };
}

/** The ways that end above holding in the whole period, and what became of them in the recent one. */
export function wayLead(all: Strategy[], recent: Strategy[]): string | null {
  const grew = (rows: Strategy[], id: Way) => rows.find((s) => s.id === id)?.grew;
  const hold = grew(all, "hold"), later = grew(recent, "hold");
  if (hold === undefined || later === undefined) return null;
  const better = (rows: Strategy[], than: number) => rows.filter((s) => s.id !== "hold" && s.grew > than).map((s) => s.id);
  const both = better(all, hold).filter((id) => better(recent, later).includes(id));
  return both.length === 0 ? "Không cách nào hơn mua rồi giữ ở cả hai giai đoạn. Phần lớn chỉ làm lần sụt sâu nhất bớt sâu."
    : `Hơn mua rồi giữ ở cả hai giai đoạn: ${both.map((id) => WAY[id].toLowerCase().replace(/ma(\d+)/g, "MA$1").replace("dow", "Dow").replace("macd", "MACD").replace("signal", "Signal")).join("; ")}.`;
}

const part = (p: Part) => (p.gap === null || p.verdict === "few" ? "chưa đủ lần" : `${signed(p.gap)}${told(p.verdict) ? ", rõ" : ""}`);
/** What follows the average difference: how sure it is. */
export function cutsText(o: Pick<Outcome, "verdict" | "cuts" | "clear">): string {
  if (!o.cuts || o.clear === undefined) return told(o.verdict) ? ", rõ" : "";
  return told(o.verdict) ? `, rõ ở ${o.clear}/${o.cuts} cách chia` : o.clear > 0 ? `, chỉ rõ ở ${o.clear}/${o.cuts} cách chia` : "";
}
function After({ r, h, split }: { r: Rule; h: "20" | "60"; split?: string }) {
  const o = r.h[h];
  if (o.median === null || o.usual === null) return <span className="muted">chưa gặp</span>;
  return <>{signed(o.median)}<div className="caption">thường {signed(o.usual)}</div>
    {o.gap !== null && <div className="caption">trung bình hơn kém {signed(o.gap)}{cutsText(o)}</div>}
    {o.rose != null && o.usual_rose != null && <div className="caption">giá cao hơn {formatRatio(String(o.rose), 0)} số lần, thường {formatRatio(String(o.usual_rose), 0)}</div>}
    {split && r.periods && <div className="caption">trước {monthOf(split)}: {part(r.periods.before[h])}<br />từ {monthOf(split)}: {part(r.periods.since[h])}</div>}</>;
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
  const [lesson, setLesson] = useState<string | null>(null);
  const [list, setList] = useState<"clear" | "all" | "flips" | "near">("clear");
  const kept = view && view.reason === null ? view : null, luck = kept && byChance(kept.rules);
  const lessons = kept ? lessonsOf(kept.rules) : [];
  const picked = kept?.rules.filter((r) => !lesson || inLesson(r, lesson)) ?? [], clear = picked.filter(isClear), turned = picked.filter(flips), near = picked.filter(isNear);
  const shown = list === "all" ? picked : list === "flips" ? turned : list === "near" ? near : clear, unsure = kept && nearText(kept.rules), parts = kept && periodLead(kept.rules, kept.split);
  const hidden = list !== "clear" ? null : hiddenText(picked, lesson !== null);
  const recent = kept?.recent ?? [], since = kept?.recent_from?.slice(0, 4), lead = kept && wayLead(kept.strategies, recent);
  return (
    <section className="surface" aria-label="Kiểm chứng quy tắc kỹ thuật">
      <h2>Kiểm chứng quy tắc kỹ thuật</h2>
      <p className="caption">Mỗi quy tắc trong khóa Phân tích kỹ thuật trung cấp (và RSI, MACD tuần, kênh Donchian, cường độ xu hướng của khóa cao cấp, Bài 01 đến 04, và các mô hình của Bài 05, 06; và Bài 01 đến 04, Bài 06, Bài 07 và Bài 08 của khóa sóng Elliott) được thử trên giá thật của HOSE: sau khi gặp, 20 và 60 phiên tiếp theo ra sao so với bình thường.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view?.reason === "not_yet" && <p className="notice">Chưa tính lần nào. Lượt 08:30 tính lại mỗi tháng một lần.</p>}
      {kept && luck && <>
        <p data-testid="rc-lead"><strong>{ruleLead(kept.rules)}</strong></p>
        <p>So {luck.tests} lần cùng lúc thì riêng may rủi cũng cho khoảng {luck.luck} lần khác biệt rõ, nên một kết luận đơn lẻ chưa phải bằng chứng chắc.</p>
        {parts && <p data-testid="rc-periods">{parts}</p>}
        {unsure && <p data-testid="rc-near">{unsure}</p>}
        {lessons.length > 1 && <div className="tb-channels" role="group" aria-label="Lọc theo bài">
          {[null, ...lessons].map((n) => <button key={n ?? "all"} type="button" className={`btn ${lesson === n ? "primary" : ""}`} aria-pressed={lesson === n} onClick={() => setLesson(n)}>{n ? (/^\d/.test(n) ? `Bài ${n}` : n) : "Mọi bài"}</button>)}
        </div>}
        <div className="tb-channels" role="group" aria-label="Lọc theo kết quả">
          {([["clear", `Có kết quả rõ (${clear.length})`], ...(parts ? [["flips", `Hai giai đoạn trái nhau (${turned.length})`] as const] : []), ...(unsure ? [["near", `Sát ngưỡng (${near.length})`] as const] : []), ["all", `Tất cả (${picked.length})`]] as const).map(([id, label]) =>
            <button key={id} type="button" className={`btn ${list === id ? "primary" : ""}`} aria-pressed={list === id} onClick={() => setList(id)}>{label}</button>)}
        </div>
        {hidden && <p className="caption" data-testid="rc-hidden">{hidden}</p>}
        {list === "flips" && turned.length === 0 && <p className="caption">Không quy tắc nào{lesson ? " của bài này" : ""} có hai giai đoạn đều rõ mà trái nhau.</p>}
        {list === "near" && near.length === 0 && <p className="caption">Không quy tắc nào{lesson ? " của bài này" : ""} nằm sát ngưỡng.</p>}
        {shown.length > 0 && <table className="fv-table" aria-label="Kết quả từng quy tắc">
          <thead><tr><th>Quy tắc</th><th>Bài nói</th><th className="num">Số lần</th><th className="num">Sau 20 phiên</th><th className="num">Sau 60 phiên</th><th>Kết luận</th></tr></thead>
          <tbody>{shown.map((r) => <tr key={r.id}>
            <td data-label="Quy tắc">{r.text}<div className="caption">{r.lesson}, {r.scope === "stocks" ? "cổ phiếu, so với VN-Index" : "VN-Index"}</div></td>
            <td data-label="Bài nói">{r.expect === "better" ? "tốt hơn thường" : "kém hơn thường"}</td>
            <td data-label="Số lần" className="num">{formatDecimal(String(r.h["20"].n), 0)}<div className="caption">{r.h["20"].windows} đợt tách nhau</div></td>
            <td data-label="Sau 20 phiên" className="num"><After r={r} h="20" split={kept.split} /></td>
            <td data-label="Sau 60 phiên" className="num"><After r={r} h="60" split={kept.split} /></td>
            <td data-label="Kết luận"><strong className={TONE[r.verdict]} style={{ whiteSpace: "nowrap" }}>{WORD[r.verdict]}</strong>{isNear(r) && <div className="caption">sát ngưỡng, dễ đổi</div>}{flips(r) && <div className="caption">hai giai đoạn trái nhau</div>}</td></tr>)}</tbody>
        </table>}
        <h3>Vào ra theo VN-Index hay mua rồi giữ</h3>
        {lead && <p data-testid="rc-ways">{lead}</p>}
        <table className="fv-table" aria-label="Theo xu hướng so với mua rồi giữ">
          <thead><tr><th>Cách làm</th><th className="num">1 đồng thành</th><th className="num">Lần sụt sâu nhất</th><th className="num">Số lần ra vào</th><th className="num">Thời gian giữ</th></tr></thead>
          <tbody>{kept.strategies.map((s) => { const now = recent.find((x) => x.id === s.id); return <tr key={s.id}><td data-label="Cách làm">{WAY[s.id]}</td>
            <td data-label="1 đồng thành" className="num">{formatDecimal(String(s.grew), 2)}{now && <div className="caption">từ {since}: {formatDecimal(String(now.grew), 2)}</div>}</td>
            <td data-label="Lần sụt sâu nhất" className="num negative">{formatRatio(String(s.worst), 0)}{now && <div className="caption">từ {since}: {formatRatio(String(now.worst), 0)}</div>}</td>
            <td data-label="Số lần ra vào" className="num">{s.changes}{now && <div className="caption">từ {since}: {now.changes}</div>}</td>
            <td data-label="Thời gian giữ" className="num">{formatRatio(String(s.inside), 0)}</td></tr>; })}</tbody>
        </table>
        <p className="caption">VN-Index từ {dmy(kept.index_from)} đến {dmy(kept.index_to)}, mỗi lần ra hoặc vào mất 0,2%, chưa tính cổ tức và lãi tiền gửi khi đứng ngoài.
          Không mua bán thẳng VN-Index được, và cổ phiếu về tài khoản sau hai ngày nên không ra vào nhanh như bảng này.</p>
        <details>
          <summary>Cách tính</summary>
          <ul>
            <li>Cổ phiếu: {kept.tickers} mã VN100 hiện hành{kept.group_as_of ? ` (danh sách ${dmy(kept.group_as_of)})` : ""}, {dmy(kept.from)} đến {dmy(kept.to)}, giá đã điều chỉnh, chỉ lúc mã giao dịch từ 10 tỷ đồng mỗi phiên.
              {kept.missing > 0 && ` ${kept.missing} mã không đọc được giá.`} Danh sách này gồm các mã còn trụ lại đến nay, nên quá khứ trông đẹp hơn thực tế.</li>
            <li>Số lớn là mức đứng giữa. &quot;Thường&quot; là mức đứng giữa của mọi mã, cứ 20 phiên lấy một lần; với VN-Index là các phiên không gặp quy tắc.</li>
            <li>Các mã tăng giảm cùng nhau, nên các lần gặp trong cùng một đợt 20 (hoặc 60) phiên chỉ tính là một lần khi kết luận. &quot;Rõ&quot; là khác biệt khó do may rủi (mức 5%).</li>
            <li>Chia thời gian thành đợt bắt đầu từ phiên khác thì kết quả có thể khác, nên mỗi quy tắc cổ phiếu được chia từ 20 điểm bắt đầu cách đều nhau; chỉ ghi &quot;rõ&quot; khi hơn một nửa số cách chia cho khác biệt rõ và cùng chiều. Mức hơn kém là trung bình của 20 cách chia.
              Quy tắc về VN-Index đếm từng lần gặp nên không chia như vậy.</li>
            <li>&quot;Sát ngưỡng&quot; là mốc rõ nhất của quy tắc chỉ rõ ở 9 đến 12 trong 20 cách chia, trong khi cần từ 11. Thử tính lại ở sáu thời điểm từ cuối tháng 7 đến cuối tháng 12/2026: 22% quy tắc sát ngưỡng đổi kết luận ngay lần sau, các quy tắc khác khoảng 1%.
              Đừng dựa vào một quy tắc như vậy, cũng đừng coi việc nó đổi kết luận là tin mới.</li>
            <li>Kết luận là &quot;Có&quot; hoặc &quot;Ngược lại&quot; khi ít nhất một trong hai mốc khác biệt rõ.</li>
            {kept.split && <li>&quot;Trước&quot; và &quot;từ {monthOf(kept.split)}&quot; là cùng phép đo trên hai phần của giai đoạn, xếp theo ngày gặp quy tắc; số là trung bình hơn kém. Mỗi phần có ít lần gặp hơn nên khó thấy rõ hơn cả giai đoạn.
              Hai phần cùng rõ mà trái nhau hiếm khi do may rủi (khoảng 1 trong 800 phép so), nhưng nhiều quy tắc gần giống nhau nên có thể cùng đổi chiều. Kết luận và các bảng khác vẫn tính trên cả giai đoạn.</li>}
            <li>Đỉnh, đáy: giá đóng cửa đảo chiều từ 10%, chỉ dùng những gì đã biết vào ngày đó. Sát đỉnh, đáy cũ là trong 2%.</li>
            <li>MA là trung bình đơn giản của giá đóng cửa. MA theo tuần chỉ tính tuần đã xong. Giá vượt MA10 tuần và MA50 cắt MA200 chỉ tính lúc vừa xảy ra.</li>
            <li>&quot;Giá cao hơn&quot; là tỷ lệ số lần giá của chính mã cao hơn sau 20 hoặc 60 phiên, để so với tỷ lệ thắng bài nêu. MACD dùng bộ 12, 26, 9.</li>
            <li>&quot;Ngoài khóa&quot; là quy tắc không thuộc bài nào; cột Bài nói khi đó là cách hiểu thường gặp. RSI 14 phiên theo giá đóng cửa, làm tròn như bảng ở Xu hướng.</li>
            <li>&quot;Cao cấp, Bài 01&quot;: xu hướng tăng hay giảm là MA50 trên hay dưới MA200. Quanh 40 là 37 đến 43, quanh 60 là 57 đến 63, tính ở lần quay đầu đầu tiên. Phân kỳ tính từ phiên biết đỉnh sau, thủng Confirm trong 120 phiên.</li>
            <li>&quot;Cao cấp, Bài 02&quot;: kênh Donchian là giá cao nhất và thấp nhất 20 tuần đã xong. Vượt kênh là lần đầu trong 20 tuần đóng cửa tuần trên kênh của 20 tuần trước đó; hẹp là không quá 20% số tuần trong 2 năm trước hẹp hơn;
              khối lượng so với trung bình 20 tuần. Phân kỳ MACD tuần tính từ phiên biết đỉnh hoặc đáy sau, qua Confirm trong 120 phiên.</li>
            <li>&quot;Cao cấp, Bài 03&quot;: nến Heiken Ashi tính từ giá mở, cao, thấp, đóng cửa. Xếp đủ lớp tính ở tuần đầu tiên, sau ít nhất 4 tuần không có. Nhịp chỉnh là chuỗi nến đỏ khi EMA6 &gt; MA10 &gt; MA30, tính từ lúc nến xanh lại; chạm tính cả râu nến.
              Stochastic tháng (14, 3) và RSI tháng chỉ tính tháng đã xong.</li>
            <li>&quot;Cao cấp, Bài 04&quot;: RSI tuần là của tuần đã xong gần nhất. Vượt nhiều đỉnh trong một phiên tính một lần. Chờ RSI nguội là phiên đầu tiên RSI ngày dưới 60 trong 40 phiên sau khi vượt đỉnh. Đỉnh RSI lấy trong 3 phiên quanh đỉnh giá.
              Bài coi MACD tuần cắt xuống khi RSI tuần 40 đến 60 là nhiễu; cột Bài nói ghi &quot;tốt hơn thường&quot; theo nghĩa chưa phải lúc bán.</li>
            <li>&quot;Cao cấp, Bài 05&quot;: ngang nhau là lệch tối đa 3%. Vai đầu vai có đầu cao hơn hai vai từ 3%, hai vai lệch nhau tối đa 10%, đường cổ kẻ qua hai đáy. Tam giác là đỉnh sau thấp hơn, đáy sau cao hơn. Mô hình phải ngã ngũ trong 120 phiên,
              tính ở phiên đầu tiên đóng cửa qua một phía. Đáy nhỏ là chỗ giá đảo chiều từ 5%.</li>
            <li>&quot;Cao cấp, Bài 06&quot;: nến đảo chiều là thân nến ôm trọn thân nến trước, hoặc bóng dài từ 2 lần thân và 60% cây nến; ở đỉnh (đáy) là mức cao nhất (thấp nhất) của 12 tuần hoặc 60 phiên. Phân kỳ của mô hình cần cả RSI ngày và MACD ngày.
              Stochastic tuần (14, 3) và RSI tuần chỉ tính tuần đã xong. &quot;Bẫy&quot; ghi &quot;tốt hơn thường&quot; vì bài cho rằng giá sẽ bật lên.</li>
            <li>&quot;Elliott, Donchian&quot;: cạnh nằm ngang từ 10 phiên, thân nến từ 1,5 lần trung bình 20 phiên trước, như ở Bài 14; RSI 14 phiên, làm tròn. Khác với vượt đỉnh cũ lúc RSI từ 70 (Cao cấp, Bài 04): đỉnh cũ là chỗ giá đã đảo chiều từ 10%, cạnh kênh chỉ là giá cao nhất 20 phiên.
              Nến nhấn chìm giảm là thân đỏ ôm trọn thân xanh trước nó, chỉ tính khi MA50 trên MA200; vị trí theo đỉnh cao hơn của hai nến, gần đường giữa hoặc cạnh dưới là 60% dưới của kênh. Đo 30/12/2026: ở cạnh trên nằm ngang rất hiếm và không khác ngày thường; ở nửa dưới kênh thì kém ngày thường rõ, ngược bài, nên đừng bỏ qua nó vì giá đang gần hỗ trợ.
              Khung tuần: cạnh nằm ngang từ 4 tuần, RSI 14 tuần, chỉ tính tuần đã xong. Bài gọi quá mua là từ 70, nhưng mức đó mới có 25 lần nên quy tắc đo từ 65. Kết quả ngược bài và ngược khung Ngày; nhóm đo là mã hiện còn trong VN100 nên có thể đẹp hơn thực tế.</li>
            <li>&quot;Elliott, Bài 23&quot;: điểm vào thứ hai ở đây là phiên đóng cửa đầu tiên qua điểm đảo chiều cạnh vai phải, trong 120 phiên từ khi qua đường cổ, chưa từng đóng cửa ngược qua vai phải; khác với điểm vào sau khi thử lại đường cổ ở Bài 18.
              Phần lớn số lần nó trùng phiên qua đường cổ, nên kết quả gần như của điểm vào thứ nhất. Cả hai chiều đều không còn rõ từ 7/2021.</li>
            <li>&quot;Elliott, Bài 22&quot;: MA9 và EMA45 ở đây là trung bình của chính RSI (14). Tăng mạnh, giảm mạnh tính ở phiên đầu tiên đủ mọi điều kiện, sau ít nhất 10 phiên hoặc 4 tuần không có. Lùi về đường nền là RSI từng cách EMA45 từ 10 điểm, về cách không quá 5 điểm rồi cắt lên lại MA9. Khung tuần đang giảm là tuần đã xong gần nhất xếp lớp giảm, theo giá hoặc theo RSI.
              Ba quy tắc xấu kém thường phần lớn vì xu hướng giảm có sẵn: so với phiên cùng xu hướng, chỉ khung tuần còn kém thêm, và riêng xếp lớp giảm theo giá đã kém như vậy, thêm RSI không đổi được gì.</li>
            <li>&quot;Elliott, Bài 21&quot;: cân bằng sóng là đỉnh sóng 1 đóng cửa bằng hoặc cao hơn đỉnh trước nhịp giảm xuống đáy mới. Cùng những lần của &quot;Vượt đỉnh sóng 1&quot; (Bài 01), chia làm hai nhóm; hiệu giữa hai nhóm chưa đủ rõ để bỏ nhóm chưa cân bằng.</li>
            <li>&quot;Elliott, Bài 19&quot;: gap cứng là cả cây nến nằm ngoài cây nến trước, cách từ 0,1%; gap mềm chỉ có giá mở cửa cao hơn giá đóng cửa trước, và có ở khoảng 4 trong 10 phiên nên gần như không phân biệt được gì. Ốc đảo là tối đa 20 phiên có gap cứng ở cả hai đầu. Ốc đảo đỉnh vẫn kém rõ sau 20 phiên khi so với phiên cùng xu hướng hoặc cùng đà giá; gap cứng xuống thì không, phần lớn mức kém của nó là xu hướng có sẵn.</li>
            <li>&quot;Elliott, Bài 18&quot;: ba đỉnh, ba đáy là ba đỉnh hoặc ba đáy liền nhau lệch nhau không quá 3%; rất hiếm nên số đo còn yếu. Thử lại đường cổ là đóng cửa về cách đường cổ dưới 1% hoặc qua lại bên kia trong 20 phiên, rồi trong 20 phiên nữa quay đi. Khoảng một phần ba số mẫu không thử lại, và đó là những lần giá chạy mạnh nhất, nên chờ điểm vào thứ hai sẽ lỡ chúng.</li>
            <li>&quot;Elliott, Bài 17&quot;: Stochastic dài là (13, 8) so với trung bình 3 phiên của nó, Stochastic ngắn là (7, 3, 5); bài không cho số trung bình của đường dài nên phần mềm chọn 3. Lúc mua, lúc bán là phiên Stochastic ngắn cắt trở lại theo chiều của hai đường kia. Phân kỳ ba lần là ba đỉnh hoặc ba đáy liền nhau, mỗi lần đều phân kỳ với lần trước và giá đã đóng cửa qua Confirm cuối; rất hiếm nên số đo còn yếu.
              Stochastic ngắn cắt lên khi MACD dốc xuống: chưa nên coi là tín hiệu xấu riêng, dù từ 7/2021 kém thường rõ sau 20 phiên. Khoảng một nửa mức kém là do MACD đang dốc xuống sẵn; ở cùng trạng thái đó, cắt lên và cắt xuống cho kết quả như nhau sau 20 phiên, và đổi số của Stochastic thì phần kém thêm không còn rõ.</li>
            <li>&quot;Elliott, Bài 16&quot;: mua đuổi là phiên đầu tiên đóng cửa trên MA30 sau 5 phiên ở dưới, khi EMA6 và MA10 chưa cùng ở trên; chờ cắt là nến Heiken Ashi xanh đầu tiên có cả hai đường trên MA30 trong 40 phiên sau đó. Quá mua là Stochastic (13, 8) trên 80, khung tuần chỉ tính tuần đã xong.
              Nhịp hồi tính ở nến Heiken Ashi đỏ lại, chạm tính cả râu nến. Đo 30/12/2026: phá vỡ đủ ba bước kém hơn thường, ngược bài; nhịp hồi chỉ chạm EMA6, MA10 kém hơn thường nhưng phần lớn là do xu hướng giảm đang có, và từ 7/2021 không còn rõ; mua đuổi hay chờ cắt không khác nhau rõ.</li>
            <li>&quot;Elliott, Bài 15&quot;: khung tháng tăng là MACD tháng dương hoặc trên Signal, khung tuần tăng là MACD tuần trên Signal, chỉ tính tháng và tuần đã xong. Đo 30/12/2026: trước 7/2021 hơn ngày thường rõ, từ đó đến nay kém rõ, nên cộng cả giai đoạn thì không rõ.</li>
            <li>&quot;Elliott, Bài 14&quot;: vượt hay thủng kênh Donchian là phiên đầu tiên trong 20 phiên đóng cửa qua cạnh của 20 phiên trước; nằm ngang là cạnh không đổi từ 10 phiên, thân lớn là từ 1,5 lần trung bình 20 phiên trước, app chọn vì bài không cho số. Đủ bốn bước cần thêm Williams %R 5 và 20 phiên
              trên mức 50 và đi lên, MACD dương hoặc trên Signal, Stochastic dài (13, 8) đi lên, Stochastic ngắn (7, 3, 5) cắt lên trong 5 phiên. Williams %R 20 phiên trên 50 chính là đóng cửa trên đường giữa kênh, nên đừng tính là hai bằng chứng. Đo 30/12/2026: không quy tắc nào khác ngày thường rõ theo hướng bài nói;
              Williams %R lên trên 50 còn kém hơn thường sau 60 phiên.</li>
            <li>&quot;Elliott, Bài 13&quot;: sóng 5 cụt và hai nhịp chỉnh liền nhau dùng đảo chiều 5%; hai nhịp nối nhau như sóng 2 và 4, flat hoặc zigzag theo mức của Bài 03, các kiểu flat tính là một. Nhịp giảm đầu từ đỉnh dùng đảo chiều 10%, sóng con 4%, chưa lùi hết nhịp tăng, đúng 5 sóng con; gần giống
              quy tắc 5, 9, 13 sóng của Bài 11 nên đừng tính là hai bằng chứng. Đo 30/12/2026: cả giai đoạn không quy tắc nào khác ngày thường rõ.</li>
            <li>&quot;Elliott, Bài 12&quot;: MACD (12, 26, 9) và Stochastic (14, 3) theo ngày; đỉnh, đáy và đi ngang theo mức đảo chiều 5%, app chọn vì bài không cho số. Suy yếu là hai phiên liền MACD đi xuống khi đang dưới Signal, tính ở phiên đầu. Histogram của một đỉnh, đáy là cột xa 0 nhất trong 3 phiên quanh
              nó, chia cho giá. Đo 29/12/2026: chỉ hai quy tắc báo xấu của MACD rõ; Stochastic xuống tới 20 khi đi ngang lại kém ngày thường sau 60 phiên, ngược bài. Đã thử nhiều biến thể, nên một kết quả rõ vẫn có thể do may rủi.</li>
            <li>&quot;Elliott, Bài 11&quot;: kênh cuối là đường qua đáy sóng 2 và 4 của 5 sóng tăng đúng ba nguyên tắc (đảo chiều 10%), chờ tối đa 120 phiên từ đỉnh sóng 5, bỏ khi có đỉnh mới trước. Kênh của nhịp chỉnh (đảo chiều 5%) kẻ qua đỉnh cũ và đỉnh B, song song qua đáy A; flat tiêu
              chuẩn chỉ xét đỉnh B. Số sóng của nhịp giảm đếm theo mức đảo chiều 4%, app chọn vì bài không cho cỡ sóng; bài gọi 5, 9, 13 là sóng đẩy. Đo 29/12/2026: không quy tắc nào khác ngày thường rõ, nên vượt đỉnh B không phải lý do để mua tối đa.</li>
            <li>&quot;Elliott, Bài 10&quot;: đỉnh, đáy đảo chiều từ 10%. Vượt đỉnh là phiên đầu tiên đóng cửa trên đỉnh gần nhất đã biết; đỉnh RSI cũ là RSI ngày cao nhất trong 5 phiên quanh đỉnh đó, app chọn vì bài không cho số. RSI của sóng 3, 5 là mức cao nhất trong sóng.
              Đo 29/12/2026: có RSI xác nhận hơn ngày thường 1,9 điểm % sau 20 phiên, không có xác nhận cũng hơn 1,2 điểm %, cả hai rõ nhưng sau 60 phiên thì không; ở mức đảo chiều 5% và 7% không quy tắc nào rõ. Vì vậy thiếu xác nhận của RSI không phải lý do để bán.</li>
            <li>&quot;Elliott, Bài 09&quot;: đỉnh, đáy đảo chiều từ 5%. Đủ kết cấu là flat hoặc zigzag theo mức của Bài 03, trong một nhịp tăng; bài đòi lùi ít nhất 1/3, còn thời gian thì không cho số nên app so với độ dài nhịp tăng. Tam giác phải đủ năm sóng A đến E và chưa lùi hết nhịp
              tăng; khối lượng là trung bình một phiên của từng sóng. Đo 29/12/2026: không quy tắc nào khác ngày thường rõ, ở mức đảo chiều 4%, 5%, 7% hay 10%, trước hay từ 7/2021.</li>
            <li>&quot;Elliott, Bài 08&quot;: mốc 1,382 và 2, kênh tạm tính trên đỉnh, đáy đảo chiều từ 10%; kênh nhịp chỉnh từ 5% như Bài 03, là đường qua đỉnh của nhịp tăng và đỉnh thấp hơn sau đó. Bài không cho số cho &quot;về kiểm tra lại&quot;, app chọn: trong 20 phiên, giá thấp nhất cách biên kênh
              tối đa 1%, rồi đóng cửa cao hơn phiên trước. Kết quả của hai quy tắc kênh nhịp chỉnh chỉ rõ ở mức đảo chiều 5%; ở 7% và 10% thì không rõ. Tuần tăng đếm từ đáy, bỏ qua tuần giảm như bài dặn.</li>
            <li>&quot;Elliott, Bài 07&quot;: bài chỉ nói nến ngược chiều bé và ít, app chọn mức: trong 20 phiên có tối đa 6 phiên ngược chiều, mỗi phiên trung bình không quá 60% phiên thuận chiều, tính theo giá đóng cửa. Kết quả của quy tắc này đổi theo ngày lấy
              mẫu: đo 29/12/2026, bốn cách lấy mẫu cho phần hơn sau 60 phiên từ 1,5 đến 5,7 điểm %, chỉ một cách rõ. Kênh 0-2 là đường qua đỉnh sóng 1, song song với đường nối điểm 0 và đáy sóng 2; đảo chiều 10% thì rõ, 5% và 7% thì không.</li>
            <li>&quot;Elliott, Bài 06&quot;: đỉnh, đáy đảo chiều từ 10%. Thời gian của nhịp lùi tính từ đỉnh, của nhịp tăng từ đáy trước tới đỉnh. Bài cho rằng chỉnh quá nhanh là chưa xong, nên cột Bài nói ghi &quot;tốt hơn thường&quot; khi nhịp lùi đã đủ dài. Phần lớn các lần
              đang lùi lâu thì giá cũng đã dưới MA200, và trong nhóm đó không thấy khác biệt rõ (đo 29/12/2026).</li>
            <li>&quot;Elliott, Bài 04&quot;: đỉnh, đáy đảo chiều từ 5%. Nhịp chỉnh kép là hai nhịp chỉnh (mỗi nhịp là flat hoặc zigzag theo mức của Bài 03) nối bằng một sóng X, chưa lùi hết nhịp tăng. Độ dài sóng Y tính ở đúng phiên đó, từ 3 phiên trở lên, khi chưa biết đáy.
              Cạn khối lượng là trung bình 5 phiên trước ngày phá lên dưới 80% trung bình 50 phiên. 5 sóng mất điểm đầu chỉ tính khi chưa có đỉnh mới (hoặc đáy mới với 5 sóng giảm); chiều giảm là app xét ngược lại, bài chỉ nói chiều tăng.</li>
            <li>&quot;Elliott, Bài 03&quot;: nhịp chỉnh A-B-C nằm trong một nhịp tăng, đỉnh, đáy đảo chiều từ 5% vì nhịp chỉnh nhỏ hơn sóng chính, tính từ lúc biết đáy C. Mức phân loại giống nút Đếm nhịp chỉnh ở Xu hướng. Flat tiêu chuẩn chỉ có 49 lần, phần hơn ngày thường đến từ 12 lần trước giữa 2021; 37 lần từ đó đến nay không rõ (đo 28/12/2026). Tam giác không đòi trước đó phải tăng, vì đòi thì chỉ còn 6 lần.</li>
            <li>&quot;Elliott, Bài 02&quot;: sóng chéo là 5 sóng có sóng 4 chạm vùng giá sóng 1, và sóng 1, 3, 5 ngắn dần hoặc dài dần; không xét được cấu trúc sóng con của bài.</li>
            <li>&quot;Elliott, Bài 01&quot;: sóng là các đỉnh, đáy đảo chiều từ 10%, chỉ bắt đầu đếm từ một đáy thấp hơn đáy trước. Đổi mức 10% thì ra cách đếm khác, nên đây là đo từng dấu hiệu của bài, không phải một cách đếm sóng đúng.
              Vượt đỉnh sóng 1 tính khi giá chưa đóng cửa dưới đáy sóng 2. Ba nguyên tắc: sóng 2 không thủng chân sóng 1, sóng 3 không ngắn nhất, sóng 4 không chạm đỉnh sóng 1. Khối lượng là trung bình mỗi phiên của từng sóng.</li>
            <li>Phá đỉnh là lần đầu đóng cửa trên đỉnh cũ trong 250 phiên từ khi biết đó là đỉnh. Giá quay về tính khi đã lên hơn đỉnh 5% rồi về lại trong 2%, trong 60 phiên.</li>
          </ul>
        </details>
        <p className="caption">Tính tháng {kept.month.split("-").reverse().join("/")}, mỗi tháng một lần. Đây là quá khứ, chưa trừ phí giao dịch của cổ phiếu, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
