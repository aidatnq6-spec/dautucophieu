"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";

export type RrRow = { name: string; amount: string; grouped: boolean; related: boolean; secured: boolean | null; interest: boolean | null;
  collect_within: string | null; kind?: RrKind | null; rate?: string | null; accrued_interest?: string | null; term?: RrTerm | null };
export type RrTerm = "short" | "long";
export const TERM: Record<RrTerm, string> = { short: "Ngắn hạn", long: "Dài hạn" };
export type BorrowingCost = { cost: string | null; interest: string | null; avg_debt: string | null; reason: "no_prior_year" | "missing" | "no_debt" | "below_floor" | null };
export type RrLine = { row_kind: RrKind; term: RrTerm; related: string; line: string | null; share: string | null; not_split: boolean; over: boolean };
export type RrLending = { amount: string; equity: string | null; share: string | null };
export type DealType = "sale" | "purchase" | "lend" | "collect" | "buy_asset" | "sell_asset" | "other" | "payable";
export const DEAL: Record<DealType, string> = { sale: "Bán hàng, dịch vụ", purchase: "Mua hàng, dịch vụ", lend: "Cho vay, cho mượn", collect: "Thu hồi cho vay",
  buy_asset: "Mua tài sản", sell_asset: "Bán tài sản", other: "Giao dịch khác", payable: "Phải trả cuối năm" };
export type Dealing = { name: string; type: DealType; amount: string };
export type Against = { amount: string; base: string | null; share: string | null };
type DealingsView = { sale: Against | null; purchase: Against | null; lend: Against | null; collect: Against | null; interest: Against | null;
  buy_asset: string | null; sell_asset: string | null; other: string | null; payable: string | null; net_receivable: string | null };
export type RrKind = "customer" | "prepay" | "other" | "loan";
export const KIND: Record<RrKind, string> = { customer: "Phải thu khách hàng", prepay: "Trả trước người bán", other: "Phải thu khác", loan: "Cho vay" };
type Year = { year: string; source: string; rows: RrRow[]; related_total: string; named_related: string; accrued_interest?: string | null;
  borrowing_cost?: BorrowingCost | null; unread_rates?: string[]; lines?: RrLine[]; unplaced?: string[]; related_lending?: RrLending | null;
  dealings?: Dealing[]; dealings_view?: DealingsView | null };
export type Finding =
  | { kind: "vanished"; year: string; from_year: string; name: string; amount: string; row_kind?: RrKind | null; group: { name: string; amount: string } | null }
  | { kind: "not_collected"; year: string; name: string; before: string; now: string; promised: string }
  | { kind: "unsecured_free"; year: string; name: string; amount: string }
  | { kind: "interest_piling"; year: string; name: string; before: string; now: string; rate: string | null }
  | { kind: "cheap_to_related"; year: string; name: string; amount: string; rate: string; cost: string }
  | { kind: "long_below_short"; year: string; long: { name: string; rate: string }[]; short: { name: string; rate: string }[] }
  | ({ kind: "related_lending_high"; year: string } & RrLending)
  | { kind: "over_line"; year: string; row_kind: RrKind; term: RrTerm; related: string; line: string }
  | ({ kind: "related_trade_high"; year: string; type: "sale" | "purchase" } & Against);
const LABEL: Record<Finding["kind"], string> = { vanished: "Không còn nêu tên", not_collected: "Chưa thu", interest_piling: "Lãi treo tăng",
  unsecured_free: "Không bảo đảm, không lãi", cheap_to_related: "Cho vay rẻ hơn chi phí vay", long_below_short: "Dài hạn lãi thấp hơn ngắn hạn",
  related_lending_high: "Cho bên liên quan vay lớn so với vốn chủ", over_line: "Lớn hơn dòng trên bảng cân đối",
  related_trade_high: "Mua bán lớn với bên liên quan" };
// each dealing in words, and the VNDirect line it is set against
const AGAINST: Record<"sale" | "purchase" | "lend" | "collect" | "interest", [string, string]> = {
  sale: ["Bán cho bên liên quan", "doanh thu thuần"], purchase: ["Mua từ bên liên quan", "giá vốn hàng bán"],
  lend: ["Cho bên liên quan vay, cho mượn", "tiền chi cho vay trong năm"], collect: ["Thu hồi cho vay từ bên liên quan", "tiền thu hồi cho vay trong năm"],
  interest: ["Lãi cho bên liên quan vay", "doanh thu tài chính"] };
const LINE_KIND: Record<RrKind, string> = { customer: "Phải thu khách hàng", prepay: "Trả trước người bán", other: "Phải thu khác", loan: "Cho vay" };
type View = { symbol: string; version: number; years: Year[]; findings: Finding[] };
type Proposal = { status: "ok" | "unverified" | "no_passages"; reason?: string; rows: (RrRow & { page: number })[];
  dropped: { name: string; reason: string }[]; url: string; cost_usd: string };
const DROPPED: Record<string, string> = { amount_not_on_page: "số dư không có trên trang AI ghi", page_not_sent: "trang không thuộc phần đã đọc",
  no_name: "thiếu tên" };

/** The note after an AI proposal: what was filled in and what was left out, and why. */
export function proposalNote(p: Proposal): string {
  if (p.status === "no_passages") return "Tài liệu không có đoạn nào về phải thu bên liên quan; chưa gửi gì cho AI.";
  if (p.status === "unverified") return "AI không ghi đúng đơn vị tính của tài liệu, nên không điền gì.";
  const kept = p.rows.length ? `Đã điền ${p.rows.length} dòng (trang ${[...new Set(p.rows.map((r) => r.page))].join(", ")}): đọc lại từng dòng rồi mới lưu.` : "AI không tìm thấy khoản nào.";
  const left = p.dropped.length ? ` Bỏ ${p.dropped.length} dòng: ${p.dropped.map((d) => `${d.name || "—"} (${DROPPED[d.reason] ?? d.reason})`).join("; ")}.` : "";
  return `${kept}${left} Chi phí ${p.cost_usd} USD.`;
}

type Draft = { name: string; amount: string; grouped: boolean; related: boolean; secured: "" | "yes" | "no"; interest: "" | "yes" | "no"; collect_within: string;
  kind: "" | RrKind; rate: string; accrued_interest: string; term: "" | RrTerm };

export const ty = (v: string) => `${Number(v).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} tỷ`;
const tri = (v: boolean | null) => (v === null ? "—" : v ? "có" : "không");
const EMPTY: Draft = { name: "", amount: "", grouped: false, related: true, secured: "", interest: "", collect_within: "", kind: "", rate: "", accrued_interest: "", term: "" };
const pct = (v: string) => `${(Number(v) * 100).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}%`;

/** The balance-sheet line a related part sits in. */
export function lineName(l: Pick<RrLine, "row_kind" | "term" | "not_split">): string {
  return `${LINE_KIND[l.row_kind]} ${TERM[l.term].toLowerCase()}${l.not_split ? " (từ 2026 VNDirect không tách riêng dòng này, Thông tư 99)" : ""}`;
}

/** Related lending against equity, or why there is no share. */
export function lendingText(l: RrLending): string {
  const base = `Cho bên liên quan vay ${ty(l.amount)}`;
  if (l.share) return `${base}, bằng ${pct(l.share)} vốn chủ (${ty(l.equity!)}).`;
  if (l.equity !== null) return `${base}; vốn chủ âm (${ty(l.equity)}) nên không tính tỷ lệ.`;
  return `${base}; chưa có vốn chủ của năm này trong kho.`;
}

/** One kind of the year's dealings against its VNDirect line, or why there is no share. */
export function dealingLine(kind: keyof typeof AGAINST, a: Against): string {
  const [what, line] = AGAINST[kind];
  const head = `${what} ${ty(a.amount)}${kind === "interest" ? " (theo Doanh thu tài chính theo loại)" : ""}`;
  if (a.share && a.base) return `${head}, bằng ${pct(a.share)} ${line} (${ty(a.base)}).`;
  return `${head}; chưa có ${line} của năm này trong kho.`;
}

/** The company's own cost of borrowing for the year, and how it is worked out, or why there is none. */
export function costText(year: string, c: BorrowingCost | null | undefined): string {
  if (!c) return `Chưa có báo cáo năm ${year} của công ty trong kho để tính chi phí vay.`;
  if (c.reason === "no_prior_year") return `Chưa tính được chi phí vay của công ty năm ${year}: thiếu báo cáo năm trước để lấy dư nợ đầu năm.`;
  if (c.reason === "missing") return `Chưa tính được chi phí vay của công ty năm ${year}: VNDirect thiếu chi phí lãi vay hoặc dư nợ vay.`;
  if (c.reason === "no_debt" || !c.cost || !c.interest || !c.avg_debt) return `Công ty không có nợ vay năm ${year} nên không so lãi suất.`;
  const base = `Chi phí vay của công ty năm ${year}: ${pct(c.cost)}/năm (chi phí lãi vay ${ty(c.interest)} / dư nợ vay bình quân đầu và cuối năm ${ty(c.avg_debt)}; VNDirect)`;
  return c.reason === "below_floor" ? `${base}, dưới 2% nên không so lãi suất: lãi vay có thể đã vốn hóa vào dự án.` : `${base}.`;
}

/** One finding in words. */
export function findingText(f: Finding): string {
  if (f.kind === "vanished") {
    const what = f.row_kind === "prepay" ? " (nhà cung cấp được nêu tên trong thuyết minh trả trước)" : "";
    return `${f.name}${what} (${ty(f.amount)} năm ${f.from_year}) không còn được nêu tên năm ${f.year}`
      + (f.group ? `; có thể đã nằm trong dòng gộp "${f.group.name}" (${ty(f.group.amount)}).` : ".")
      + " Đọc thuyết minh năm trước để biết đối tượng và hỏi khoản này đã thu chưa.";
  }
  if (f.kind === "not_collected") {
    return `${f.name}: hứa thu trong ${f.promised}, nhưng năm ${f.year} vẫn còn ${ty(f.now)} (năm trước ${ty(f.before)}).`;
  }
  if (f.kind === "interest_piling") {
    return `${f.name}: lãi cho vay phải thu tăng từ ${ty(f.before)} lên ${ty(f.now)} năm ${f.year}${f.rate ? ` (lãi suất ${f.rate})` : ""}. `
      + "Lãi được ghi vào doanh thu tài chính nhưng chưa thu được tiền: lợi nhuận \"giấy\", có thể phải trích dự phòng sau này.";
  }
  if (f.kind === "cheap_to_related") {
    return `${f.name}: cho vay ${ty(f.amount)} ở lãi suất ${f.rate} năm ${f.year}, thấp hơn chi phí vay của chính công ty (${pct(f.cost)}/năm) từ 1 điểm % trở lên. `
      + "Công ty đi vay đắt để cho bên liên quan vay rẻ: một ưu đãi chi phí vốn cho bên đó; hỏi vì sao.";
  }
  if (f.kind === "long_below_short") {
    const list = (xs: { name: string; rate: string }[]) => xs.map((x) => `${x.name} ${x.rate}`).join(", ");
    return `Năm ${f.year}, khoản cho bên liên quan vay dài hạn lãi thấp hơn mọi khoản ngắn hạn: dài hạn ${list(f.long)}; ngắn hạn ${list(f.short)}. `
      + "Bình thường cho vay dài hạn lãi cao hơn ngắn hạn.";
  }
  if (f.kind === "related_lending_high") {
    return `Năm ${f.year} cho bên liên quan vay ${ty(f.amount)}, bằng ${pct(f.share!)} vốn chủ (${ty(f.equity!)}), từ 30% trở lên. `
      + "Nếu bên vay mất khả năng trả, phần trích lập dự phòng đi thẳng vào vốn chủ.";
  }
  if (f.kind === "related_trade_high") {
    const [what, line] = AGAINST[f.type];
    return `Năm ${f.year} ${what.charAt(0).toLowerCase()}${what.slice(1)} ${ty(f.amount)}, bằng ${pct(f.share!)} ${line} (${ty(f.base!)}), từ 10% trở lên. `
      + `Hỏi giá ${f.type === "sale" ? "bán" : "mua"} có theo giá thị trường không: giá nâng lên hay hạ xuống là cách chuyển lợi nhuận giữa các công ty.`;
  }
  if (f.kind === "over_line") {
    return `Năm ${f.year}, phần bên liên quan của ${lineName({ row_kind: f.row_kind, term: f.term, not_split: false }).toLowerCase()} (${ty(f.related)}) `
      + `lớn hơn cả dòng đó trên bảng cân đối (${ty(f.line)}): nhập sai số, sai loại, hoặc khác kỳ với báo cáo năm.`;
  }
  return `${f.name}: phải thu bên liên quan ${ty(f.amount)} năm ${f.year}, không có bảo đảm và không tính lãi.`;
}

const toDraft = (r: RrRow): Draft => ({ name: r.name, amount: r.amount.replace(".", ","), grouped: r.grouped, related: r.related,
  secured: r.secured === null ? "" : r.secured ? "yes" : "no", interest: r.interest === null ? "" : r.interest ? "yes" : "no", collect_within: r.collect_within ?? "", kind: r.kind ?? "",
  rate: r.rate ?? "", accrued_interest: (r.accrued_interest ?? "").replace(".", ","), term: r.term ?? "" });
const fromDraft = (d: Draft) => ({ name: d.name, amount: d.amount, grouped: d.grouped, related: d.related,
  secured: d.secured === "" ? null : d.secured === "yes", interest: d.interest === "" ? null : d.interest === "yes", collect_within: d.collect_within || null, kind: d.kind || null,
  rate: d.rate || null, accrued_interest: d.accrued_interest || null, term: d.term || null });

/** Sổ phải thu bên liên quan: the owner copies each year's notes; the app sets the years side by side and says what a later year stops naming. */
export function RelatedReceivables({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [year, setYear] = useState("");
  const [source, setSource] = useState("");
  const [rows, setRows] = useState<Draft[]>([{ ...EMPTY }]);
  const [deals, setDeals] = useState<Dealing[]>([]);
  const [busy, setBusy] = useState(false);
  const [aiUrl, setAiUrl] = useState("");
  const [note, setNote] = useState<string | null>(null);
  useEffect(() => { api<View>(`related-receivables/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  if (!view) return error ? <section className="surface" aria-label="Phải thu bên liên quan"><h2>Phải thu bên liên quan</h2><p className="muted">{error}</p></section> : null;

  function edit(y: Year) { setYear(y.year); setSource(y.source); setRows(y.rows.length ? y.rows.map(toDraft) : [{ ...EMPTY }]); setDeals(y.dealings ?? []); setError(null); }
  function setDeal(i: number, patch: Partial<Dealing>) { setDeals(deals.map((d, k) => (k === i ? { ...d, ...patch } : d))); }
  function setRow(i: number, patch: Partial<Draft>) { setRows(rows.map((r, k) => (k === i ? { ...r, ...patch } : r))); }
  async function send(path: string, body: object) {
    setBusy(true); setError(null);
    try {
      setView(await api<View>(path, { method: path.endsWith("/delete") ? "POST" : "PUT", body: { ...body, expected_version: view!.version, request_id: requestId() } }));
      return true;
    } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Không lưu được."); return false; } finally { setBusy(false); }
  }
  async function propose() {
    if (!/^20\d{2}$/.test(year.trim())) { setError("Nhập năm trước, dạng 2020."); return; }
    setBusy(true); setError(null); setNote(null);
    try {
      const p = await api<Proposal>(`ai-docs/${symbol}/related-receivables`, { method: "POST", body: { url: aiUrl, year: year.trim() } });
      if (p.rows.length) {
        setRows(p.rows.map(toDraft));
        setSource((s) => s || `BCTC năm ${year.trim()}, thuyết minh bên liên quan (AI đề xuất, đã đối chiếu): ${p.url}`);
      }
      setNote(proposalNote(p));
    } catch (e) { setError(e instanceof ApiError ? e.failure.message : "AI chưa đề xuất được."); } finally { setBusy(false); }
  }
  async function save() {
    if (!/^20\d{2}$/.test(year.trim())) { setError("Năm theo dạng 2020."); return; }
    if (await send(`related-receivables/${symbol}/${year.trim()}`, { source, rows: rows.filter((r) => r.name.trim() || r.amount.trim()).map(fromDraft),
      dealings: deals.filter((d) => d.name.trim() || d.amount.trim()) })) {
      setYear(""); setSource(""); setRows([{ ...EMPTY }]); setDeals([]);
    }
  }

  return (
    <section className="surface" aria-label="Phải thu bên liên quan">
      <h2>Phải thu bên liên quan</h2>
      <p className="caption">Chép từ thuyết minh phải thu, trả trước cho người bán (các nhà cung cấp chiếm từ 10% được nêu tên) và giao dịch với bên liên quan của từng năm (đơn vị tỷ đồng, kèm nguồn). Phần mềm đặt các năm cạnh nhau
        và báo khi một đối tượng có tên năm trước không còn được nêu năm sau, khi khoản hứa thu trong hạn vẫn còn từ một nửa, và khoản bên liên quan không bảo đảm,
        không lãi; lãi suất cho bên liên quan vay được so với chi phí vay của chính công ty, từng phần bên liên quan được đặt cạnh dòng của nó trên bảng cân đối, và giao dịch trong năm được so với doanh thu, giá vốn, tiền cho vay (số VNDirect). Số do bạn nhập; lưu trên máy, không gửi đi đâu.</p>
      {view.findings.length > 0 && <ul className="quality-list" data-testid="rr-findings">{view.findings.map((f, i) => (
        <li key={i}><span className="pill warn">{LABEL[f.kind]}</span> {findingText(f)}</li>))}
      </ul>}
      {view.years.map((y) => (
        <div key={y.year} className="rr-year">
          <h3>Năm {y.year} <span className="caption">— {y.source}</span></h3>
          <div className="tablewrap"><table className="fv-table" aria-label={`Phải thu bên liên quan năm ${y.year}`}>
            <thead><tr><th>Đối tượng</th><th>Loại</th><th>Kỳ hạn</th><th className="num">Số dư</th><th>Bên liên quan</th><th>Bảo đảm</th><th>Có lãi</th><th>Lãi suất</th><th className="num">Lãi phải thu</th><th>Hạn thu</th></tr></thead>
            <tbody>{y.rows.map((r) => (
              <tr key={r.name}>
                <td data-label="Đối tượng">{r.name}{r.grouped && <span className="caption"> (dòng gộp)</span>}</td>
                <td data-label="Loại">{r.kind ? KIND[r.kind] : "—"}</td>
                <td data-label="Kỳ hạn">{r.term ? TERM[r.term] : "—"}</td>
                <td className="num" data-label="Số dư">{ty(r.amount)}</td>
                <td data-label="Bên liên quan">{r.related ? "có" : "không"}</td>
                <td data-label="Bảo đảm">{tri(r.secured)}</td>
                <td data-label="Có lãi">{tri(r.interest)}</td>
                <td data-label="Lãi suất">{r.rate ?? "—"}</td>
                <td className="num" data-label="Lãi phải thu">{r.accrued_interest ? ty(r.accrued_interest) : "—"}</td>
                <td data-label="Hạn thu">{r.collect_within ?? "—"}</td>
              </tr>))}
            </tbody>
          </table></div>
          {(y.lines?.length ?? 0) > 0 && <div className="tablewrap"><table className="fv-table" aria-label={`Phần bên liên quan trên bảng cân đối năm ${y.year}`}>
            <thead><tr><th>Dòng trên bảng cân đối</th><th className="num">Bên liên quan</th><th className="num">Cả dòng (VNDirect)</th><th className="num">Bên liên quan chiếm</th></tr></thead>
            <tbody>{y.lines!.map((l) => (
              <tr key={`${l.row_kind}-${l.term}`}>
                <td data-label="Dòng">{lineName(l)}</td>
                <td className="num" data-label="Bên liên quan">{ty(l.related)}</td>
                <td className="num" data-label="Cả dòng">{l.line === null ? (l.row_kind === "prepay" && l.term === "long" ? "không có dòng" : "chưa có số") : ty(l.line)}</td>
                <td className="num" data-label="Chiếm">{l.share ? pct(l.share) : "—"}{l.over && <span className="pill warn"> lớn hơn dòng</span>}</td>
              </tr>))}
            </tbody>
          </table></div>}
          {(y.dealings?.length ?? 0) > 0 && <>
            <div className="tablewrap"><table className="fv-table" aria-label={`Giao dịch với bên liên quan năm ${y.year}`}>
              <thead><tr><th>Bên liên quan</th><th>Giao dịch</th><th className="num">Số tiền</th></tr></thead>
              <tbody>{y.dealings!.map((d, i) => (
                <tr key={i}><td data-label="Bên liên quan">{d.name}</td><td data-label="Giao dịch">{DEAL[d.type]}</td><td className="num" data-label="Số tiền">{ty(d.amount)}</td></tr>))}
              </tbody>
            </table></div>
            {y.dealings_view && <ul className="caption" data-testid="rr-dealings">
              {(["sale", "purchase", "lend", "collect", "interest"] as const).map((k) => y.dealings_view![k] && <li key={k}>{dealingLine(k, y.dealings_view![k]!)}</li>)}
              {y.dealings_view.buy_asset && <li>Mua tài sản từ bên liên quan {ty(y.dealings_view.buy_asset)}.</li>}
              {y.dealings_view.sell_asset && <li>Bán tài sản cho bên liên quan {ty(y.dealings_view.sell_asset)}.</li>}
              {y.dealings_view.payable && <li>Phải trả bên liên quan cuối năm {ty(y.dealings_view.payable)}; phải thu bên liên quan trừ phải trả còn {ty(y.dealings_view.net_receivable!)}.</li>}
            </ul>}
          </>}
          <p className="caption">{y.related_lending ? `${lendingText(y.related_lending)} ` : ""}
            {y.unplaced?.length ? `Chưa đặt được vào dòng nào (thiếu loại hoặc kỳ hạn): ${y.unplaced.join(", ")}. ` : ""}
            Phải thu bên liên quan {ty(y.related_total)}, trong đó nêu tên {ty(y.named_related)}.
            {y.accrued_interest ? ` Lãi cho vay phải thu ${ty(y.accrued_interest)}.` : ""}{" "}{costText(y.year, y.borrowing_cost)}
            {y.unread_rates?.length ? ` Lãi suất không đọc được (chỉ đọc một con số % hoặc khoảng "8%–8,6%"): ${y.unread_rates.join(", ")}.` : ""}{" "}
            <button type="button" className="btn text" disabled={busy} onClick={() => edit(y)}>Sửa năm {y.year}</button>{" "}
            <button type="button" className="btn text" disabled={busy} onClick={() => send(`related-receivables/${symbol}/${y.year}/delete`, {})}>Xóa năm {y.year}</button></p>
        </div>))}

      <h3>{view.years.some((y) => y.year === year.trim()) ? `Sửa năm ${year.trim()}` : "Thêm một năm"}</h3>
      <form className="formgrid" aria-label="Nhập phải thu bên liên quan" onSubmit={(e) => { e.preventDefault(); void save(); }}>
        <label className="field">Năm<input aria-label="Năm báo cáo" inputMode="numeric" maxLength={4} value={year} onChange={(e) => setYear(e.target.value)} /></label>
        <label className="field">Nguồn<input aria-label="Nguồn thuyết minh" maxLength={300} value={source} placeholder="BCTC hợp nhất 2020, thuyết minh 38"
          onChange={(e) => setSource(e.target.value)} /></label>
        {rows.map((r, i) => (
          <fieldset key={i} className="rr-row">
            <legend>Dòng {i + 1}</legend>
            <label className="field">Đối tượng<input aria-label={`Đối tượng dòng ${i + 1}`} maxLength={120} value={r.name} onChange={(e) => setRow(i, { name: e.target.value })} /></label>
            <label className="field">Số dư (tỷ)<input aria-label={`Số dư dòng ${i + 1}`} inputMode="decimal" value={r.amount} onChange={(e) => setRow(i, { amount: e.target.value })} /></label>
            <label className="check"><input type="checkbox" checked={r.related} onChange={(e) => setRow(i, { related: e.target.checked })} /> Bên liên quan</label>
            <label className="check"><input type="checkbox" checked={r.grouped} onChange={(e) => setRow(i, { grouped: e.target.checked })} /> Dòng gộp (không nêu tên)</label>
            <label className="field">Bảo đảm<select aria-label={`Bảo đảm dòng ${i + 1}`} value={r.secured} onChange={(e) => setRow(i, { secured: e.target.value as Draft["secured"] })}>
              <option value="">Không rõ</option><option value="yes">Có</option><option value="no">Không</option></select></label>
            <label className="field">Có lãi<select aria-label={`Có lãi dòng ${i + 1}`} value={r.interest} onChange={(e) => setRow(i, { interest: e.target.value as Draft["interest"] })}>
              <option value="">Không rõ</option><option value="yes">Có</option><option value="no">Không</option></select></label>
            <label className="field">Loại<select aria-label={`Loại dòng ${i + 1}`} value={r.kind} onChange={(e) => setRow(i, { kind: e.target.value as Draft["kind"] })}>
              <option value="">Không rõ</option>{(Object.keys(KIND) as RrKind[]).map((k) => <option key={k} value={k}>{KIND[k]}</option>)}</select></label>
            <label className="field">Kỳ hạn<select aria-label={`Kỳ hạn dòng ${i + 1}`} value={r.term} onChange={(e) => setRow(i, { term: e.target.value as Draft["term"] })}>
              <option value="">Không rõ</option><option value="short">Ngắn hạn</option><option value="long">Dài hạn</option></select></label>
            <label className="field">Lãi suất<input aria-label={`Lãi suất dòng ${i + 1}`} maxLength={60} placeholder="8%–8,6%/năm" value={r.rate}
              onChange={(e) => setRow(i, { rate: e.target.value })} /></label>
            <label className="field">Lãi phải thu (tỷ)<input aria-label={`Lãi phải thu dòng ${i + 1}`} inputMode="decimal" value={r.accrued_interest}
              onChange={(e) => setRow(i, { accrued_interest: e.target.value })} /></label>
            <label className="field">Hạn thu<input aria-label={`Hạn thu dòng ${i + 1}`} maxLength={60} placeholder="6–12 tháng" value={r.collect_within}
              onChange={(e) => setRow(i, { collect_within: e.target.value })} /></label>
            {rows.length > 1 && <button type="button" className="btn text" onClick={() => setRows(rows.filter((_, k) => k !== i))}>Bỏ dòng {i + 1}</button>}
          </fieldset>))}
        <h4>Giao dịch với bên liên quan trong năm và phải trả cuối năm</h4>
        <p className="caption">Chép từ thuyết minh giao dịch với bên liên quan. Lãi cho bên liên quan vay lấy từ khối Doanh thu tài chính theo loại, không nhập ở đây.</p>
        {deals.map((d, i) => (
          <fieldset key={i} className="rr-row">
            <legend>Giao dịch {i + 1}</legend>
            <label className="field">Bên liên quan<input aria-label={`Bên liên quan giao dịch ${i + 1}`} maxLength={120} value={d.name} onChange={(e) => setDeal(i, { name: e.target.value })} /></label>
            <label className="field">Giao dịch<select aria-label={`Loại giao dịch ${i + 1}`} value={d.type} onChange={(e) => setDeal(i, { type: e.target.value as DealType })}>
              {(Object.keys(DEAL) as DealType[]).map((k) => <option key={k} value={k}>{DEAL[k]}</option>)}</select></label>
            <label className="field">Số tiền (tỷ)<input aria-label={`Số tiền giao dịch ${i + 1}`} inputMode="decimal" value={d.amount} onChange={(e) => setDeal(i, { amount: e.target.value })} /></label>
            <button type="button" className="btn text" onClick={() => setDeals(deals.filter((_, k) => k !== i))}>Bỏ giao dịch {i + 1}</button>
          </fieldset>))}
        <div className="actions"><button type="button" className="btn" onClick={() => setDeals([...deals, { name: "", type: "sale", amount: "" }])}>Thêm giao dịch</button></div>
        <div className="actions rr-ai">
          <label className="field">Link BCTC để AI đề xuất<input aria-label="Link BCTC cho AI" type="url" maxLength={500} placeholder="https://…/bctc-2020.pdf"
            value={aiUrl} onChange={(e) => setAiUrl(e.target.value)} /></label>
          <button type="button" className="btn" disabled={busy || !aiUrl.trim()} onClick={() => void propose()}>AI đề xuất từ BCTC</button>
        </div>
        {note && <p className="notice" data-testid="rr-ai-note">{note}</p>}
        <div className="actions">
          <button type="button" className="btn" onClick={() => setRows([...rows, { ...EMPTY }])}>Thêm dòng</button>
          <button type="submit" className="btn primary" disabled={busy}>Lưu năm</button>
        </div>
        {error && <p className="errors" role="alert">{error}</p>}
      </form>
    </section>
  );
}
