"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { ApiError, api, requestId } from "../lib/api";
import { EARNINGS_TABS } from "../lib/earnings-tabs";
import { formatRatio } from "../lib/format";
import { growthText as pct } from "../lib/growth";
import { AssociateSplit } from "./associate-split";
import { PageTabs, TabPart } from "./page-tabs";

type Label = { id: string; label: string; detail: string };
type Labels = { on: Label[]; off: Label[]; reason: string | null };
type Waiting = { symbol: string; held: boolean; posted_ago: string | null; overdue: boolean };
type Row = { symbol: string; sector: string | null; held: boolean; reported: boolean; npat: string | null; yoy: string | null; qoq: string | null; ytd: string | null;
  ytd_yoy: string | null; plan_ratio: string | null; plan_label: string | null; forecast: string | null; vs_forecast: string | null; seasonal_share: string | null; review: string | null;
  posted: string | null; labels: Labels | null; broken: string[] };
type Sector = { sector: string; count: number; reported: number; compared: number; ytd_growth: string | null; up: number; down: number; top: string | null; top_share: string | null;
  ytd_growth_without_top: string | null };
type Cash = { symbol: string; npat: string; cfo: string; ratio: string | null; kind: "paper_profit" | "cash_above" | null; other_liabilities_change: string | null };
type Review = { symbol: string; quarter: string; verdict: string; note: string; at: string };
type View = { quarter: string | null; label?: string; version: number; rows: Row[]; sectors: Sector[]; cash: Cash[]; reviews: Review[]; verdicts: Record<string, string>;
  watched: number; reported: number; label_ago?: string; waiting: Waiting[]; fresh: string[]; with_labels: boolean; review_order: string[] };

const ty = (v: string | null) => (v === null ? "—" : `${(Number(v) / 1e9).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} tỷ`);
const WAITING_SHOWN = 12;
const tone = (v: string | null) => (v === null ? undefined : Number(v) > 0 ? "positive" : Number(v) < 0 ? "negative" : undefined);
const qLabel = (q: string) => `Q${q.slice(-1)}/${q.slice(0, 4)}`;

const dmy = (iso: string | null) => (iso === null ? "—" : iso.split("-").reverse().join("/"));

/** Nhãn đổi: "+2 · −1", opened to the names and what each says. */
function ChangedLabels({ symbol, labels }: { symbol: string; labels: Labels | null }) {
  if (!labels) return <>—</>;
  if (labels.reason) return <span className="caption">{labels.reason}</span>;
  if (!labels.on.length && !labels.off.length) return <span className="muted">không đổi</span>;
  const part = (name: string, list: Label[]) => list.length > 0 && <><strong>{name}</strong><ul>{list.map((l) => <li key={l.id}>{l.label}<span className="caption">{l.detail}</span></li>)}</ul></>;
  return <details className="er-labels"><summary aria-label={`Nhãn đổi của ${symbol}: ${labels.on.length} mới bật, ${labels.off.length} hết bật`}>
    {[labels.on.length ? `+${labels.on.length}` : null, labels.off.length ? `−${labels.off.length}` : null].filter(Boolean).join(" · ")}</summary>
    {part("Mới bật", labels.on)}{part("Hết bật", labels.off)}<Link href={`/research/${symbol}#rui-ro`}>Mở {symbol}</Link></details>;
}

function WaitingList({ list }: { list: Waiting[] }) {
  return <ul className="er-waiting">{list.map((w) => <li key={w.symbol} data-testid={`ew-${w.symbol}`}><Link href={`/research/${w.symbol}`}><strong>{w.symbol}</strong></Link>
    {w.held && <span className="pill">đang nắm</span>}<span>{w.posted_ago ? dmy(w.posted_ago) : <span className="muted">không có ngày</span>}</span>
    {w.overdue && <span className="pill warn">quá ngày của năm trước</span>}</li>)}</ul>;
}

/** Mùa báo cáo: how far the season is, the watched tickers' latest quarter, sectors with and without their biggest mover, profit against cash, and the owner's review of held tickers. */
export function EarningsView() {
  const [view, setView] = useState<View | null>(null);
  const [onlyHeld, setOnlyHeld] = useState(false);
  const [onlyFresh, setOnlyFresh] = useState(false);
  const [full, setFull] = useState(false);  // on a phone: every figure of the cards, not the main ones only
  const [drafts, setDrafts] = useState<Record<string, { verdict: string; note: string }>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => { api<View>("earnings").then(setView, (e) => setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  async function saveReview(symbol: string) {
    if (!view?.quarter) return;
    const d = drafts[symbol];
    if (!d?.verdict) { setMessage(`Chọn kết luận cho ${symbol}.`); return; }
    setBusy(true);
    try {
      setView(await api<View>("earnings/reviews", { method: "PUT", body: { symbol, quarter: view.quarter, verdict: d.verdict, note: d.note ?? "", expected_version: view.version, request_id: requestId() } }));
      setMessage(null);
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); }
    finally { setBusy(false); }
  }
  if (message && !view) return <><p className="errors" role="alert">{message}</p><AssociateSplit /></>;
  if (!view) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  if (!view.quarter) return <><p className="muted">Chưa có báo cáo quý nào của danh sách theo dõi.</p><AssociateSplit /></>;
  const rows = view.rows.filter((r) => r.reported && (!onlyHeld || r.held) && (!onlyFresh || view.fresh.includes(r.symbol)));
  const place = (s: string) => { const at = view.review_order.indexOf(s); return at < 0 ? view.review_order.length : at; };
  const held = view.rows.filter((r) => r.held && r.reported).sort((a, b) => place(a.symbol) - place(b.symbol));
  const flagged = view.cash.filter((c) => c.kind);
  return (
    <PageTabs set={EARNINGS_TABS} name="earnings" label="Các phần của Mùa báo cáo" keep>
      <TabPart block="progress" eager><section className="surface" aria-label="Tiến độ mùa báo cáo">
        <h2>Tiến độ mùa báo cáo {view.label}</h2>
        <p><strong>{view.reported}/{view.watched}</strong> mã đã có báo cáo · mới trong 3 ngày: <strong>{view.fresh.length}</strong> mã</p>
        {view.waiting.length === 0 ? <p className="muted">Mọi mã theo dõi đã có báo cáo {view.label}.</p> : <>
          <h3>Chưa có ({view.waiting.length})</h3>
          <p className="caption">Ngày bên cạnh là ngày VNDirect đưa số {view.label_ago} lên, không phải ngày công ty công bố. “Quá ngày của năm trước” chỉ để biết mà xem, không có nghĩa là công ty nộp trễ.</p>
          <WaitingList list={view.waiting.slice(0, WAITING_SHOWN)} />
          {view.waiting.length > WAITING_SHOWN && <details className="mc-table"><summary>Xem thêm {view.waiting.length - WAITING_SHOWN} mã</summary><WaitingList list={view.waiting.slice(WAITING_SHOWN)} /></details>}</>}
      </section></TabPart>

      <TabPart block="review" eager><section className="surface" id="ra-soat" aria-label="Rà luận điểm sau báo cáo">
        <h2>Rà luận điểm sau báo cáo {view.label}</h2>
        <p className="caption">Với mỗi mã đang nắm đã có báo cáo, ghi kết luận của bạn sau khi đọc số: giữ luận điểm, theo dõi thêm hay xem lại. Mã chưa rà được nhắc ở Việc cần xem. Luận điểm và điều kiện ở <Link href="/portfolio#ke-hoach">Danh mục & Giao dịch</Link>. Mã chưa rà xếp trên, trong đó mã có điều kiện bị phá{view.with_labels ? " hoặc nhãn mới bật" : ""} lên đầu. Phần mềm không kết luận thay bạn.</p>
        {message && <p className="errors" role="alert">{message}</p>}
        {held.length === 0 ? <p className="muted">Không có mã đang nắm nào đã ra báo cáo {view.label}.</p> : <div className="tablewrap"><table className="fv-table" aria-label="Kết luận sau báo cáo">
          <thead><tr><th>Mã</th><th className="num">So cùng kỳ</th><th>Điều kiện bị phá</th>{view.with_labels && <th>Nhãn mới bật</th>}<th>Kết luận</th><th>Ghi chú</th><th /></tr></thead>
          <tbody>{held.map((r) => {
            const d = drafts[r.symbol] ?? { verdict: r.review ?? "", note: "" };
            return <tr key={r.symbol} data-testid={`rv-${r.symbol}`}><td data-label="Mã"><strong>{r.symbol}</strong>{r.review ? <span className="pill good">đã rà</span> : <span className="pill warn">chưa rà</span>}</td>
              <td data-label="So cùng kỳ" className={`num ${tone(r.yoy) ?? ""}`}>{pct(r.yoy)}</td>
              <td data-label="Điều kiện bị phá">{r.broken.length ? r.broken.join("; ") : "—"}</td>
              {view.with_labels && <td data-label="Nhãn mới bật">{r.labels?.on.length ? r.labels.on.map((l) => l.label).join("; ") : r.labels?.reason ? <span className="caption">{r.labels.reason}</span> : "—"}</td>}
              <td data-label="Kết luận"><select aria-label={`Kết luận ${r.symbol}`} value={d.verdict} disabled={busy} onChange={(e) => setDrafts({ ...drafts, [r.symbol]: { ...d, verdict: e.target.value } })}>
                <option value="">Chọn…</option>{Object.entries(view.verdicts).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></td>
              <td data-label="Ghi chú"><input aria-label={`Ghi chú ${r.symbol}`} maxLength={500} value={d.note} disabled={busy} onChange={(e) => setDrafts({ ...drafts, [r.symbol]: { ...d, note: e.target.value } })} /></td>
              <td className="db-actions"><button type="button" className="btn" disabled={busy} aria-label={`Lưu kết luận ${r.symbol}`} onClick={() => void saveReview(r.symbol)}><Save size={14} aria-hidden="true" />Lưu</button></td></tr>;
          })}</tbody>
        </table></div>}
        {view.reviews.length > 0 && <details className="mc-table"><summary>Các lần rà trước ({view.reviews.length})</summary>
          <ul className="er-history">{view.reviews.map((r) => <li key={`${r.symbol}-${r.quarter}`}><strong>{r.symbol}</strong> sau {qLabel(r.quarter)}: {view.verdicts[r.verdict] ?? r.verdict}{r.note ? `, ${r.note}` : ""} <span className="caption">({r.at.slice(8, 10)}/{r.at.slice(5, 7)}/{r.at.slice(0, 4)})</span></li>)}</ul>
        </details>}
      </section></TabPart>

      <TabPart block="results" eager><section className="surface" aria-label="Kết quả từng mã">
        <h2>Kết quả {view.label}: {view.reported}/{view.watched} mã đã có báo cáo</h2>
        <p className="caption">Lợi nhuận sau thuế công ty mẹ, từ báo cáo công khai đã lưu. Lũy kế là từ đầu năm đến {view.label}. Kế hoạch năm và dự phóng là số bạn nhập ở trang từng mã (hoặc kế hoạch CafeF). “Quý này thường chiếm” là tỷ trọng trung bình của quý này trong lợi nhuận cả năm, tối đa 3 năm trước: quý nhỏ thì đừng vội kết luận cả năm. “Số lên ngày” là ngày VNDirect đưa số lên. Mã chưa có báo cáo nằm ở tab Tiến độ & rà soát. Tăng trên 1.000% thì ghi số lần. Không phải khuyến nghị.</p>
        {view.with_labels && <p className="caption">“Nhãn đổi” so nhãn Chất lượng báo cáo của năm nay với năm trước, theo số chưa kiểm toán, có thể đổi khi có BCTC năm kiểm toán. Chỉ tính nhãn đánh giá được ở cả hai năm. Không so các nhãn không dựa trên số trong năm: ý kiến kiểm toán, đổi lãnh đạo, đổi phạm vi hợp nhất, cổ đông, văn bản công bố.</p>}
        <label className="db-check"><input type="checkbox" checked={onlyHeld} onChange={(e) => setOnlyHeld(e.target.checked)} /> Chỉ mã đang nắm</label>
        <label className="db-check"><input type="checkbox" checked={onlyFresh} onChange={(e) => setOnlyFresh(e.target.checked)} /> Mới trong 3 ngày ({view.fresh.length})</label>
        <label className="db-check er-full"><input type="checkbox" checked={full} onChange={(e) => setFull(e.target.checked)} /> Hiện đủ số trên mỗi thẻ</label>
        <div className="tablewrap"><table className={`fv-table er-results${full ? " er-all" : ""}`} aria-label={`Kết quả ${view.label}`}>
          <thead><tr><th>Mã</th><th>Ngành</th><th className="num">LNST quý</th><th className="num">So cùng kỳ</th><th className="num">So quý trước</th><th className="num">Lũy kế so cùng kỳ</th>
            <th className="num">% kế hoạch năm</th><th className="num">So dự phóng của bạn</th><th className="num">Quý này thường chiếm</th><th>Số lên ngày</th>{view.with_labels && <th>Nhãn đổi</th>}</tr></thead>
          <tbody>{rows.map((r) => <tr key={r.symbol} data-testid={`er-${r.symbol}`}>
            <td data-label="Mã"><Link href={`/research/${r.symbol}`}><strong>{r.symbol}</strong></Link>{r.held && <span className="pill">đang nắm</span>}</td>
            <td data-label="Ngành">{r.sector ?? "—"}</td>
            <td data-label="LNST quý" className="num">{ty(r.npat)}</td>
            <td data-label="So cùng kỳ" className={`num ${tone(r.yoy) ?? ""}`}>{pct(r.yoy)}</td><td data-label="So quý trước" className={`num ${tone(r.qoq) ?? ""}`}>{pct(r.qoq)}</td>
            <td data-label="Lũy kế so cùng kỳ" className={`num ${tone(r.ytd_yoy) ?? ""}`}>{pct(r.ytd_yoy)}</td>
            <td data-label="% kế hoạch năm" className={`num ${r.plan_ratio ? "" : "er-more"}`}>{r.plan_ratio ? `${formatRatio(r.plan_ratio, 0)}${r.plan_label && r.plan_label !== "LNST" ? ` (${r.plan_label})` : ""}` : "—"}</td>
            <td data-label="So dự phóng của bạn" className={`num ${tone(r.vs_forecast) ?? ""} ${r.vs_forecast ? "" : "er-more"}`}>{r.vs_forecast ? `${Number(r.vs_forecast) >= 0 ? "hơn" : "kém"} ${formatRatio(String(Math.abs(Number(r.vs_forecast))), 0)}` : "—"}</td>
            <td data-label="Quý này thường chiếm" className="num er-more">{r.seasonal_share ? formatRatio(r.seasonal_share, 0) : "—"}</td>
            <td data-label="Số lên ngày" className="er-more">{dmy(r.posted)}</td>{view.with_labels && <td data-label="Nhãn đổi"><ChangedLabels symbol={r.symbol} labels={r.labels} /></td>}</tr>)}</tbody>
        </table></div>
        {rows.length === 0 && <p className="muted">Không có mã nào khớp bộ lọc.</p>}
      </section></TabPart>

      <TabPart block="sectors" eager><section className="surface" aria-label="Tăng trưởng theo ngành">
        <h2>Tăng trưởng theo ngành (lũy kế từ đầu năm)</h2>
        <p className="caption">Cộng lợi nhuận các mã trong danh sách theo dõi có đủ số của cả hai năm (không phải toàn thị trường). Một ngành tăng mạnh có thể chỉ nhờ một mã: cột cuối là tăng trưởng của ngành khi bỏ mã đóng góp lớn nhất.</p>
        <div className="tablewrap"><table className="fv-table" aria-label="Tăng trưởng theo ngành">
          <thead><tr><th>Ngành</th><th className="num">Mã có số</th><th className="num">Lũy kế so cùng kỳ</th><th className="num">Tăng / giảm</th><th>Đóng góp lớn nhất</th><th className="num">Bỏ mã đó</th></tr></thead>
          <tbody>{view.sectors.map((s) => <tr key={s.sector} data-testid={`es-${s.sector}`}><td data-label="Ngành">{s.sector}</td><td data-label="Mã có số" className="num">{s.compared}/{s.count}</td>
            <td data-label="Lũy kế so cùng kỳ" className={`num ${tone(s.ytd_growth) ?? ""}`}>{pct(s.ytd_growth)}</td><td data-label="Tăng / giảm" className="num">{s.up} / {s.down}</td>
            <td data-label="Đóng góp lớn nhất">{s.top ? `${s.top}${s.top_share ? ` · ${formatRatio(s.top_share, 0)} phần tăng` : ""}` : "—"}</td>
            <td data-label="Bỏ mã đó" className={`num ${tone(s.ytd_growth_without_top) ?? ""}`}>{pct(s.ytd_growth_without_top)}</td></tr>)}</tbody>
        </table></div>
      </section></TabPart>

      <TabPart block="cash" eager><section className="surface" aria-label="Lợi nhuận và dòng tiền">
        <h2>Lợi nhuận và dòng tiền (lũy kế từ đầu năm)</h2>
        <p className="caption">So lợi nhuận sau thuế với dòng tiền thuần từ hoạt động kinh doanh. “Lãi chưa thành tiền”: có lãi nhưng tiền kinh doanh âm (thường do tồn kho, phải thu tăng). “Tiền vượt xa lợi nhuận”: tiền từ 2 lần lợi nhuận trở lên, có thể do nhận đặt cọc, trả chậm hoặc trích trước chi phí. Nguồn chỉ có tổng các khoản nợ, nên cột cuối là “nợ phải trả ngoài vay” (phải trả, đặt cọc, trích trước, dự phòng) thay đổi từ cuối năm trước: chi tiết xem thuyết minh. Không áp dụng cho ngân hàng, chứng khoán, bảo hiểm. Là dấu hiệu để đọc kỹ, không phải kết luận.</p>
        {flagged.length === 0 ? <p className="muted">Chưa mã nào có dấu hiệu theo ngưỡng trên.</p> : <div className="tablewrap"><table className="fv-table" aria-label="Lợi nhuận và dòng tiền">
          <thead><tr><th>Mã</th><th>Dấu hiệu</th><th className="num">LNST</th><th className="num">Dòng tiền KD</th><th className="num">Tiền / lãi</th><th className="num">Nợ phải trả ngoài vay</th></tr></thead>
          <tbody>{flagged.map((c) => <tr key={c.symbol} data-testid={`ec-${c.symbol}`}><td data-label="Mã"><Link href={`/research/${c.symbol}`}>{c.symbol}</Link></td>
            <td data-label="Dấu hiệu"><span className={`pill ${c.kind === "paper_profit" ? "bad" : "warn"}`}>{c.kind === "paper_profit" ? "Lãi chưa thành tiền" : "Tiền vượt xa lợi nhuận"}</span></td>
            <td data-label="LNST" className="num">{ty(c.npat)}</td><td data-label="Dòng tiền KD" className={`num ${tone(c.cfo) ?? ""}`}>{ty(c.cfo)}</td>
            <td data-label="Tiền / lãi" className="num">{c.ratio ? `${Number(c.ratio).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} lần` : "—"}</td>
            <td data-label="Nợ phải trả ngoài vay" className={`num ${tone(c.other_liabilities_change) ?? ""}`}>{c.other_liabilities_change === null ? "—" : `${Number(c.other_liabilities_change) > 0 ? "+" : ""}${ty(c.other_liabilities_change)}`}</td></tr>)}</tbody>
        </table></div>}
      </section></TabPart>

      <TabPart block="associates"><AssociateSplit /></TabPart>
    </PageTabs>
  );
}
