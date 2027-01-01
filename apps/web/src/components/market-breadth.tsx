"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { MarketFalls, type Falls } from "./market-falls";
import { linePath } from "./sjc-gap";

type Group = { tickers: number; median: number | null };
type Move = { sessions: number; index: number; up: number; down: number; groups: { banks: Group; vn30: Group; rest: Group } };
type Episode = { date: string; rise: number; up: number; down: number; after: number | null; worst: number | null };
type Record60 = { counted: number; up: number; median: number | null; median_worst: number | null };
export type Breadth = { reason: null; end: string; tickers: number; not_read: number; vn30_as_of: string | null; above_ma50: { above: number; counted: number }; moves: Move[];
  line: { date: string; index: number; ad: number }[]; state: "weak_rise" | "broad_rise" | "no_rise" | null;
  history: { from: string; episodes: Episode[]; weak: Record60; usual: Record60 } | null; falls?: Falls | null; lopsided?: Lopsided; orders?: Orders | null; vn100_as_of?: string | null; joined?: { date: string; tickers: number } | null };
type Session = { date: string; up: number; down: number; way: "up" | "down" | null; low: boolean; index: number };
export type Lopsided = { last: Session; recent: Session[]; since: string | null; groups: Record<"up_low" | "low" | "up" | "down" | "usual", Record60> };
/** VN100's tickers with EMA6, MA10, MA30 in the order of a fall or of a rise; higher: the share of sessions with more of them falling than now. */
export type Orders = { down: number; up: number; counted: number; share: number; since: string; median: number; higher: number; high: number; marks: string[]; past: Record60; usual: Record60;
  line: { date: string; share: number }[] };
type Missing = { reason: "no_prices" | "no_index" };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: number) => `${v > 0 ? "+" : ""}${formatRatio(String(v), 1)}`;
const tone = (v: number | null) => (v === null || v === 0 ? "" : v > 0 ? "positive" : "negative");
const GROUPS: ["banks" | "vn30" | "rest", string][] = [["banks", "Ngân hàng"], ["vn30", "VN30"], ["rest", "Các mã còn lại"]];

export function breadthLead(b: Breadth): string {
  const m = b.moves[0], counts = `${m.up} mã tăng, ${m.down} mã giảm`;
  const index = `VN-Index ${pct(m.index)} trong ${m.sessions} phiên`;
  if (b.state === "weak_rise") return `${index} nhưng đa số mã giảm: ${counts}.`;
  if (b.state === "broad_rise") return `${index} và đa số mã không giảm: ${counts}.`;
  return `${index}; ${counts}.`;
}

export function recordText(r: Record60): string {
  if (r.median === null || r.median_worst === null) return "chưa có lần nào đủ 60 phiên";
  return `tăng ${r.up}/${r.counted} lần, đứng giữa ${pct(r.median)}, giảm sâu nhất đứng giữa ${pct(r.median_worst)}`;
}

const times = (name: string, a: number, b: number) => (b === 0 ? "không có mã nào ở chiều kia" : `số mã ${name} gấp ${formatDecimal((a / b).toFixed(2), 1)} lần`);
/** One session's rising and falling tickers, and whether one side was at least four times the other. */
export function sessionText(s: Session): string {
  const head = `Phiên ${dmy(s.date)}: ${s.up} mã tăng, ${s.down} mã giảm`;
  if (s.way === "up") return `${head}, ${times("tăng", s.up, s.down)}${s.low ? ", khi VN-Index đang thấp hơn đỉnh một năm từ 15%" : ""}`;
  if (s.way === "down") return `${head}, ${times("giảm", s.down, s.up)}`;
  return `${head}, không bên nào gấp 4 lần bên kia`;
}

/** Phiên một chiều (DHE Bài 08, 27/12/2026): sessions almost every ticker went one way, and VN-Index 60 sessions after the past ones. */
function OneWay({ d }: { d: Lopsided }) {
  const g = d.groups;
  return (
    <div role="group" aria-label="Phiên một chiều">
      <h3>Phiên một chiều</h3>
      <p>{sessionText(d.last)}.</p>
      {d.recent.length > 0 ? <details><summary>{d.recent.length} phiên một chiều trong 60 phiên gần nhất</summary>
        <ul>{[...d.recent].reverse().map((s) => <li key={s.date}>{sessionText(s)}; VN-Index {pct(s.index)}.</li>)}</ul></details> : <p>60 phiên gần nhất không có phiên nào một bên gấp 4 lần bên kia.</p>}
      {d.since && <details><summary>60 phiên sau những phiên như vậy</summary>
        <ul>
          <li>Số mã tăng gấp 4 lần khi VN-Index thấp hơn đỉnh một năm từ 15%: {recordText(g.up_low)}. Phiên bất kỳ ở vùng thấp đó: {recordText(g.low)}.</li>
          <li>Mọi phiên số mã tăng gấp 4 lần: {recordText(g.up)}.</li>
          <li>Mọi phiên số mã giảm gấp 4 lần: {recordText(g.down)}.</li>
          <li>Bình thường: {recordText(g.usual)}.</li>
        </ul>
        <p className="caption">Tính từ {dmy(d.since)}, các lần trong một nhóm cách nhau ít nhất 20 phiên. Bài học coi phiên tăng áp đảo ở vùng đáy là báo hiệu tăng mạnh, phiên giảm áp đảo ở vùng đỉnh là báo hiệu sụt. Khi làm đã thử 9 cách đặt ngưỡng ở hai mốc:
          chiều tăng chỉ 1 trong 18 phép so thấy khác biệt rõ, nên mới là gợi ý; chiều giảm không thấy đúng.</p>
      </details>}
    </div>
  );
}

const whole = (v: number) => formatRatio(String(v), 0);
export function orderText(o: Orders): string {
  const side = whole(o.share) === whole(o.median) ? "bằng" : o.share > o.median ? "cao hơn" : "thấp hơn";
  return `${o.down}/${o.counted} mã VN100 đang xếp lớp giảm, ${o.up} mã xếp lớp tăng. Tỷ lệ ${whole(o.share)} ${side} mức giữa ${whole(o.median)} của các phiên từ ${dmy(o.since)}; ${whole(o.higher)} số phiên có tỷ lệ cao hơn.`;
}
export const orderPast = (o: Orders) => `60 phiên sau khi tỷ lệ lên từ ${whole(o.high)}, VN-Index ${recordText(o.past)}. Bình thường: ${recordText(o.usual)}.`;

/** VN100 xếp lớp (30/12/2026): whether a weak ticker is weak alone or with the market. */
function OrderShare({ o, asOf }: { o: Orders; asOf?: string | null }) {
  return (
    <div role="group" aria-label="VN100 xếp lớp">
      <h3>VN100 xếp lớp</h3>
      <p>{orderText(o)}</p>
      <Line title={`Tỷ lệ mã xếp lớp giảm, ${o.line.length} phiên (%)`} values={o.line.map((p) => p.share * 100)} digits={0} />
      <p className="caption">Khi phần lớn mã cùng xếp lớp giảm, một mã đang giảm chủ yếu là giảm cùng thị trường; khi tỷ lệ thấp, mã đó đang yếu riêng.</p>
      <details><summary>Những lần tỷ lệ lên từ {whole(o.high)}</summary>
        <p>{orderPast(o)}</p>
        {o.marks.length > 0 && <p>Các phiên đầu: {[...o.marks].reverse().map(dmy).join(", ")}.</p>}
        <p className="caption">Mỗi lần là phiên đầu tiên từ {whole(o.high)} sau hơn 20 phiên không có. Ít lần nên chưa kết luận được là sắp hồi hay còn giảm. Xếp lớp giảm là EMA6 dưới MA10 dưới MA30, xếp lớp tăng thì ngược lại, còn lại là lẫn lộn.
          Danh sách VN100 {asOf ? `ngày ${dmy(asOf)}` : "đang lưu"} được dùng cho cả các năm trước, nên thiếu những mã đã rời nhóm.</p>
      </details>
    </div>
  );
}

const W = 600, H = 90;
function Line({ title, values, digits }: { title: string; values: number[]; digits: number }) {
  const lo = Math.min(...values), hi = Math.max(...values), text = (v: number) => formatDecimal(v.toFixed(digits), digits);
  return (
    <figure className="mb-line">
      <figcaption className="caption">{title}: {text(values[0])} → <strong>{text(values.at(-1)!)}</strong> (thấp nhất {text(lo)}, cao nhất {text(hi)})</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} className="sg-chart" role="img" aria-label={`${title} từ ${text(values[0])} đến ${text(values.at(-1)!)}`}>
        <path d={linePath(values, hi > lo ? [lo, hi] : [lo - 1, hi + 1], W, H)} className="sg-line" />
      </svg>
    </figure>
  );
}

/** Độ rộng thị trường (DHE Bài 01, 27/12/2026): whether the whole exchange goes the way VN-Index goes. */
export function MarketBreadth() {
  const [b, setB] = useState<Breadth | Missing | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Breadth | Missing>("market/breadth").then(setB, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const h = b && b.reason === null ? b.history : null;
  const cell = (v: number | null, label: string) => <td data-label={label} className={`num ${tone(v)}`}>{v === null ? "—" : pct(v)}</td>;
  return (
    <section className="surface" aria-label="Độ rộng thị trường">
      <h2>Độ rộng thị trường</h2>
      <p className="caption">Cả sàn có đi cùng VN-Index không, hay chỉ vài mã lớn kéo chỉ số.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!b && !error && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {b?.reason && <p className="notice">{b.reason === "no_index" ? "Chưa đủ lịch sử VN-Index." : "Kho giá chưa có mã nào."}</p>}
      {b && b.reason === null && <>
        <p data-testid="mb-lead" className={b.state === "weak_rise" ? "notice" : undefined}><strong>{breadthLead(b)}</strong></p>
        <p>Phiên {dmy(b.end)}: {b.above_ma50.above}/{b.above_ma50.counted} mã đóng cửa trên trung bình 50 phiên của chính mình.</p>
        {b.joined && <p className="caption" data-testid="mb-joined">{b.joined.tickers} mã chuyển từ HNX sang HOSE ngày {dmy(b.joined.date)} chỉ được tính từ ngày đó: so sánh 20 phiên cần đủ 20 phiên ở HOSE, trung bình 50 phiên cần đủ 50 phiên.</p>}
        <Line title={`VN-Index, ${b.line.length} phiên`} values={b.line.map((p) => p.index)} digits={0} />
        <Line title="Đường tăng trừ giảm (A–D), cộng dồn số mã" values={b.line.map((p) => p.ad)} digits={0} />
        {b.falls && <MarketFalls f={b.falls} />}
        {b.lopsided && <OneWay d={b.lopsided} />}
        {b.orders && <OrderShare o={b.orders} asOf={b.vn100_as_of} />}
        <table className="fv-table" aria-label="Mức tăng theo nhóm">
          <thead><tr><th>Mã đứng giữa của nhóm</th>{b.moves.map((m) => <th key={m.sessions} className="num">{m.sessions} phiên</th>)}</tr></thead>
          <tbody>
            <tr><td data-label="Nhóm">VN-Index</td>{b.moves.map((m) => <td key={m.sessions} data-label={`${m.sessions} phiên`} className={`num ${tone(m.index)}`}>{pct(m.index)}</td>)}</tr>
            {GROUPS.map(([id, name]) => <tr key={id}><td data-label="Nhóm">{name} ({b.moves[0].groups[id].tickers} mã)</td>
              {b.moves.map((m) => <td key={m.sessions} data-label={`${m.sessions} phiên`} className={`num ${tone(m.groups[id].median)}`}>{m.groups[id].median === null ? "—" : pct(m.groups[id].median!)}</td>)}</tr>)}
            <tr><td data-label="Nhóm">Mã tăng / giảm</td>{b.moves.map((m) => <td key={m.sessions} data-label={`${m.sessions} phiên`} className="num">{m.up} / {m.down}</td>)}</tr>
          </tbody>
        </table>
        {h ? <details><summary>Những lần VN-Index tăng từ 3% trong 20 phiên mà đa số mã giảm</summary>
          <p>60 phiên sau những lần đó, VN-Index {recordText(h.weak)}. Bình thường: {recordText(h.usual)}.</p>
          {h.episodes.length > 0 && <table className="fv-table" aria-label="Các lần tăng mà đa số mã giảm">
            <thead><tr><th>Phiên</th><th className="num">VN-Index 20 phiên trước đó</th><th className="num">Mã tăng / giảm</th><th className="num">60 phiên sau</th><th className="num">Giảm sâu nhất</th></tr></thead>
            <tbody>{[...h.episodes].reverse().map((e) => <tr key={e.date}><td data-label="Phiên">{dmy(e.date)}</td>{cell(e.rise, "20 phiên trước đó")}
              <td data-label="Mã tăng / giảm" className="num">{e.up} / {e.down}</td>{cell(e.after, "60 phiên sau")}{cell(e.worst, "Giảm sâu nhất")}</tr>)}</tbody>
          </table>}
          <p className="caption">Dấu hiệu yếu: ít lần, kết quả rất khác nhau và đổi theo ngưỡng chọn. Tính từ {dmy(h.from)}, các lần cách nhau ít nhất 20 phiên; “bình thường” là mốc cứ 20 phiên một lần.</p>
        </details> : <p className="muted">Kho chưa đủ 150 mã có giá 50 phiên nên chưa so được với quá khứ.</p>}
        <p className="caption">Giá đã điều chỉnh của {b.tickers} mã đang niêm yết trên HOSE, thiếu các mã đã hủy niêm yết. Một mã có thể vừa là ngân hàng vừa thuộc VN30
          {b.vn30_as_of && ` (danh sách ngày ${dmy(b.vn30_as_of)})`}. Chỉ mô tả, không phải khuyến nghị.
          {b.not_read > 0 && ` ${b.not_read} mã lâu chưa đọc được giá nên không tính.`}</p>
      </>}
    </section>
  );
}
