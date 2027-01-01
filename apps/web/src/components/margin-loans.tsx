"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { linePath } from "./sjc-gap";

type Row = { quarter: string; firms: number; loans: string; ratio: string | null; change: string | null; vnindex: string | null };
type Fall = { top: string; low: string; fall: string; over: boolean; known: { quarter: string; ratio: string } | null };
export type MarginView = { falls?: Fall[]; reason: "no_data" | null; rows: Row[]; waiting: { quarter: string; firms: number } | null; read_on?: string | null; conflicts?: number;
  record?: boolean; peak?: { quarter: string; ratio: string } | null };

const SHOWN = 8;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const quarterOf = (iso: string) => `quý ${Number(iso.slice(5, 7)) / 3}/${iso.slice(0, 4)}`;
/** đồng → "353,9" nghìn tỷ */
const trillions = (v: string) => formatDecimal((Number(v) / 1e12).toFixed(1), 1);
const times = (v: string) => formatDecimal(Number(v).toFixed(2), 2);
const signed = (v: string) => (Number(v) > 0 ? `+${formatRatio(v, 1)}` : formatRatio(v, 1));
const tone = (v: string | null) => (v === null || Number(v) === 0 ? "" : Number(v) > 0 ? "positive" : "negative");

export function marginLead(v: MarginView): string {
  const r = v.rows[0];
  const head = `Cuối ${quarterOf(r.quarter)}, ${r.firms} công ty chứng khoán cho vay ${trillions(r.loans)} nghìn tỷ đồng${v.record && v.rows.length > 1 ? ", cao nhất từ năm 2021" : ""}.`;
  if (!r.ratio || !v.peak) return `${head} Chưa có vốn chủ để so.`;
  const ratio = ` So với vốn chủ của họ là ${times(r.ratio)} lần`;
  return v.peak.quarter === r.quarter ? `${head}${ratio}, cũng cao nhất từ năm 2021.` : `${head}${ratio}; mức cao nhất từ năm 2021 là ${times(v.peak.ratio)} lần (${quarterOf(v.peak.quarter)}).`;
}

/** What the falls since 2021 say about the ratio (measured 01/01/2027: no link); null when no fall has a known ratio. */
export function marginFalls(falls: Fall[] | undefined): string | null {
  const known = (falls ?? []).flatMap((f) => (f.known ? [Number(f.known.ratio)] : []));
  if (!falls || !known.length) return null;
  const lo = times(String(Math.min(...known))), hi = times(String(Math.max(...known)));
  return `Chưa thấy tỷ lệ cho vay so với vốn chủ cao báo trước các đợt giảm sâu (đo ngày 01/01/2027): từ năm 2021 có ${falls.length} đợt VN-Index giảm từ 15%, bắt đầu khi tỷ lệ đã biết ở mức ${lo === hi ? lo : `${lo} đến ${hi}`} lần.`;
}

const W = 600, H = 90;
function Line({ title, values, digits }: { title: string; values: number[]; digits: number }) {
  const lo = Math.min(...values), hi = Math.max(...values), text = (n: number) => formatDecimal(n.toFixed(digits), digits);
  return (
    <figure className="mb-line">
      <figcaption className="caption">{title}: {text(values[0])} → <strong>{text(values.at(-1)!)}</strong> (thấp nhất {text(lo)}, cao nhất {text(hi)})</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} className="sg-chart" role="img" aria-label={`${title} từ ${text(values[0])} đến ${text(values.at(-1)!)}`}>
        <path d={linePath(values, hi > lo ? [lo, hi] : [lo - 1, hi + 1], W, H)} className="sg-line" />
      </svg>
    </figure>
  );
}

function Quarters({ rows, label }: { rows: Row[]; label: string }) {
  const cell = (v: string | null, name: string) => <td data-label={name} className={`num ${tone(v)}`}>{v === null ? "—" : signed(v)}</td>;
  return (
    <table className="fv-table" aria-label={label}>
      <thead><tr><th>Cuối quý</th><th className="num">Cho vay (nghìn tỷ)</th><th className="num">So với vốn chủ (lần)</th><th className="num">Đổi so với quý trước</th><th className="num">VN-Index trong quý</th><th className="num">Số công ty</th></tr></thead>
      <tbody>{rows.map((r) => <tr key={r.quarter}><td data-label="Cuối quý">{quarterOf(r.quarter).slice(4)}</td><td data-label="Cho vay (nghìn tỷ)" className="num">{trillions(r.loans)}</td>
        <td data-label="So với vốn chủ (lần)" className="num">{r.ratio === null ? "—" : times(r.ratio)}</td>{cell(r.change, "Đổi so với quý trước")}{cell(r.vnindex, "VN-Index trong quý")}
        <td data-label="Số công ty" className="num">{r.firms}</td></tr>)}</tbody>
    </table>
  );
}

/** Dư nợ cho vay của công ty chứng khoán (01/01/2027): how much the firms lend for buying shares, and how far that stretches their own money. */
export function MarginLoans() {
  const [v, setV] = useState<MarginView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<MarginView>("market/margin-loans").then((x) => { if (live) setV(x); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const old = v ? [...v.rows].reverse() : [], rated = old.filter((r) => r.ratio !== null);
  const falls = v?.falls ?? [], record = marginFalls(v?.falls);
  return (
    <section className="surface" aria-label="Dư nợ cho vay của công ty chứng khoán">
      <h2>Dư nợ cho vay của công ty chứng khoán</h2>
      <p className="caption">Nhà đầu tư đang vay công ty chứng khoán bao nhiêu để mua cổ phiếu (margin), và các công ty đã cho vay đến đâu so với vốn của mình.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!v && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {v?.reason && <p className="notice">Chưa có số: lượt chạy theo lịch kế tiếp sẽ đọc từ VNDirect.</p>}
      {v && !v.reason && <>
        <p data-testid="ml-lead"><strong>{marginLead(v)}</strong></p>
        {old.length > 1 && <Line title={`Cho vay, ${old.length} quý (nghìn tỷ đồng)`} values={old.map((r) => Number(r.loans) / 1e12)} digits={1} />}
        {rated.length > 1 && <Line title="Cho vay so với vốn chủ (lần)" values={rated.map((r) => Number(r.ratio))} digits={2} />}
        <Quarters rows={v.rows.slice(0, SHOWN)} label="Dư nợ cho vay theo quý" />
        {v.rows.length > SHOWN && <details><summary>{v.rows.length - SHOWN} quý trước đó</summary><Quarters rows={v.rows.slice(SHOWN)} label="Dư nợ cho vay các quý trước" /></details>}
        {record && <>
          <p data-testid="ml-falls">{record}</p>
          <details><summary>Từng đợt VN-Index giảm từ 15% ({falls.length})</summary>
            <table className="fv-table" aria-label="Từng đợt VN-Index giảm từ 15%">
              <thead><tr><th>Đỉnh</th><th>Đáy</th><th className="num">Mức giảm</th><th className="num">Tỷ lệ đã biết lúc ở đỉnh (lần)</th></tr></thead>
              <tbody>{falls.map((f) => <tr key={f.top}><td data-label="Đỉnh">{dmy(f.top)}</td><td data-label="Đáy">{dmy(f.low)}{!f.over && <div className="caption">thấp nhất đến nay</div>}</td><td data-label="Mức giảm" className="num negative">{signed(f.fall)}</td>
                <td data-label="Tỷ lệ đã biết lúc ở đỉnh (lần)" className="num">{f.known ? times(f.known.ratio) : "—"}{f.known && <div className="caption">{quarterOf(f.known.quarter)}</div>}</td></tr>)}</tbody>
            </table>
            <p className="caption">Số của một quý được coi là đã biết từ 30 ngày sau khi hết quý. Một đợt giảm kết thúc khi VN-Index tăng lại 15% từ đáy.</p></details>
        </>}
        <p className="caption">Nguồn: báo cáo quý của các công ty chứng khoán trên VNDirect{v.read_on && `, đọc ngày ${dmy(v.read_on)}`}. Số gồm cả ứng trước tiền bán vì nguồn không tách riêng. Mức đổi chỉ tính các công ty có số ở cả
          hai quý. Số chỉ có vào cuối quý, thường lên khoảng ngày 20 tháng sau, nên không cho biết áp lực bán giải chấp của từng phiên. Từ 2021 mới có một đợt giảm mạnh (năm 2022), chưa đủ để rút ra quy tắc.
          {(v.conflicts ?? 0) > 0 && ` ${v.conflicts} số bị nguồn đưa hai giá trị khác nhau nên không tính.`}</p>
      </>}
      {v?.waiting && <p className="caption" data-testid="ml-waiting">{quarterOf(v.waiting.quarter).replace("q", "Q")}: mới có {v.waiting.firms} công ty, chưa tính.</p>}
    </section>
  );
}
