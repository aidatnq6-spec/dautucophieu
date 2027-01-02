"use client";
import Link from "next/link";
import { Fragment, useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Ref = { source: string; page: number | null };
type Item = { name: string; note: string | null; share: string | null; basis: string | null; refs: Ref[] };
type Stage = "input" | "middle" | "output";
type Status = "good" | "bad" | "neutral" | "unknown";
type FactorStatus = Status | "event";
export type Reading = { direction: "up" | "down" | "flat" | null; change: string | null; kind: "ratio" | "points" | "net" | "yoy" | "yoy_month" | "ytd_yoy" | "yoy_3m" | null; from: string | null; date: string; value: string; stale: boolean;
  span_days?: number; long_span?: boolean; quarterly?: boolean };
export type Missing = { reason: "no_series" | "no_data" | "stale" | "one_point" | "no_prior_year"; max_age_days: number | null };
type Factor = { id: string; label: string; stage: Stage; kind: "series" | "event"; indicator: string | null; indicator_label: string | null; when_up: "good" | "bad";
  weight: "major" | "minor" | "small"; share: string | null; why: string; refs: Ref[]; status: FactorStatus; reading: Reading | null; missing: Missing | null };
type Label = "tailwind" | "neutral" | "headwind" | "insufficient" | null;
type Approval = { on: string | null; note: string | null; by: "app" | "config"; stale: boolean };
type Chain = { id: string; name: string; icb: string; status: "draft" | "approved"; fingerprint: string; approval: Approval | null; label: Label; score: Record<Status, string>; measured: number;
  symbols: { symbol: string; held: boolean }[]; reference?: boolean; stages: Record<Stage, Item[]>; factors: Factor[] };
type Source = { title: string; publisher: string; date: string; url: string | null };
type Data = { as_of: string; chains: Chain[]; sources: Record<string, Source>; uncovered: string[] };

const LABEL: Record<Exclude<Label, null>, { text: string; tone: string }> = {
  tailwind: { text: "Thuận gió", tone: "good" }, neutral: { text: "Trung tính", tone: "" }, headwind: { text: "Ngược gió", tone: "bad" },
  insufficient: { text: "Chưa đủ dữ liệu", tone: "warn" },
};
const STATUS: Record<FactorStatus, string> = { good: "tốt", bad: "xấu", neutral: "trung tính", unknown: "chưa đánh giá được", event: "sự kiện" };
const WEIGHT = { major: "chính", minor: "phụ", small: "nhỏ" };
const STAGES: [Stage, string][] = [["input", "Đầu vào"], ["middle", "Trung gian"], ["output", "Đầu ra"]];
const day = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: string) => `${Math.round(Number(v) * 100)}%`;

function share(s: string) {
  const [lo, hi] = s.split("-");
  return hi ? `${formatRatio(lo, 0).slice(0, -1)}–${formatRatio(hi, 0)}` : formatRatio(lo, 0);
}

export function move(r: Reading) {
  const base = monthMove(r);
  // the base is further back than 45 days: the move covers more than a month (owner, 21/12/2026)
  if (r.quarterly && r.from) return `${base} (số theo quý: so với quý trước, ${day(r.from)})`;
  return r.long_span && r.from ? `${base} (so với ${day(r.from)}, cách ${r.span_days} ngày: không có số gần mốc 1 tháng hơn)` : base;
}

function monthMove(r: Reading) {
  if (r.direction === null || r.change === null) return "chưa đủ điểm số liệu";
  const size = r.change.replace("-", "");
  if (r.kind === "yoy_month") {
    const pctText = `${formatDecimal(size, 1).replace(/,0$/, "")}%`;
    return r.direction === "flat" ? `gần bằng cùng kỳ năm trước (${r.change.startsWith("-") ? "−" : "+"}${pctText})`
      : `${r.direction === "up" ? "cao hơn" : "thấp hơn"} cùng kỳ năm trước ${pctText}`;
  }
  if (r.kind === "yoy_3m") {  // customs imports: the last three months' sum against the same three a year before (owner, 21/12/2026)
    const [y, m] = r.date.split("-");
    const pctText = formatRatio(size, 1);
    const head = `3 tháng đến ${m}/${y}`;
    return r.direction === "flat" ? `${head} gần bằng cùng kỳ năm trước (${r.change.startsWith("-") ? "−" : "+"}${pctText})`
      : `${head} ${r.direction === "up" ? "cao hơn" : "thấp hơn"} cùng kỳ năm trước ${pctText}`;
  }
  if (r.kind === "ytd_yoy") {  // credit growth: the year so far against the same month a year before, in points
    const points = `${formatDecimal(size, 2)} điểm`;
    return r.direction === "flat" ? `lũy kế gần bằng cùng kỳ năm trước (${r.change.startsWith("-") ? "−" : "+"}${points})`
      : `lũy kế ${r.direction === "up" ? "cao hơn" : "thấp hơn"} cùng kỳ năm trước ${points}`;
  }
  if (r.kind === "yoy") {
    const pctText = `${formatDecimal(size, 1).replace(/,0$/, "")}%`;
    return r.direction === "flat" ? `gần bằng cùng kỳ năm trước (${r.change.startsWith("-") ? "−" : "+"}${pctText}, bình quân 7 ngày)`
      : `${r.direction === "up" ? "nhiều hơn" : "ít hơn"} cùng kỳ năm trước ${pctText} (bình quân 7 ngày)`;
  }
  if (r.kind === "net") return `${r.direction === "up" ? "mua ròng" : r.direction === "down" ? "bán ròng" : "cân bằng"} ${formatDecimal(size, 0)} tỷ đồng (20 phiên)`;
  const word = r.direction === "up" ? "tăng" : r.direction === "down" ? "giảm" : "đi ngang";
  return `${word} ${r.kind === "ratio" ? formatRatio(size, 1) : `${formatDecimal(size, 2)} điểm`}`;
}

/** Why a factor reads "chưa đánh giá được", in a few words. */
export function missingReason(f: Pick<Factor, "missing" | "reading">): string | null {
  const m = f.missing;
  if (!m) return null;
  if (m.reason === "no_series") return "chưa có nguồn số liệu";
  if (m.reason === "no_data") return "chưa tải được số liệu";
  if (m.reason === "no_prior_year") return "chưa có số cùng kỳ năm trước";
  if (m.reason === "stale") return `số mới nhất ${f.reading ? day(f.reading.date) : "—"}, quá ${m.max_age_days} ngày`;
  return "mới có một kỳ số liệu, chưa so được";
}

/** The card's line on what keeps factors unread, the heaviest first: "Thiếu: Giá quặng sắt (số mới nhất 01/09/2026, quá 75 ngày); …". */
export function missingLine(factors: Pick<Factor, "label" | "status" | "weight" | "missing" | "reading">[]): string | null {
  const rank = { major: 0, minor: 1, small: 2 };
  const out = factors.filter((f) => f.status === "unknown" && f.missing).sort((a, b) => rank[a.weight] - rank[b.weight])
    .map((f) => `${f.label} (${missingReason(f)})`);
  return out.length ? `Thiếu: ${out.join("; ")}` : null;
}

/** How many factors are unread: what a folded card on a phone says in place of the line above. */
export const missingCount = (factors: Pick<Factor, "status" | "missing">[]) => factors.filter((f) => f.status === "unknown" && f.missing).length;

/** A reference's text and link: a report links to its file; a course's notes (no web address) are named by title, unlinked. */
export function refParts(r: Ref, sources: Record<string, Source>): { text: string; url: string | null } {
  const s = sources[r.source];
  const page = r.page ? `, tr. ${r.page}` : "";
  return s.url ? { text: `${s.publisher}, ${day(s.date)}${page}`, url: s.url } : { text: `${s.publisher}: ${s.title}, ${day(s.date)}${page}`, url: null };
}

function Refs({ refs, sources }: { refs: Ref[]; sources: Record<string, Source> }) {
  return <span className="vc-src">{refs.map((r, i) => { const { text, url } = refParts(r, sources);
    return <span key={i}>{i > 0 && " · "}{url ? <a href={url} target="_blank" rel="noreferrer">{text}</a> : text}</span>; })}</span>;
}

function Bar({ score, measured }: { score: Chain["score"]; measured: number }) {
  if (measured === 0) return <p className="caption vc-none">Chưa có yếu tố đo được bằng số liệu; chuỗi này chỉ có yếu tố sự kiện.</p>;
  const parts: [Status, string][] = [["good", "var(--good)"], ["neutral", "var(--vc-neutral)"], ["unknown", "var(--vc-unknown)"], ["bad", "var(--bad)"]];
  return (
    <>
      <div className="vc-bar" aria-hidden="true">{parts.map(([k, c]) => <span key={k} style={{ width: pct(score[k]), background: c }} />)}</div>
      <p className="caption">tốt {pct(score.good)} · xấu {pct(score.bad)} · trung tính {pct(score.neutral)} · chưa đánh giá được {pct(score.unknown)}</p>
    </>
  );
}

/** Duyệt in the app: the approval holds for the content shown (its fingerprint); a later change to the chain asks again. */
function ApprovalPanel({ chain, onChange }: { chain: Chain; onChange: (d: Data) => void }) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const a = chain.approval;
  async function send(approved: boolean) {
    setBusy(true); setError(null);
    try {
      onChange(await api<Data>(`market/value-chains/${chain.id}/approval`, { method: "PUT", body: { approved, fingerprint: chain.fingerprint, note: note || null } }));
      setNote("");
    } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Không lưu được."); } finally { setBusy(false); }
  }
  if (a?.by === "config") return <p className="caption">Đã duyệt trong tệp cấu hình.</p>;
  return (
    <div className="vc-approval" aria-label="Duyệt chuỗi">
      {chain.status === "approved" && a ? <>
        <p><span className="pill good">Đã duyệt</span> ngày {a.on ? day(a.on) : "—"}{a.note && <> · <span className="caption">{a.note}</span></>}</p>
        <button className="btn text" disabled={busy} onClick={() => send(false)}>Bỏ duyệt</button>
      </> : <>
        {a?.stale && <p className="notice">Bạn đã duyệt ngày {a.on ? day(a.on) : "—"}, nhưng nội dung chuỗi đã đổi sau đó: đọc lại rồi duyệt bản mới.</p>}
        <p className="caption">Đọc các mục, nguồn và mức quan trọng của từng yếu tố. Duyệt thì thẻ có nhãn tổng (Thuận gió, Ngược gió…) và nhãn này được
          dùng trong Bộ lọc tín hiệu và Luận điểm; nội dung chuỗi đổi thì phải duyệt lại.</p>
        <label className="vc-note">Ghi chú khi duyệt (không bắt buộc)
          <input value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} /></label>
        <button className="btn primary" disabled={busy} onClick={() => send(true)}>Duyệt chuỗi này</button>
      </>}
      {error && <p className="errors" role="alert">{error}</p>}
    </div>
  );
}

function Diagram({ chain, sources, onChange }: { chain: Chain; sources: Record<string, Source>; onChange: (d: Data) => void }) {
  return (
    <section className="surface vc-open" aria-label={`Chuỗi giá trị ${chain.name}`}>
      <h3>{chain.name} <span className="caption">({chain.icb})</span></h3>
      {chain.status === "draft" && <p className="notice">Chưa duyệt: nội dung soạn từ tài liệu công khai, chờ chủ sở hữu đọc và duyệt.</p>}
      <ol className="vc-flow">{STAGES.map(([stage, title]) => (
        <li key={stage} className="vc-stage">
          <h4>{title}</h4>
          <ul>{chain.stages[stage].map((it, i) => (
            <li key={i}><strong>{it.name}</strong>{it.share && <> · {share(it.share)}{it.basis ? ` ${it.basis}` : ""}</>}
              {it.note && <div className="caption">{it.note}</div>}<Refs refs={it.refs} sources={sources} /></li>))}
          </ul>
          <ul className="vc-factors">{chain.factors.filter((f) => f.stage === stage).map((f) => f.status === "event" ? (
            <li key={f.id} className="vc-factor vc-event">
              <strong>{f.label}</strong>: <span className="vc-status">{STATUS.event}</span>
              <div className="caption">Không tính vào thanh tốt/xấu. Ghi các mốc (ngày áp thuế, kết luận điều tra…) vào{" "}
                <Link href="/macro#lich-vi-mo">Lịch và nhật ký vĩ mô</Link> để được nhắc. Khi xảy ra thì {f.when_up === "good" ? "tốt" : "xấu"} cho ngành: {f.why}</div>
              <Refs refs={f.refs} sources={sources} /></li>) : (
            <li key={f.id} className={`vc-factor vc-${f.status}`}>
              <strong>{f.label}</strong>: <span className="vc-status">{STATUS[f.status]}</span> · mức {WEIGHT[f.weight]}{f.share ? ` (${share(f.share)})` : ""}
              <div className="caption">{f.reading ? <>{f.indicator_label}: {move(f.reading)} từ {f.reading.from ? day(f.reading.from) : "—"} đến {day(f.reading.date)}
                {f.reading.stale && ` (số liệu cũ: quá ${f.missing?.max_age_days ?? "—"} ngày)`}</> : f.missing?.reason === "no_data"
                  ? `${f.indicator_label ?? "Chỉ số"}: chưa tải được số liệu.` : "Ứng dụng chưa có chuỗi số liệu cho yếu tố này."}
                {" "}Khi tăng thì {f.when_up === "good" ? "tốt" : "xấu"} cho ngành: {f.why}</div>
              <Refs refs={f.refs} sources={sources} /></li>))}
          </ul>
        </li>))}
      </ol>
      <p>{chain.reference ? "Mã tham khảo (chưa theo dõi)" : "Mã theo dõi"}: {chain.symbols.map((s, i) => <span key={s.symbol}>{i > 0 && ", "}<Link href={`/research/${s.symbol}`}>{s.held ? <strong>{s.symbol}</strong> : s.symbol}</Link>
        {s.held && " (đang nắm)"}</span>)}</p>
      <ApprovalPanel chain={chain} onChange={onChange} />
    </section>
  );
}

/** Chuỗi giá trị: one card per value chain with the weighted macro reading; a card opens its sourced diagram. */
export function ValueChains() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  useEffect(() => { api<Data>("market/value-chains").then(setData, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  if (error) return <p className="errors" role="alert">{error}</p>;
  if (!data) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  return (
    <section className="surface" aria-label="Chuỗi giá trị">
      <h2>Chuỗi giá trị</h2>
      <p className="caption">Đầu vào, trung gian, đầu ra của từng ngành theo tài liệu công khai, và vĩ mô khoảng một tháng qua đang tốt hay xấu cho ngành
        (yếu tố chính tính 3, phụ 2, nhỏ 1). Yếu tố sự kiện như thuế quan, phòng vệ thương mại được ghi riêng, không tính vào thanh.
        Đây là bức tranh mô tả, không đưa ra lời khuyên mua bán.</p>
      {data.chains.length === 0 && <p className="muted">Chưa có chuỗi giá trị nào.</p>}
      <div className="vc-cards">{data.chains.map((c) => (
        <Fragment key={c.id}>
        <button className="vc-card" aria-expanded={open === c.id} onClick={() => setOpen(open === c.id ? null : c.id)}>
          <span className="vc-card-head"><strong>{c.name}</strong>
            {missingCount(c.factors) > 0 && <span className="caption vc-lack">thiếu {missingCount(c.factors)} số</span>}
            {c.label ? <span className={`pill ${LABEL[c.label].tone}`}>{LABEL[c.label].text}</span> : <span className="pill warn">Chưa duyệt</span>}</span>
          <Bar score={c.score} measured={c.measured} />
          {missingLine(c.factors) && <span className="caption vc-missing">{missingLine(c.factors)}</span>}
          <span className="caption">{c.reference && "Mã tham khảo: "}{c.symbols.map((s) => s.symbol).join(", ")}{c.symbols.some((s) => s.held) && " · có mã đang nắm"}</span>
        </button>
        {open === c.id && <Diagram chain={c} sources={data.sources} onChange={setData} />}
        </Fragment>))}
      </div>
      {data.uncovered.length > 0 && <p className="caption">Chưa có chuỗi giá trị cho: {data.uncovered.join(", ")}.</p>}
    </section>
  );
}
