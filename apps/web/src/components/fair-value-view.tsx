"use client";
import Link from "next/link";
import { Fragment, useEffect, useMemo, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio, formatVnd } from "../lib/format";
import { MultipleCharts } from "./multiple-chart";
import type { OwnHistory, OwnOne } from "./financial-tables";
import { FScoreCell, QualityList, type Quality } from "./report-quality";
import { sharesCaption, type SharesBasis } from "../lib/shares";

export type Method = { method: string; label: string; value: string | null; reason: string | null; inputs: Record<string, string | number> };
export type Row = { symbol: string; sector: string; price: string | null; fair: string | null; low: string | null; high: string | null; gap: string | null;
  verdict: "cheap" | "fair" | "expensive" | "insufficient"; reason: string | null; methods: Method[]; latest_year: string | null; shares_basis?: SharesBasis | null;
  latest_quarter: string | null; held: boolean; quality?: Quality; new_quarter?: string | null; own_history?: OwnHistory; peer_gap?: PeerGap | null };
/** Bội số lệch ngành (16/12/2026): VNDirect's P/E, P/B against the HOSE group's Tukey fences. */
export type GapOne = { own: string | null; median: string | null; low: string | null; high: string | null; level: string | null; reason: string | null;
  roe?: string | null; roe_median?: string | null; spread?: string | null; dispersed?: boolean; profit_ratio?: string | null };
export type PeerGap = { group: string | null; pe: GapOne; pb: GapOne };
export type IndexRow = { symbol: string; name: string; as_of: string | null; close: string | null; fair: string | null; low: string | null; high: string | null;
  gap: string | null; verdict: Row["verdict"]; reason: string | null; methods: Method[] };
type Board = { as_of: string; rows: Row[]; indices?: IndexRow[]; settings: { required_return: string; long_term_growth: string; threshold: string } };

export const VERDICT: Record<Row["verdict"], { label: string; tone: string }> = {
  cheap: { label: "Rẻ", tone: "good" }, fair: { label: "Hợp lý", tone: "" }, expensive: { label: "Đắt", tone: "bad" },
  insufficient: { label: "Chưa đủ dữ liệu", tone: "warn" },
};
export const INPUT: Record<string, string> = { eps: "EPS", bvps: "Giá trị sổ sách/cp", pe_median: "P/E trung vị", pb_median: "P/B trung vị", years: "Số năm",
  base: "Cơ sở", peer_median: "Trung vị cùng ngành", peers: "Số mã cùng ngành", roe: "ROE", justified_pb: "P/B hợp lý",
  dividend_avg3: "Cổ tức tiền bình quân 3 năm", dividend_years: "Khung năm", dividend_avg3_before: "Bình quân khung trước",
  dividend_years_before: "Khung trước", paying_years: "Số năm trả cổ tức",
  group: "Nhóm so sánh", outliers: "Outlier đã bỏ", dispersion: "Nhóm phân tán rộng, Q3/Q1",
  ev_ebitda_median: "EV/EBITDA trung vị 5 năm", ev_ebitda_now: "EV/EBITDA hiện tại", quarters: "Số quý" };  // EV/EBITDA lịch sử (16/12/2026)  // P/E, P/B cùng ngành toàn sàn (16/12/2026)
const pct = (v: string) => formatRatio(v, 1);
const signedPct = (v: string) => `${v.startsWith("-") ? "" : "+"}${pct(v)}`;
const vnDate = (iso: string) => iso.split("-").reverse().join("/");

/** A ticker's P/E or P/B beside its own five-year median (three when five are not there), worked out as dinh_gia_lich_su does. */
export function ownMultiple(o: OwnOne | undefined, kind: "pe" | "pb" = "pe"): { now: string; median: string } | null {
  if (!o) return null;
  const median = o.median_5y !== null ? `trung vị 5 năm ${formatDecimal(o.median_5y, 2)}` : o.median_3y !== null ? `trung vị 3 năm ${formatDecimal(o.median_3y, 2)}` : "chưa có trung vị";
  return { now: o.now !== null ? formatDecimal(o.now, 2) : kind === "pe" ? "lỗ 4 quý" : "vốn chủ âm", median };
}

export type HistoryFilter = "all" | "pe" | "pb" | "both";

/** Lọc "So với lịch sử" (owner, 11/12/2026): today's multiple strictly under its own five-year median; a loss, under five years of
 * history or no series is left out rather than guessed. */
export function belowOwnMedian(h: OwnHistory | undefined, mode: HistoryFilter): boolean {
  if (mode === "all") return true;
  const under = (o: OwnOne | undefined) => !!o && o.now !== null && o.median_5y !== null && Number(o.now) < Number(o.median_5y);
  if (mode === "both") return under(h?.pe) && under(h?.pb);
  return under(h?.[mode]);
}

function OwnCell({ row, kind }: { row: Row; kind: "pe" | "pb" }) {
  const v = ownMultiple(row.own_history?.[kind], kind);
  return v ? <>{v.now} <span className="caption">· {v.median}</span></> : <span className="muted">—</span>;
}

export function inputText(k: string, v: string | number) {
  if (typeof v === "number") return String(v);
  if (k === "group" || k.startsWith("dividend_years")) return v;
  if (k === "dispersion") return `${formatDecimal(v, 2)} lần`;
  if (k === "ev_ebitda_now") return v.replace(".", ",").slice(0, 6);
  if (k === "roe" || k === "justified_pb" || k.endsWith("median")) return k === "roe" ? pct(v) : v.replace(".", ",").slice(0, 6);
  return formatVnd(v);
}

/** One sentence per multiple: the ticker's value, high, low or within its group's fences, or why it cannot be told. */
export function peerGapLines(g: PeerGap | null | undefined): { text: string; flag: boolean }[] {
  if (!g) return [];
  return (["pe", "pb"] as const).map((k) => {
    const name = k === "pe" ? "P/E" : "P/B";
    const o = g[k];
    if (o.dispersed && o.own && o.spread) return { text: `${name} ${formatDecimal(o.own, 2)} so với ${g.group ?? "nhóm cùng ngành"}: nhóm phân tán `
      + `rộng (Q3/Q1 = ${formatDecimal(o.spread, 2)} lần, trên 3), so sánh kém tin cậy nên không xếp mức.`, flag: false };
    if (!o.level || !o.own) return { text: `${name} so với ngành: chưa tính được (${o.reason ?? "thiếu số"}).`, flag: false };
    const fences = `rào Tukey ${formatDecimal(o.low!, 2)}–${formatDecimal(o.high!, 2)}, trung vị ${o.median ? formatDecimal(o.median, 2) : "—"}`;
    if (o.level === "high_drop") return { text: `${name} ${formatDecimal(o.own, 2)} trên rào Tukey của ${g.group ?? "nhóm cùng ngành"} `
      + `(${fences.slice("rào Tukey ".length)}) vì lợi nhuận 4 quý chỉ bằng ${formatRatio(o.profit_ratio!, 1)} bình quân 3 năm: `
      + `P/E cao do lợi nhuận giảm mạnh, không phải do giá.`, flag: false };
    if (o.level === "high_roe") return { text: `${name} ${formatDecimal(o.own, 2)} trên rào Tukey của ${g.group ?? "nhóm cùng ngành"} `
      + `(${fences.slice("rào Tukey ".length)}) nhưng P/E trong khoảng ngành: ROE ngầm định (P/B ÷ P/E) ${formatRatio(o.roe!, 1)} cao hơn `
      + `trung vị nhóm ${formatRatio(o.roe_median!, 1)}, nên P/B cao vì ROE cao.`, flag: false };
    const where = o.level === "within" ? "trong khoảng ngành" : `${o.level === "high" ? "cao" : "thấp"} bất thường so với ${g.group ?? "nhóm cùng ngành"}`;
    return { text: `${name} ${formatDecimal(o.own, 2)} ${where}: ${fences}.`, flag: o.level !== "within" };
  });
}

/** Each valuation method with its inputs, then the share-count caveat. */
export function MethodList({ row }: { row: Row }) {
  return (
    <section aria-label={`Phương án định giá ${row.symbol}`}>
      {row.methods.length === 0 && <p className="muted">{row.reason}</p>}
      <ul>{row.methods.map((m) => (
        <li key={m.method}><strong>{m.label}</strong>: {m.value ? formatVnd(m.value) : <span className="muted">Không áp dụng — {m.reason}</span>}
          {m.value && <span className="caption"> ({Object.entries(m.inputs).map(([k, v]) => `${INPUT[k] ?? k} ${inputText(k, v)}`).join(" · ")})</span>}</li>))}
      </ul>
      {peerGapLines(row.peer_gap).map((l) => (
        <p key={l.text} data-testid="peer-gap">{l.flag ? <span className="pill warn">{l.text}</span> : <span className="caption">{l.text}</span>}</p>))}
      <p className="caption">{sharesCaption(row.shares_basis, row.latest_year)}</p>
    </section>
  );
}

/** VNINDEX and VN30: today's P/E and P/B against their own five-year median, same verdict rule as the tickers. */
function IndexTable({ rows }: { rows: IndexRow[] }) {
  const multiple = (m: Method | undefined) => !m ? "—" : m.value
    ? <>{formatDecimal(String(m.inputs.now), 2)} <span className="caption">· trung vị 5 năm {formatDecimal(String(m.inputs.median), 2)}</span></>
    : <span className="muted">{m.reason}</span>;
  const [open, setOpen] = useState<string | null>(null);
  return (
    <>
      <h2>Chỉ số thị trường</h2>
      <table className="fv-table" aria-label="Định giá chỉ số">
        <thead><tr><th>Chỉ số</th><th className="num">Điểm</th><th className="num">Mức hợp lý</th><th className="num">Chênh lệch</th><th>Kết luận</th>
          <th>P/E</th><th>P/B</th><th>Số liệu</th><th /></tr></thead>
        <tbody>{rows.map((r) => (
          <Fragment key={r.symbol}>
          <tr>
            <td data-label="Chỉ số"><strong>{r.name}</strong></td>
            <td data-label="Điểm" className="num">{r.close ? formatDecimal(r.close, 2) : "—"}</td>
            <td data-label="Mức hợp lý" className="num">{r.fair ? <>{formatDecimal(r.fair, 2)}<div className="caption">{formatDecimal(r.low, 2)} – {formatDecimal(r.high, 2)}</div></> : "—"}</td>
            <td data-label="Chênh lệch" className="num">{r.gap ? signedPct(r.gap) : "—"}</td>
            <td data-label="Kết luận"><span className={`pill ${VERDICT[r.verdict].tone}`}>{VERDICT[r.verdict].label}</span>{r.reason && <div className="caption">{r.reason}</div>}</td>
            <td data-label="P/E">{multiple(r.methods.find((m) => m.method === "pe_history"))}</td>
            <td data-label="P/B">{multiple(r.methods.find((m) => m.method === "pb_history"))}</td>
            <td data-label="Số liệu">{r.as_of ? vnDate(r.as_of) : "—"}</td>
            <td><button className="btn" aria-expanded={open === r.symbol} onClick={() => setOpen(open === r.symbol ? null : r.symbol)}
              aria-label={`Chi tiết ${r.name}`}>Chi tiết</button></td>
          </tr>
          {open === r.symbol && <tr className="fv-detail"><td colSpan={9}><MultipleCharts symbol={r.symbol} /></td></tr>}
          </Fragment>))}
        </tbody>
      </table>
      <p className="caption">P/E, P/B chỉ số theo ngày từ VNDirect; mức hợp lý = điểm × trung vị 5 năm / hiện tại, trung vị của hai phương án.
        P/E tính trên lợi nhuận bốn quý gần nhất nên đổi khi doanh nghiệp công bố báo cáo quý.</p>
      <h2>Cổ phiếu theo dõi</h2>
    </>
  );
}

export function FairValueView() {
  const [board, setBoard] = useState<Board | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [sector, setSector] = useState("");
  const [history, setHistory] = useState<HistoryFilter>("all");
  useEffect(() => { api<Board>("fairvalue").then(setBoard, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const historyDay = useMemo(() => (board?.rows ?? []).map((r) => r.own_history?.date).filter((d): d is string => !!d).sort().at(-1), [board]);
  const sectors = useMemo(() => [...new Set((board?.rows ?? []).map((r) => r.sector))].sort((a, b) => a.localeCompare(b, "vi")), [board]);
  const rows = useMemo(() => {
    const q = query.trim().toUpperCase();
    return (board?.rows ?? []).filter((r) => (filter === "all" || (filter === "held" ? r.held : r.verdict === filter))
      && (!q || r.symbol.includes(q)) && (!sector || r.sector === sector) && belowOwnMedian(r.own_history, history))
      .sort((a, b) => (a.gap === null ? 1 : b.gap === null ? -1 : Number(a.gap) - Number(b.gap)));
  }, [board, filter, query, sector, history]);
  if (error) return <p className="errors" role="alert">{error}</p>;
  if (!board) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  const s = board.settings;
  return (
    <section className="surface">
      <p className="notice">Định giá tham khảo từ báo cáo tài chính công bố (VNDirect; mã chưa có số VNDirect thì Vnstock gói miễn phí), không phải khuyến nghị. Lợi suất yêu cầu {pct(s.required_return)},
        tăng trưởng dài hạn {pct(s.long_term_growth)}, ngưỡng Rẻ/Đắt ±{pct(s.threshold)} so với giá hợp lý (trung vị các phương án). Sửa trong Cài đặt.</p>
      {board.indices && board.indices.length > 0 && <IndexTable rows={board.indices} />}
      <div className="actions" role="radiogroup" aria-label="Lọc">
        {[["all", "Tất cả"], ["cheap", "Rẻ"], ["fair", "Hợp lý"], ["expensive", "Đắt"], ["insufficient", "Chưa đủ dữ liệu"], ["held", "Đang nắm"]].map(([id, label]) => (
          <label key={id} className="choice"><input type="radio" name="fv-filter" checked={filter === id} onChange={() => setFilter(id)} />{label}</label>))}
      </div>
      <div className="fv-search">
        <label className="field">Tìm mã<input type="search" value={query} placeholder="Ví dụ: FPT" maxLength={10} autoComplete="off"
          onChange={(e) => setQuery(e.target.value)} /></label>
        <label className="field">Ngành<select value={sector} onChange={(e) => setSector(e.target.value)}>
          <option value="">Tất cả ngành</option>{sectors.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
        <label className="field">So với lịch sử<select value={history} onChange={(e) => setHistory(e.target.value as HistoryFilter)}>
          <option value="all">Tất cả</option><option value="pe">P/E dưới trung vị 5 năm</option><option value="pb">P/B dưới trung vị 5 năm</option>
          <option value="both">Cả P/E và P/B dưới trung vị 5 năm</option></select></label>
        <p className="caption" role="status">Đang hiện {rows.length}/{board.rows.length} mã
          {(query || sector || filter !== "all" || history !== "all") && <> · <button type="button" className="link-btn"
            onClick={() => { setQuery(""); setSector(""); setFilter("all"); setHistory("all"); }}>Bỏ lọc</button></>}
          {sector && (() => {
            // The sector's comparison lives on each ticker's page; open it on the first ticker of the sector.
            const first = board.rows.filter((r) => r.sector === sector).map((r) => r.symbol).sort()[0];
            return first ? <> · <Link href={`/research/${first}#so-sanh-cung-nganh`}>So sánh ngành này</Link></> : null;
          })()}</p>
      </div>
      {rows.length === 0 && <p className="muted">Không có mã nào khớp bộ lọc.</p>}
      <table className="fv-table" aria-label="Định giá tham khảo">
        <thead><tr><th>Mã</th><th className="num">Giá</th><th className="num">Giá hợp lý</th><th className="num">Chênh lệch</th><th>Kết luận</th><th>P/E</th><th>P/B</th><th>Chất lượng</th><th>Số liệu</th><th /></tr></thead>
        <tbody>{rows.map((r) => (
          <Fragment key={r.symbol}>
            <tr>
              <td data-label="Mã"><Link href={`/research/${r.symbol}`}><strong>{r.symbol}</strong></Link>{r.held && <> <span className="pill good">Đang nắm</span></>}<div className="caption">{r.sector}</div></td>
              <td data-label="Giá" className="num">{formatVnd(r.price)}</td>
              <td data-label="Giá hợp lý" className="num">{r.fair ? <>{formatVnd(r.fair)}<div className="caption">{formatVnd(r.low, { unit: false })} – {formatVnd(r.high, { unit: false })}</div></> : "—"}</td>
              <td data-label="Chênh lệch" className="num">{r.gap ? signedPct(r.gap) : "—"}</td>
              <td data-label="Kết luận"><span className={`pill ${VERDICT[r.verdict].tone}`}>{VERDICT[r.verdict].label}</span>{r.reason && <div className="caption">{r.reason}</div>}</td>
              <td data-label="P/E"><OwnCell row={r} kind="pe" /></td>
              <td data-label="P/B"><OwnCell row={r} kind="pb" /></td>
              <td data-label="Chất lượng"><FScoreCell q={r.quality} /></td>
              <td data-label="Số liệu">{r.latest_quarter ?? "—"}{r.new_quarter && <> <span className="pill warn">Quý mới</span></>}</td>
              <td><button className="btn" aria-expanded={open === r.symbol} onClick={() => setOpen(open === r.symbol ? null : r.symbol)}
                aria-label={`Chi tiết ${r.symbol}`}>Chi tiết</button></td>
            </tr>
            {open === r.symbol && <tr className="fv-detail"><td colSpan={10}>
              <MethodList row={r} />
              <QualityList symbol={r.symbol} q={r.quality} />
              <MultipleCharts symbol={r.symbol} />
            </td></tr>}
          </Fragment>))}
        </tbody>
      </table>
      <p className="caption">P/E, P/B của mã tự tính theo cuối tháng từ báo cáo và giá chưa điều chỉnh của VNDirect (vốn hóa ÷ lợi nhuận công ty mẹ 4 quý,
        ÷ vốn chủ công ty mẹ), hiện tại theo giá phiên mới nhất{historyDay ? ` (${vnDate(historyDay)})` : ""}, so với trung vị 5 năm theo cuối tháng của chính mã; khác phương án &quot;P/E lịch sử&quot; trong Chi tiết (theo giá
        cuối năm) và không đổi kết luận Rẻ/Hợp lý/Đắt.</p>
    </section>
  );
}
