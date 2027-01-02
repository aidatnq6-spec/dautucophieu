"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Download, Pencil, Plus, Undo2, XCircle } from "lucide-react";
import { ApiError, api, requestId, type ApiFailure } from "../lib/api";
import { formatVnd, formatDay } from "../lib/format";
import { FormErrors } from "./form-errors";
import { HoldingsView, type Holding } from "./holdings-view";
import { LEDGER_ERRORS, TYPE_LABEL, TransactionForm, type LedgerEvent } from "./transaction-form";
import { ConcentrationView } from "./concentration-view";
import { PortfolioLinks } from "./portfolio-links";
import { FallWatch } from "./fall-watch";
import { StockTurns } from "./stock-turns";
import { DrawdownView } from "./drawdown-view";
import { GivebackView } from "./giveback-view";
import { BasketsView } from "./baskets-view";
import { StressView } from "./stress-view";
import { ReturnHurdle } from "./return-hurdle";
import { PerformanceView } from "./performance-view";
import { AssetMapView, MonthBridgeView } from "./asset-views";
import { BuyPlan } from "./buy-plan";
import { DailyCalendar } from "./daily-calendar";
import { HeldCharts } from "./held-charts";
import { ThesisView } from "./thesis-view";
import { TcbsImport } from "./tcbs-import";
import { TradeBehaviour } from "./trade-behaviour";
import { download, filterLedger, spreadsheet, type LedgerFilter } from "./journal-tools";
import { CorporateView } from "./corporate-view";
import { PageTabs, TabPart } from "./page-tabs";
import { PORTFOLIO_TABS } from "../lib/portfolio-tabs";

type LedgerView = { version: number; events: LedgerEvent[]; original_events: LedgerEvent[]; audit: { amendment_id: string; action: string; target_event_id: string }[];
  state: { cash: string; realized_gain: string; dividend_income: string; dividend_receivable: string; net_contributions: string; positions: Holding[];
    realized_before_start_unknown: boolean }; stale: boolean };

function Signed({ value }: { value: string }) {
  const negative = value.startsWith("-");
  return <span className={negative ? "negative" : value === "0" ? "" : "positive"}>{negative ? "Lỗ " : value === "0" ? "" : "Lãi "}{formatVnd(value)}</span>;
}

const exists = (p: Promise<unknown>) => p.then(() => true, (e) => (e instanceof ApiError && e.failure.status === 404 ? false : Promise.reject(e)));
function fetchPortfolio() {
  return Promise.all([api<LedgerView>("ledger"), Promise.all([exists(api("profile")), exists(api("risk"))]).then(([profile, risk]) => ({ profile, risk }))]);
}

export function PortfolioView() {
  const [ledger, setLedger] = useState<LedgerView | null>(null);
  const [personal, setPersonal] = useState<{ profile: boolean; risk: boolean } | null>(null);
  const [editing, setEditing] = useState<LedgerEvent | null>(null);
  const [adding, setAdding] = useState(false);
  const [inHoldings, setInHoldings] = useState(false);  // one transaction form at a time: the holdings table's or the ledger's
  const [reloading, setReloading] = useState(false);  // after a save: the next one waits for the new ledger version, or it is refused (409)
  const [failure, setFailure] = useState<ApiFailure | null>(null);
  const [filter, setFilter] = useState<LedgerFilter>({ symbol: "", type: "", from: "", to: "" });

  const load = useCallback(() => fetchPortfolio().then(([l, p]) => { setLedger(l); setPersonal(p); },
    (e) => { if (e instanceof ApiError) setFailure(e.failure); }), []);
  useEffect(() => { void load(); }, [load]);

  const amendIds = useRef(new Map<string, string>());  // kept until saved: pressing again sends the same amendment
  async function amend(action: "cancel" | "restore", target: string) {
    if (!ledger) return;
    const label = action === "cancel" ? "Hủy giao dịch này? Có thể khôi phục sau." : "Khôi phục giao dịch đã hủy?";
    if (!window.confirm(label)) return;
    const key = `${action} ${target}`, id = amendIds.current.get(key) ?? `am-${requestId().slice(0, 20)}`;
    amendIds.current.set(key, id);
    try {
      await api("ledger/amendments", { method: "POST", body: { amendment: { amendment_id: id, action, target_event_id: target,
        reason: action === "cancel" ? "Chủ sở hữu hủy" : "Chủ sở hữu khôi phục" }, expected_version: ledger.version, request_id: requestId() } });
      amendIds.current.delete(key);
      await load();
    } catch (e) { if (e instanceof ApiError) setFailure({ ...e.failure, message: LEDGER_ERRORS[e.failure.code] ?? e.failure.message }); }
  }

  if (!ledger) return <><FormErrors failure={failure} /><p className="muted fx-loading" role="status">Đang tải sổ…</p></>;
  const active = new Set(ledger.events.map((e) => e.event_id));
  const cancelled = ledger.original_events.filter((e) => !active.has(e.event_id));
  const shownEvents = filterLedger(ledger.events, filter);
  const shownCancelled = filterLedger(cancelled, filter);
  const types = [...new Set(ledger.events.map((e) => e.type))];
  const setField = (key: keyof LedgerFilter) => (e: { target: { value: string } }) => setFilter((f) => ({ ...f, [key]: e.target.value }));
  const excelRow = (e: LedgerEvent, status: string) => [e.effective_at.slice(0, 10), TYPE_LABEL[e.type] ?? e.type, e.security_id ?? "", e.quantity ?? null, e.price !== undefined ? Number(e.price) : e.amount !== undefined ? Number(e.amount) : null,
    e.fee !== undefined ? Number(e.fee) : null, e.tax !== undefined ? Number(e.tax) : null, status];
  const s = ledger.state;
  const saved = () => { setAdding(false); setEditing(null); setReloading(true); void load().finally(() => setReloading(false)); };

  return (
    <>
      <p className="mr-link"><Link href="/monthly">Bản tổng kết tháng để in</Link></p>
      <FormErrors failure={failure} />
      {ledger.stale && <p className="notice">Đang xem bản sao cũ vì chưa kết nối được kho dữ liệu; không thể ghi giao dịch.</p>}
      {personal && (!personal.profile || !personal.risk) && (
        <p className="notice" data-testid="personalization-locked">
          Chưa đủ hồ sơ tài chính và khảo sát rủi ro, nên chưa mở phân bổ và khuyến nghị cá nhân hóa. <Link href="/onboarding">Hoàn tất thiết lập</Link>
        </p>
      )}
      <PageTabs set={PORTFOLIO_TABS} name="portfolio-tab" label="Các phần của Danh mục & Giao dịch" keep>
      <TabPart block="summary"><section className="surface">
        <div className="row"><h2>Tóm tắt sổ</h2><span className="caption">Phiên bản sổ {ledger.version}</span></div>
        <div className="formgrid">
          <div><div className="caption">Tiền trong sổ</div><strong data-testid="cash">{formatVnd(s.cash)}</strong></div>
          <div><div className="caption">Lãi/lỗ đã thực hiện</div><strong data-testid="realized"><Signed value={s.realized_gain} /></strong>
            {s.realized_before_start_unknown && <div className="caption">Chưa gồm lãi/lỗ trước ngày bắt đầu theo dõi</div>}</div>
          <div><div className="caption">Thu nhập cổ tức ròng</div><strong>{formatVnd(s.dividend_income)}</strong></div>
          <div><div className="caption">Cổ tức chờ nhận</div><strong>{formatVnd(s.dividend_receivable)}</strong></div>
          <div><div className="caption">Nộp ròng (không phải lợi nhuận)</div><strong>{formatVnd(s.net_contributions)}</strong></div>
        </div>
        <p className="caption">Lãi/lỗ chưa thực hiện cần giá thị trường đã xác minh; chưa có giá thì không tính bằng 0.</p>
      </section></TabPart>

      <TabPart block="concentration"><ConcentrationView /></TabPart>
      <TabPart block="links"><PortfolioLinks key={`links-${ledger.version}`} /></TabPart>
      <TabPart block="fall-watch"><FallWatch key={`fall-${ledger.version}`} /></TabPart>
      <TabPart block="stock-turns"><StockTurns key={`turns-${ledger.version}`} /></TabPart>
      <TabPart block="performance"><PerformanceView /></TabPart>
      <TabPart block="return-hurdle"><ReturnHurdle ledgerVersion={ledger.version} /></TabPart>
      <TabPart block="daily-calendar"><DailyCalendar /></TabPart>
      <TabPart block="held-charts"><HeldCharts /></TabPart>
      <TabPart block="month-bridge"><MonthBridgeView /></TabPart>
      <TabPart block="asset-map"><AssetMapView /></TabPart>
      <TabPart block="buy-plan"><BuyPlan /></TabPart>
      <TabPart block="drawdown"><DrawdownView /></TabPart>
      <TabPart block="giveback"><GivebackView /></TabPart>
      <TabPart block="baskets"><BasketsView /></TabPart>
      <TabPart block="stress"><StressView ledgerVersion={ledger.version} /></TabPart>

      <TabPart block="holdings"><HoldingsView positions={s.positions} events={ledger.events} version={ledger.version} stale={ledger.stale || reloading} open={inHoldings}
        onOpen={() => { setAdding(false); setEditing(null); setInHoldings(true); }} onSaved={saved} onCancelLine={(id) => void amend("cancel", id)} /></TabPart>

      <TabPart block="theses"><ThesisView /></TabPart>
      <TabPart block="corporate"><CorporateView ledgerVersion={ledger.version} events={ledger.events} onSaved={() => void load()} /></TabPart>

      <TabPart block="ledger"><section className="surface">
        <div className="row"><h2>Sổ giao dịch</h2>
          {!adding && !editing && <button className="btn primary" onClick={() => { setInHoldings(false); setAdding(true); }} disabled={ledger.stale || reloading}><Plus size={16} aria-hidden="true" />Ghi nhận giao dịch</button>}</div>
        {(adding || editing) && <div className="surface"><TransactionForm key={editing?.event_id ?? "new"} ledgerVersion={ledger.version} events={ledger.events}
          editing={editing} onSaved={saved} onCancel={() => { setAdding(false); setEditing(null); }} /></div>}
        <TcbsImport onDone={() => void load()} />
        <TradeBehaviour />
        <div className="formgrid" aria-label="Tra cứu giao dịch">
          <label className="field">Tìm mã<input value={filter.symbol} maxLength={12} onChange={setField("symbol")} /></label>
          <label className="field">Loại<select value={filter.type} onChange={setField("type")}><option value="">Tất cả</option>
            {types.map((t) => <option key={t} value={t}>{TYPE_LABEL[t] ?? t}</option>)}</select></label>
          <label className="field">Từ ngày<input type="date" value={filter.from} onChange={setField("from")} /></label>
          <label className="field">Đến ngày<input type="date" value={filter.to} onChange={setField("to")} /></label>
        </div>
        <div className="actions"><span className="caption" role="status">{shownEvents.length}/{ledger.events.length} giao dịch</span>
          <button type="button" className="btn" disabled={shownEvents.length + shownCancelled.length === 0} onClick={() => download(spreadsheet("SoGiaoDich", ["Ngày", "Loại", "Mã", "Số lượng", "Giá / số tiền", "Phí", "Thuế", "Trạng thái"],
            [...shownEvents.map((e) => excelRow(e, "Hiệu lực")), ...shownCancelled.map((e) => excelRow(e, "Đã hủy"))]), "so-giao-dich.xls")}><Download size={16} aria-hidden="true" />Xuất Excel</button></div>
        <div className="tablewrap"><table aria-label="Giao dịch">
          <thead><tr><th>Ngày</th><th className="num">Thứ tự</th><th>Loại</th><th>Mã</th><th className="num">Số lượng</th><th className="num">Giá / số tiền</th><th className="num">Phí / thuế</th><th>Thao tác</th></tr></thead>
          <tbody>
            {shownEvents.map((e) => (
              <tr key={e.event_id}>
                <td>{formatDay(e.effective_at)}</td><td className="num">{e.sequence}</td><td>{TYPE_LABEL[e.type] ?? e.type}</td><td>{e.security_id ?? ""}</td>
                <td className="num">{e.quantity?.toLocaleString("vi-VN") ?? ""}</td><td className="num">{formatVnd(e.price ?? e.amount ?? null)}</td>
                <td className="num">{e.fee !== undefined ? `${formatVnd(e.fee, { unit: false })} / ${formatVnd(e.tax ?? "0", { unit: false })}` : ""}</td>
                <td>{["buy", "sell", "deposit", "withdrawal"].includes(e.type) && <>
                  <button className="btn text" disabled={reloading} onClick={() => { setInHoldings(false); setAdding(false); setEditing(e); }} aria-label={`Sửa giao dịch ${e.event_id}`}><Pencil size={15} aria-hidden="true" />Sửa</button>{" "}
                  <button className="btn text" onClick={() => void amend("cancel", e.event_id)} aria-label={`Hủy giao dịch ${e.event_id}`}><XCircle size={15} aria-hidden="true" />Hủy</button></>}</td>
              </tr>
            ))}
            {shownCancelled.map((e) => (
              <tr key={e.event_id} className="muted">
                <td>{formatDay(e.effective_at)}</td><td className="num">{e.sequence}</td><td>{TYPE_LABEL[e.type] ?? e.type} (đã hủy)</td><td>{e.security_id ?? ""}</td><td /><td /><td />
                <td><button className="btn text" onClick={() => void amend("restore", e.event_id)}><Undo2 size={15} aria-hidden="true" />Khôi phục</button></td>
              </tr>
            ))}
          </tbody>
        </table></div>
        {ledger.audit.length > 0 && <p className="caption">{ledger.audit.length} lần sửa/hủy/khôi phục được lưu vết.</p>}
      </section></TabPart>
      </PageTabs>
    </>
  );
}
