"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatRatio, formatVnd, parseMoneyInput } from "../lib/format";

const LAYERS = [["deposit", "Tiền gửi"], ["bond", "Trái phiếu"], ["gold", "Vàng"], ["stocks", "Cổ phiếu"], ["crypto", "Tiền số"]] as const;
const CELLS = [["cheap_strong", "Rẻ, tiền mạnh"], ["cheap_weak", "Rẻ, tiền yếu"], ["dear_strong", "Đắt, tiền mạnh"], ["dear_weak", "Đắt, tiền yếu"]] as const;
type Layer = (typeof LAYERS)[number][0];
type Cell = (typeof CELLS)[number][0];
type Typed = Record<Layer, { gain: string; loss: string } | null>;
type Limit = { limit: string; over: string | null } | null;
type Past = { from: number; to: number; covered: string; average: string; losing: number; worst: { year: number; rate: string; parts: { id: Layer; points: string }[] }; layers: Partial<Record<Layer, { year: number; rate: string }>> };
type Fall = { rate: string; peak: string; trough: string; back: string | null; missing: number };
type Direction = "up" | "flat" | "down";
type Counted = { months: number; spells: number; median: string | null; rose: string | null };
type Span = { back: number; from: string | null; now: { direction: Direction; date: string; value: string; change: string } | null; rows: (Counted & { direction: Direction })[]; all: Counted | null };
type GapRow = "wide" | "narrow" | "cheap" | "dear" | "dear_wide" | "all";
type Gap = { now: { date: string; pe: string; earnings: string; yield: string; yield_date: string; gap: string; middle: string | null; wide: boolean | null } | null; from: string | null; rows: (Counted & { id: GapRow })[]; gap_parts: boolean | null; pe_parts: boolean | null };
type MixView = { shares: Record<Layer, string>; assumed: { gain: string | null; loss: string | null; missing: Layer[]; parts: { id: Layer; share: string; gain: string; loss: string }[] }; past: Past | null; fall: Fall | null; limit: Limit; past_limit: Limit };
type Moved = { id: Layer; by: string; growth: string | null; points: string | null };
type Effect = { id: string; on: string; why: string; to: string | null; days: number | null; moved: Moved[]; difference: string | null; reason: string | null };
type Bond = { date: string; value: string; change: string | null; from: string | null } | null;
type Note = { id: string; quarter: string; on: string; reason: string; bond: Bond; cell: Cell | null; off: Partial<Record<Layer, string>> };
type Row = { id: Layer; share: string | null; target: string | null };
type View = { versions: Record<"outlook" | "deploy" | "quarter", number>; phase: string | null; budget_status: string; limit: string | null; outlook: Typed; held: MixView | null; target: MixView | null; index_fall: { rate: string; peak: string; trough: string } | null; yield_rule: { spans: Span[]; supported: boolean | null }; yield_gap: Gap;
  deploy: { plan: Record<Cell, number> | null; now: { cell: Cell; date: string; since: string; pe: string; median: string; fast: string; slow: string; scope_change?: boolean } | null;
    record: { cell: Cell; sessions: number; spells: number; median: string | null; up: string | null }[]; from: string | null; cap: string | null; held: string | null;
    position: { percent: number; allowed: string; room: string | null; over: string | null } | null };
  quarter: { now: string; reviewed: boolean; bond: Bond; rows: Row[]; notes: Note[]; changes: Effect[] } };
type Send = (part: "outlook" | "deploy" | "quarter", body: object) => Promise<string | null>;
type Grid = Record<Layer, { gain: string; loss: string }>;

const NAME = Object.fromEntries(LAYERS) as Record<Layer, string>;
const CELL = Object.fromEntries(CELLS) as Record<Cell, string>;
const LESSON: Grid = { deposit: { gain: "4", loss: "0" }, bond: { gain: "10", loss: "5" }, gold: { gain: "15", loss: "7" }, stocks: { gain: "20", loss: "10" }, crypto: { gain: "", loss: "" } };
const NO_BUDGET: Record<string, string> = { no_total: "Chưa có Tháp tài sản nên chưa biết tỷ trọng đang có và hạn mức cổ phiếu.", no_risk: "Chưa có nhóm rủi ro nên chưa có hạn mức cổ phiếu." };
const NO_EFFECT: Record<string, string> = { other_phase: "Đổi mục tiêu của giai đoạn lãi suất khác, chưa áp dụng nên không so.", first: "Đặt lần đầu, chưa có tỷ trọng cũ để so.", cleared: "Đã xóa mục tiêu nên không so.", today: "Mới đổi, chưa có ngày nào để so.",
  no_price: "Chưa đủ giá của các lớp đã đổi nên chưa so được." };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const comma = (v: string) => v.replace(".", ",");
const signed = (v: number, digits = 1) => { const t = Math.abs(v).toFixed(digits).replace(".", ","); return Number(t.replace(",", ".")) === 0 ? t : `${v < 0 ? "−" : "+"}${t}`; };
const pct = (ratio: string) => `${signed(Number(ratio) * 100)}%`;
const points = (ratio: string) => `${signed(Number(ratio) * 100)} điểm`;
const monthName = (m: string) => m.split("-").reverse().join("/");
const quarterName = (q: string) => `quý ${q.slice(6)}/${q.slice(0, 4)}`;

/** What is typed to the API's shape: a layer left blank is unset, one half filled or out of range is refused with its name. */
export function readOutlook(grid: Grid): { ok: Typed } | { error: string } {
  const ok = {} as Typed;
  for (const [l, name] of LAYERS) {
    const { gain, loss } = grid[l];
    if (!gain.trim() && !loss.trim()) { ok[l] = null; continue; }
    const g = parseMoneyInput(gain), d = parseMoneyInput(loss);
    if (g === null || d === null || Number(g) > 200 || Number(d) > 100) return { error: `${name}: nhập cả lời kỳ vọng (0 đến 200) và lỗ tối đa (0 đến 100).` };
    ok[l] = { gain: g, loss: d };
  }
  return { ok };
}

/** The layers where the owner's accepted loss is smaller than the worst year that really was. */
export function tooHopeful(typed: Typed, past: Past | null): { id: Layer; typed: number; rate: number; year: number }[] {
  return LAYERS.flatMap(([l]) => { const was = past?.layers[l], loss = typed[l]?.loss; return was && loss !== undefined && Number(was.rate) * 100 < -Number(loss) ? [{ id: l, typed: Number(loss), rate: Number(was.rate), year: was.year }] : []; });
}

function limitText(l: Limit): string {
  return !l ? "" : l.over === null ? ` Trong mức ${comma(l.limit)}% bạn chịu được.` : ` Vượt mức ${comma(l.limit)}% bạn chịu được ${formatRatio(l.over).slice(0, -1)} điểm.`;
}

/** The deepest fall from a peak, for a year's closing figure hides it. */
export function fallText(f: Fall): string {
  const short = f.missing ? ` ${f.missing} tháng thiếu giá nên không tính.` : "";
  if (Number(f.rate) > -0.0005) return `Tính theo cuối tháng, chưa lần nào giảm từ đỉnh.${short}`;
  return `Từ đỉnh cuối tháng ${monthName(f.peak)} đến đáy cuối tháng ${monthName(f.trough)}, ${f.back ? `về lại mức cũ vào tháng ${monthName(f.back)}` : "chưa về lại mức cũ trong các năm này"}.${short}`;
}

function MixResult({ title, mix, typed }: { title: string; mix: MixView; typed: Typed }) {
  const { assumed, past, fall } = mix, most = [...assumed.parts].sort((a, b) => Number(b.loss) - Number(a.loss))[0];
  const hope = tooHopeful(typed, past);
  return (
    <article aria-label={title}>
      <h3>{title}</h3>
      <p className="caption">{LAYERS.filter(([l]) => Number(mix.shares[l]) > 0).map(([l, name]) => `${name.toLowerCase()} ${formatRatio(mix.shares[l], 1)}`).join(", ")}</p>
      {assumed.gain !== null && assumed.loss !== null
        ? <p><strong>Theo số bạn đặt: lời {pct(assumed.gain)} một năm, lỗ tối đa {formatRatio(assumed.loss)}.</strong>{limitText(mix.limit)}
          {mix.limit?.over && most ? ` Phần lớn nhất là ${NAME[most.id].toLowerCase()} (${formatRatio(most.loss).slice(0, -1)} điểm).` : ""}</p>
        : <p className="notice">Chưa tính được: chưa đặt lời, lỗ cho {assumed.missing.map((l) => NAME[l].toLowerCase()).join(", ")}.</p>}
      {past ? <>
        <p><strong>Đúng tỷ trọng này đã từng: năm tệ nhất {pct(past.worst.rate)} ({past.worst.year})</strong>, bình quân {pct(past.average)} một năm từ {past.from} đến {past.to}, {past.losing} năm lỗ.
          {Number(past.worst.rate) < 0 ? ` Phần lớn nhất của năm tệ nhất là ${NAME[past.worst.parts[0].id].toLowerCase()} (${points(past.worst.parts[0].points)}).` : ""}</p>
        {fall && <p><strong>Giảm sâu nhất từ đỉnh: {pct(fall.rate)}.</strong> {fallText(fall)}{limitText(mix.past_limit)}</p>}
        {Number(past.covered) < 0.9999 && <p className="caption">Tiền số không có số nhiều năm, nên phần đã xảy ra chỉ tính trên {formatRatio(past.covered, 1)} còn lại.</p>}
        {hope.length > 0 && <ul className="bm-list" aria-label={`Giả định nhẹ hơn thực tế: ${title}`}>{hope.map((h) => <li key={h.id}>{NAME[h.id]}: bạn đặt lỗ tối đa {String(h.typed).replace(".", ",")}%, năm {h.year} đã là {pct(String(h.rate))}.</li>)}</ul>}
      </> : <p className="caption">Chưa có số từng năm của các lớp này.</p>}
    </article>
  );
}

const DIRECTION: Record<Direction, string> = { up: "tăng", flat: "đi ngang", down: "giảm" };

export function verdict(supported: boolean | null): string {
  return supported === null ? "Chưa đủ số để kiểm." : supported ? "Kho ủng hộ quy tắc này: sau khi lợi suất tăng, VN-Index kém hơn mọi tháng ở cả hai cách đo." : "Kho chưa ủng hộ rõ quy tắc này: sau khi lợi suất tăng, VN-Index không kém hơn một cách nhất quán.";
}

const GAP_ROWS: Record<GapRow, string> = { wide: "Khoảng cách rộng", narrow: "Khoảng cách hẹp", cheap: "P/E rẻ", dear: "P/E đắt", dear_wide: "P/E đắt nhưng khoảng cách rộng", all: "Mọi tháng" };

export function gapVerdict(gap: boolean | null, pe: boolean | null): string {
  if (gap === null) return "Chưa đủ số để kiểm.";
  const own = gap ? "Khoảng cách rộng từng đi trước những năm tốt hơn khoảng cách hẹp." : "Khoảng cách chưa báo trước được gì: sau khi rộng, VN-Index không tốt hơn sau khi hẹp một cách nhất quán.";
  return pe === null ? own : `${own} ${pe ? "Riêng P/E rẻ hay đắt thì có tách được." : "Riêng P/E rẻ hay đắt cũng không tách được."}`;
}

function CountCells({ r }: { r: Counted }) {
  return <><td data-label="VN-Index sau 12 tháng" className="num">{r.median ? pct(r.median) : "chưa có"}</td><td data-label="Tỷ lệ tăng" className="num">{r.rose ? `${Math.round(Number(r.rose) * 100)}%` : "chưa có"}</td><td data-label="Số tháng" className="num">{r.months}</td><td data-label="Số đợt" className="num">{r.spells}</td></>;
}

function GapBlock({ gap }: { gap: Gap }) {
  const now = gap.now;
  return (
    <section className="surface" aria-label="Cổ phiếu trả hơn trái phiếu bao nhiêu">
      <h2>Cổ phiếu trả hơn trái phiếu bao nhiêu</h2>
      <p className="caption">E/P là lợi nhuận các công ty làm ra trên mỗi 100 đồng giá cổ phiếu, tức 100 chia P/E. Khoảng cách là E/P của VN-Index trừ lợi suất trái phiếu Chính phủ 10 năm.</p>
      {now ? <><p data-testid="ap-gap"><strong>Khoảng cách hiện tại: {signed(Number(now.gap), 2)} điểm</strong>{now.middle !== null ? `, ${now.wide ? "rộng" : "hẹp"} so với mức giữa 5 năm ${signed(Number(now.middle), 2)} điểm` : ", chưa đủ 5 năm để so"}.</p>
        <p className="caption">E/P {comma(now.earnings)}% (P/E {comma(now.pe)}, phiên {dmy(now.date)}); lợi suất 10 năm {comma(now.yield)}% (ngày {dmy(now.yield_date)}).</p></>
        : <p className="notice">Chưa có P/E của VN-Index hoặc lợi suất 10 năm cùng ngày trong kho.</p>}
      <p data-testid="ap-gap-past"><strong>{gapVerdict(gap.gap_parts, gap.pe_parts)}</strong></p>
      {gap.from && <table className="fv-table" aria-label="VN-Index sau khoảng cách rộng, hẹp"><thead><tr><th>Lúc đó</th><th className="num">VN-Index sau 12 tháng (mức giữa)</th><th className="num">Tỷ lệ tăng</th><th className="num">Số tháng</th><th className="num">Số đợt</th></tr></thead>
        <tbody>{gap.rows.map((r) => <tr key={r.id}><td data-label="Lúc đó">{GAP_ROWS[r.id]}</td><CountCells r={r} /></tr>)}</tbody></table>}
      <p className="caption">Rộng: không dưới mức giữa của 60 cuối tháng gần nhất tính tới lúc đó; P/E rẻ xếp cùng cách, như ô P × Q.{gap.from ? ` Đếm từ ${dmy(gap.from)}.` : ""} Khoảng cách rộng ra có thể vì lợi suất giảm chứ không phải vì cổ phiếu rẻ, nên P/E được đặt bên cạnh.
        E/P là lợi nhuận đã qua, không phải tiền bạn nhận và không chắc giữ được; lợi suất thì cố định nếu giữ đến đáo hạn. P/E trước 15/12/2017 do ứng dụng tính, sau đó của VNDirect. VN-Index chưa gồm cổ tức. Các tháng gối lên nhau, vài đợt chưa đủ làm bằng chứng. Mô tả quá khứ, không phải dự báo hay khuyến nghị.</p>
    </section>
  );
}

function YieldBlock({ rule }: { rule: View["yield_rule"] }) {
  const [main] = rule.spans, now = main.now;
  return (
    <section className="surface" aria-label="Lợi suất 10 năm tăng thì giảm cổ phiếu?">
      <h2>Lợi suất 10 năm tăng thì giảm cổ phiếu?</h2>
      <p className="caption">Bài học dùng lợi suất trái phiếu Chính phủ 10 năm để chuyển tỷ trọng giữa cổ phiếu và tài sản an toàn. Phần này đếm xem VN-Index đã làm gì trong 12 tháng sau mỗi chiều của lợi suất.</p>
      {main.all === null || main.all.months === 0 ? <p className="notice">Chưa có lợi suất cuối tháng trong kho; lượt 20:00 sẽ đọc từ HNX.</p> : <>
        <p data-testid="ap-yield"><strong>{verdict(rule.supported)}</strong>{now ? ` Hiện lợi suất ${comma(Number(now.value).toFixed(2))}% (${dmy(now.date)}), ${DIRECTION[now.direction]} trong 6 tháng (${signed(Number(now.change), 2)} điểm).` : ""}</p>
        {rule.spans.map((s) => <div key={s.back}><h3>Chiều của lợi suất đo trong {s.back} tháng</h3>
          <table className="fv-table" aria-label={`VN-Index sau mỗi chiều lợi suất, đo ${s.back} tháng`}><thead><tr><th>Lợi suất</th><th className="num">VN-Index sau 12 tháng (mức giữa)</th><th className="num">Tỷ lệ tăng</th><th className="num">Số tháng</th><th className="num">Số đợt</th></tr></thead>
            <tbody>{s.rows.map((r) => <tr key={r.direction}><td data-label="Lợi suất">{DIRECTION[r.direction][0].toUpperCase() + DIRECTION[r.direction].slice(1)}</td><CountCells r={r} /></tr>)}{s.all && <tr><td data-label="Lợi suất">Mọi tháng</td><CountCells r={s.all} /></tr>}</tbody></table></div>)}
        <p className="caption">Tăng, giảm là đổi hơn 0,25 điểm. Ủng hộ khi ở cả hai cách đo, sau khi lợi suất tăng VN-Index vừa có mức giữa thấp hơn vừa ít lần tăng hơn so với mọi tháng. Lợi suất danh nghĩa cuối tháng của HNX từ 03/2013; VN-Index chưa gồm cổ tức.
          Các tháng gối lên nhau nên số đợt mới là số lần thật sự khác nhau. Mô tả quá khứ, không phải dự báo hay khuyến nghị.</p></>}
    </section>
  );
}

function useSend(send: Send, part: "outlook" | "deploy" | "quarter") {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  async function run(body: object) { setBusy(true); setSaved(false); const e = await send(part, body); setBusy(false); setMessage(e); setSaved(e === null); return e === null; }
  return { run, busy, refuse: (t: string) => { setSaved(false); setMessage(t); }, note: <>{message && <p className="errors" role="alert">{message}</p>}{saved && <p role="status" className="caption">Đã lưu.</p>}</> };
}

function OutlookBlock({ view, send }: { view: View; send: Send }) {
  const [grid, setGrid] = useState<Grid>(() => Object.fromEntries(LAYERS.map(([l]) => [l, { gain: comma(view.outlook[l]?.gain ?? ""), loss: comma(view.outlook[l]?.loss ?? "") }])) as Grid);
  const s = useSend(send, "outlook");
  const edit = (l: Layer, k: "gain" | "loss", v: string) => setGrid({ ...grid, [l]: { ...grid[l], [k]: v } });
  return (
    <section className="surface" aria-label="Lời kỳ vọng và lỗ tối đa của cả danh mục">
      <h2>Lời kỳ vọng và lỗ tối đa của cả danh mục</h2>
      <p className="caption">Bạn đặt lời mong đợi và mức lỗ chấp nhận của từng lớp, ứng dụng cộng theo tỷ trọng rồi đặt cạnh những gì đúng tỷ trọng đó đã trải qua.</p>
      {view.held ? <MixResult title="Tỷ trọng đang có" mix={view.held} typed={view.outlook} /> : <p className="notice">{NO_BUDGET[view.budget_status] ?? "Tháp tài sản chưa có từng lớp để tính."} <Link href="/profile?tab=tai-san">Nhập ở Hồ sơ &amp; rủi ro</Link>.</p>}
      {view.target ? <MixResult title="Tỷ trọng mục tiêu của giai đoạn lãi suất hiện tại" mix={view.target} typed={view.outlook} /> : <p className="caption">Chưa đặt mục tiêu cho giai đoạn lãi suất hiện tại, <Link href="/profile?tab=ke-hoach">đặt ở Phân bổ mục tiêu theo chu kỳ</Link>.</p>}
      {view.limit === null && <p className="caption">Ghi mức giảm chịu được ở <Link href="/process#chien-luoc">Chiến lược</Link> để đối chiếu.</p>}
      <h3>Số bạn đặt cho từng lớp (% một năm)</h3>
      <form onSubmit={(e) => { e.preventDefault(); const r = readOutlook(grid); if ("error" in r) s.refuse(r.error); else void s.run(r.ok); }}>
        <table className="fv-table ap-in" aria-label="Lời và lỗ từng lớp"><thead><tr><th>Lớp</th><th>Lời kỳ vọng (%)</th><th>Lỗ tối đa (%)</th></tr></thead>
          <tbody>{LAYERS.map(([l, name]) => <tr key={l}><td data-label="Lớp">{name}</td><td data-label="Lời kỳ vọng (%)"><input inputMode="decimal" aria-label={`${name}: lời kỳ vọng (%)`} value={grid[l].gain} onChange={(e) => edit(l, "gain", e.target.value)} /></td>
            <td data-label="Lỗ tối đa (%)"><input inputMode="decimal" aria-label={`${name}: lỗ tối đa (%)`} value={grid[l].loss} onChange={(e) => edit(l, "loss", e.target.value)} /></td></tr>)}</tbody></table>
        <div className="actions"><button type="submit" className="btn primary" disabled={s.busy}>Lưu lời, lỗ</button><button type="button" className="btn" onClick={() => setGrid(LESSON)}>Điền số của bài</button></div>
        {s.note}
      </form>
      <p className="caption">Lỗ tối đa là khi mọi lớp cùng lỗ hết mức bạn đặt. Phần đã xảy ra: chia lại mỗi cuối năm, cùng số với Mức lời khi để yên ở <Link href="/process#de-yen">Quy trình danh mục</Link> (cổ phiếu là VN-Index gồm cổ tức, trái phiếu là quỹ trái phiếu);
        mức giảm từ đỉnh đọc theo cuối tháng, nên trong tháng có thể còn sâu hơn{view.index_fall ? `: riêng VN-Index tính theo từng phiên đã giảm ${pct(view.index_fall.rate).replace("−", "")} từ ${dmy(view.index_fall.peak)} đến ${dmy(view.index_fall.trough)}` : ""}.
        Mức chịu được ở Chiến lược là mức giảm từ đỉnh nên so với số này. Mã bạn giữ có thể giảm sâu hơn VN-Index. Không gồm quỹ dự phòng. Tính toán trên giả định của bạn, không phải dự báo hay khuyến nghị.</p>
    </section>
  );
}

function DeployBlock({ view, send }: { view: View; send: Send }) {
  const d = view.deploy, now = d.now;
  const [form, setForm] = useState<Record<Cell, string>>(() => Object.fromEntries(CELLS.map(([c]) => [c, d.plan ? String(d.plan[c]) : ""])) as Record<Cell, string>);
  const s = useSend(send, "deploy");
  function submit() {
    const values = CELLS.map(([c]) => form[c].trim());
    if (values.some((v) => !/^\d{1,3}$/.test(v) || Number(v) > 100)) return s.refuse("Nhập đủ 4 ô bằng số nguyên từ 0 đến 100.");
    void s.run(Object.fromEntries(CELLS.map(([c], i) => [c, Number(values[i])])));
  }
  const billions = (v: string) => `${Math.round(Number(v) / 1e9).toLocaleString("vi-VN")} tỷ`;
  return (
    <section className="surface" aria-label="Kịch bản giải ngân P × Q">
      <h2>Kịch bản giải ngân P × Q</h2>
      <p className="caption">Vốn dành cho cổ phiếu là hạn mức, không phải số phải mua ngay. Bạn đặt dùng bao nhiêu phần của hạn mức ở mỗi tình huống: P là định giá, Q là dòng tiền.</p>
      {now ? <><p data-testid="ap-cell"><strong>Đang ở: {CELL[now.cell].toLowerCase()}</strong>, từ {dmy(now.since)}.</p>
        <p className="caption">P/E của VN-Index {comma(now.pe)}, mức giữa 5 năm {comma(now.median)}. Giá trị khớp lệnh bình quân 20 phiên {billions(now.fast)}, 120 phiên {billions(now.slow)}. Phiên {dmy(now.date)}.{now.scope_change && " Từ 28/12/2026 HOSE có thêm 299 mã từ HNX, nên hai mức bình quân này không cùng phạm vi."}</p></>
        : <p className="notice">Chưa đủ 5 năm P/E và nửa năm giá trị giao dịch trong kho để xếp ô.</p>}
      {d.cap === null ? <p className="notice">{NO_BUDGET[view.budget_status] ?? "Chưa có hạn mức cổ phiếu."}</p> : d.position && now
        ? <p data-testid="ap-position">Hạn mức cổ phiếu {formatVnd(d.cap)}; ô này bạn đặt {d.position.percent}%, tức {formatVnd(d.position.allowed)}. Đang giữ {formatVnd(d.held!)}, {d.position.room !== null ? `còn ${formatVnd(d.position.room)} trong mức của ô` : `nhiều hơn mức của ô ${formatVnd(d.position.over!)}`}.</p>
        : <p className="caption">Hạn mức cổ phiếu {formatVnd(d.cap)}, đang giữ {formatVnd(d.held!)}. Đặt tỷ lệ cho từng ô bên dưới để so.</p>}
      <form onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <table className="fv-table ap-in" aria-label="Bốn ô P × Q"><thead><tr><th>Tình huống</th><th>Dùng bao nhiêu hạn mức (%)</th><th className="num">VN-Index sau 250 phiên (mức giữa)</th><th className="num">Tỷ lệ tăng</th><th className="num">Số phiên</th><th className="num">Số đợt</th></tr></thead>
          <tbody>{CELLS.map(([c, name]) => { const r = d.record.find((x) => x.cell === c); return <tr key={c}><td data-label="Tình huống">{name}{now?.cell === c && <>{" "}<span className="pill good">đang ở đây</span></>}</td>
            <td data-label="Dùng bao nhiêu hạn mức (%)"><input inputMode="numeric" aria-label={`${name}: dùng bao nhiêu hạn mức (%)`} value={form[c]} onChange={(e) => setForm({ ...form, [c]: e.target.value })} /></td>
            <td data-label="VN-Index sau 250 phiên" className="num">{r?.median ? pct(r.median) : "chưa có"}</td><td data-label="Tỷ lệ tăng" className="num">{r?.up ? `${Math.round(Number(r.up) * 100)}%` : "chưa có"}</td><td data-label="Số phiên" className="num">{r?.sessions ?? 0}</td><td data-label="Số đợt" className="num">{r?.spells ?? 0}</td></tr>; })}</tbody></table>
        <div className="actions"><button type="submit" className="btn primary" disabled={s.busy}>Lưu tỷ lệ</button></div>
        {s.note}
      </form>
      <p className="caption">Rẻ: P/E không quá mức giữa của 5 năm gần nhất tính tới phiên đó. Tiền mạnh: 20 phiên gần nhất khớp lệnh không kém bình quân 120 phiên.{d.from ? ` Đếm từ ${dmy(d.from)}.` : ""} Các phiên gối lên nhau, nên cột Số đợt mới là số
        lần thật sự khác nhau (cách nhau hơn 60 phiên): vài đợt chưa đủ làm bằng chứng. Hạn mức lấy từ Vốn dành cho cổ phiếu ở Hồ sơ &amp; rủi ro. Khi đã lưu tỷ lệ, bạn được nhắc qua Telegram lúc thị trường sang ô khác và ở đó đủ 10 phiên. Mô tả quá khứ, không phải dự báo hay khuyến nghị.</p>
    </section>
  );
}

function bondText(b: Bond): string {
  if (!b) return "chưa có số";
  return `${comma(b.value)}% (${dmy(b.date)}), ${b.change === null ? "chưa lưu đủ 3 tháng để so" : `${Number(b.change) === 0 ? "không đổi" : `${Number(b.change) > 0 ? "tăng" : "giảm"} ${comma(b.change.replace("-", ""))} điểm`} so với ${dmy(b.from!)}`}`;
}

export function effectText(e: Effect): string {
  if (e.difference === null) return NO_EFFECT[e.reason ?? ""] ?? "Chưa so được.";
  const d = Number(e.difference), size = `${formatRatio(String(Math.abs(d))).slice(0, -1)} điểm`;
  return `Từ ${dmy(e.on)} đến ${dmy(e.to!)}: ${Math.abs(d) < 0.0005 ? "ngang với giữ nguyên" : `${d > 0 ? "lời hơn" : "kém"} giữ nguyên ${size}`}${e.days! < 90 ? ", chưa đủ một quý nên chưa kết luận" : ""}.`;
}

function QuarterBlock({ view, send }: { view: View; send: Send }) {
  const q = view.quarter, cell = view.deploy.now?.cell;
  const [reason, setReason] = useState("");
  const s = useSend(send, "quarter");
  const off = (rows: [Layer, number][]) => rows.filter(([, v]) => Math.abs(v) >= 0.0005).map(([l, v]) => `${NAME[l].toLowerCase()} ${signed(v * 100)}`).join(", ") || "đúng mục tiêu";
  const drift = q.rows.filter((r) => r.share !== null && r.target !== null).map((r) => [r.id, Number(r.share) - Number(r.target)] as [Layer, number]);
  return (
    <section className="surface" aria-label="Xem lại tỷ trọng hàng quý">
      <h2>Xem lại tỷ trọng hàng quý</h2>
      <p data-testid="ap-quarter"><span className={`pill ${q.reviewed ? "good" : "warn"}`}>{q.reviewed ? "Đã xem lại" : "Chưa xem lại"}</span> <strong>{quarterName(q.now)}</strong></p>
      <ul className="bm-list" aria-label="Tình hình quý này">
        <li>Lợi suất trái phiếu Chính phủ 10 năm: {bondText(q.bond)}.</li>
        <li>P × Q: {cell ? CELL[cell].toLowerCase() : "chưa xếp được ô"}.</li>
        <li>Lệch mục tiêu (điểm %): {drift.length ? off(drift) : "chưa có tỷ trọng đang có hoặc mục tiêu để so"}.</li>
      </ul>
      <form onSubmit={(e) => { e.preventDefault(); if (!reason.trim()) return s.refuse("Ghi vì sao bạn giữ tỷ trọng quý này."); void s.run({ reason: reason.trim() }).then((ok) => { if (ok) setReason(""); }); }}>
        <label className="field">Giữ tỷ trọng mục tiêu, vì sao<input value={reason} maxLength={1000} placeholder="ví dụ: lãi suất chưa đổi hướng, chưa lớp nào lệch nhiều" onChange={(e) => setReason(e.target.value)} /></label>
        <div className="actions"><button type="submit" className="btn primary" disabled={s.busy}>Ghi giữ nguyên quý này</button><Link className="btn" href="/profile?tab=ke-hoach">Đổi tỷ trọng mục tiêu</Link></div>
        {s.note}
      </form>
      {q.changes.length > 0 && <><h3>Các lần đổi so với giữ nguyên</h3>
        <ul className="co-list" aria-label="Các lần đổi so với giữ nguyên">{q.changes.map((e) => <li key={e.id}><strong>{dmy(e.on)}{e.why ? `: ${e.why}` : ""}</strong><div className={e.difference && Number(e.difference) < 0 ? "negative" : ""}>{effectText(e)}</div>
          {e.difference !== null && <div className="caption">{e.moved.map((m) => `${NAME[m.id].toLowerCase()} ${signed(Number(m.by), 0)} điểm tỷ trọng, lớp này ${pct(m.growth!)}`).join("; ")}.</div>}</li>)}</ul></>}
      {q.notes.length > 0 && <><h3>Các quý giữ nguyên</h3>
        <ul className="co-list" aria-label="Các quý giữ nguyên">{q.notes.map((n) => <li key={n.id}><strong>{quarterName(n.quarter)} ({dmy(n.on)}): {n.reason}</strong>
          <div className="caption">Lúc đó: lợi suất 10 năm {bondText(n.bond)}; {n.cell ? CELL[n.cell].toLowerCase() : "chưa xếp được ô P × Q"}{Object.keys(n.off).length ? `; lệch ${off(Object.entries(n.off).map(([l, v]) => [l as Layer, Number(v)]))}` : ""}.</div></li>)}</ul></>}
      <p className="caption">Đổi tỷ trọng ở Phân bổ mục tiêu theo chu kỳ trong quý cũng tính là đã xem lại. Phép so lấy phần tỷ trọng đã đổi nhân với mức tăng, giảm của lớp đó (vàng SJC, VN-Index chưa gồm cổ tức, quỹ trái phiếu, lãi tiền gửi), đến lần đổi kế tiếp hoặc hôm nay;
        so mục tiêu với mục tiêu, không phải lệnh bạn đã mua bán, chưa trừ phí. Khi đã ghi ít nhất một phiếu, quý sau chưa ghi sẽ hiện ở Cần để ý.</p>
    </section>
  );
}

/** Kịch bản phân bổ (My Portfolio buổi 2, 26/12/2026): the whole portfolio's gain and loss, the P × Q cell with the owner's share, and the quarter's note. */
export function AllocationPlan() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("allocation-plan").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const send: Send = async (part, body) => {
    try {
      setView(await api<View>(`allocation-plan/${part}`, { method: part === "quarter" ? "POST" : "PUT", body: { ...body, expected_version: view!.versions[part], request_id: requestId() } }));
      return null;
    } catch (e) { return e instanceof ApiError ? e.failure.message : "Lỗi lưu."; }
  };
  if (message) return <p className="errors" role="alert">{message}</p>;
  if (!view) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  return <><OutlookBlock view={view} send={send} /><DeployBlock view={view} send={send} /><YieldBlock rule={view.yield_rule} /><GapBlock gap={view.yield_gap} /><QuarterBlock view={view} send={send} /></>;
}
