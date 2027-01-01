"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio, formatVnd } from "../lib/format";
import { EventTable, type Ev } from "./events-view";
import { MethodList, VERDICT, type Row } from "./fair-value-view";
import { SOURCE } from "./insights-view";
import { MultipleCharts } from "./multiple-chart";
import { QualityList, qualitySummary } from "./report-quality";
import { BankFigures } from "./bank-figures";
import { ForwardValuation } from "./forward-valuation";
import { DividendHistory } from "./dividend-history";
import { CapmTicker } from "./capm";
import { CompanyPeople } from "./company-people";
import { FundsHoldingStock } from "./funds-view";
import { InsiderDeals } from "./insider-deals";
import { FinancialTables } from "./financial-tables";
import { FixedAssetNotes } from "./fixed-asset-notes";
import { EarlyLights } from "./early-lights";
import { PeerCompare } from "./peer-compare";
import { AnnualPlans } from "./annual-plans";
import { OperatingFigures } from "./operating-figures";
import { BalanceWatch } from "./balance-watch";
import { IndirectNotes } from "./indirect-notes";
import { SegmentNote } from "./segment-note";
import { BalanceSummary } from "./balance-summary";
import { CommitmentBook } from "./commitment-book";
import { RelatedReceivables } from "./related-receivables";
import { EsopBook } from "./esop-book";
import { FiveForces } from "./five-forces";
import { DocAsk } from "./doc-ask";
import { ReportReaction } from "./report-reaction";
import { ProfitBridge } from "./profit-bridge";
import { ThesisModel } from "./thesis-model";
import { PropertyProjects } from "./property-projects";
import { sharesNote, sharesProof, type SharesBasis, type SharesDocument, type SharesIssue } from "../lib/shares";
import { DeepLine } from "./deep-stocks";
import { StockTabs, TabPart } from "./stock-tabs";

type Facts = { price: string | null; price_date: string | null; change_pct: string | null; high_52w: string | null; low_52w: string | null;
  shares: number | null; shares_basis?: SharesBasis | null; shares_document?: SharesDocument | null; shares_issue?: SharesIssue | null; market_cap: string | null; avg_volume: number | null; avg_volume_sessions: number };
type Claim = { effect: "benefit" | "harm"; reason: string; quote: string; page: number; source: string; url: string };
type Sector = { sector: string; benefit: number; harm: number; mixed: boolean; claims: Claim[] };
export type Profile = { symbol: string; sector: string | null; watched: boolean; held: boolean; facts: Facts; valuation: Row | null;
  events: { upcoming: Ev[]; past: Ev[]; undated: Ev[]; insider: Ev[] }; insights: { sector: Sector | null; window_days: number } };

const day = (iso: string) => iso.split("-").reverse().join("/");
const count = (n: number) => n.toLocaleString("vi-VN");
/** Đồng as a decimal string → tỷ đồng, on the string itself. */
const billions = (v: string) => `${formatDecimal(v.length > 9 ? `${v.slice(0, -9)}.${v.slice(-9)}` : `0.${v.padStart(9, "0")}`, 0)} tỷ`;

function Fact({ label, children, note }: { label: string; children: React.ReactNode; note?: string }) {
  return <div><span className="kpi-label">{label}</span><strong>{children}</strong>{note && <span className="caption">{note}</span>}</div>;
}

/** Quick facts, reference valuation, events and sector insights of one ticker, from data the other pages already keep. */
export function StockProfile({ symbol, after }: { symbol: string; after?: React.ReactNode }) {
  const [p, setP] = useState<Profile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [insider, setInsider] = useState(false);
  useEffect(() => {
    api<Profile>(`stock/${encodeURIComponent(symbol)}`).then(setP, (e) => setError(e instanceof ApiError ? e.failure.message : "Không tải được hồ sơ."));
  }, [symbol]);
  if (error) return <><p className="errors" role="alert">{error}</p>{after}</>;
  if (!p) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  const f = p.facts, v = p.valuation, s = p.insights.sector, proof = sharesProof(f.shares_document, f.shares_issue);
  return (
    <>
      <section className="surface" aria-label="Thông tin nhanh">
        <div className="kpi-row">
          <Fact label="Giá" note={f.price_date ? `phiên ${day(f.price_date)}` : undefined}>{formatVnd(f.price)}</Fact>
          <Fact label="Thay đổi phiên">{f.change_pct ? <span className={!/[1-9]/.test(f.change_pct) ? "" : f.change_pct.startsWith("-") ? "negative" : "positive"}>
            {f.change_pct.startsWith("-") || !/[1-9]/.test(f.change_pct) ? "" : "+"}{formatRatio(f.change_pct, 2)}</span> : "—"}</Fact>
          <Fact label="Cao / thấp 52 tuần" note="giá đóng cửa đã điều chỉnh">
            {f.high_52w && f.low_52w ? `${formatVnd(f.high_52w, { unit: false })} / ${formatVnd(f.low_52w, { unit: false })}` : "—"}</Fact>
          <Fact label="Vốn hoá" note={f.shares_basis === "eps" || !f.shares_basis ? "giá × số cổ phiếu ước tính" : "giá × số cổ phiếu lưu hành"}>{f.market_cap ? billions(f.market_cap) : "—"}</Fact>
          <Fact label="Số cổ phiếu" note={sharesNote(f.shares_basis)}>{f.shares ? count(f.shares) : "—"}</Fact>
          <Fact label={`KLGD TB ${f.avg_volume_sessions || 20} phiên`}>{f.avg_volume !== null ? count(f.avg_volume) : "—"}</Fact>
        </div>
        <DeepLine symbol={p.symbol} />
        {proof && <p className="caption" data-testid="shares-proof">Căn cứ số cổ phiếu: {proof.href
          ? <a href={proof.href} target="_blank" rel="noreferrer">{proof.text}</a> : proof.text}{proof.how && ` (${proof.how})`}</p>}
      </section>
      <StockTabs symbol={p.symbol}>
        {p.watched && <TabPart block="thesis-nav"><nav className="sp-thesis" aria-label="Luận điểm của mã">
        <Link className="btn" href={`/thesis/${p.symbol}`}>Trang luận điểm 1 trang để in</Link>
        <a className="btn" href="#kich-ban-chi-bao">Kịch bản, chỉ báo, 6 câu hỏi</a></nav></TabPart>}
        <TabPart block="reference-valuation"><section className="surface" aria-label="Định giá tham khảo">
        <h2>Định giá tham khảo</h2>
        {!p.watched ? <p className="muted">Chỉ định giá các mã trong danh sách theo dõi (data\market-symbols.txt).</p> : !v ? <p className="muted">Chưa có định giá.</p> : <>
          <p><span className={`pill ${VERDICT[v.verdict].tone}`}>{VERDICT[v.verdict].label}</span>{" "}
            {v.fair ? <>Giá hợp lý {formatVnd(v.fair)} ({formatVnd(v.low, { unit: false })} – {formatVnd(v.high, { unit: false })})
              {v.gap && <>, giá hiện tại {v.gap.startsWith("-") ? "thấp hơn" : "cao hơn"} {formatRatio(v.gap.replace("-", ""), 1)}</>}</> : v.reason}
            {v.latest_quarter && <span className="caption"> · số liệu {v.latest_quarter}</span>}</p>
          <MethodList row={v} />
          {v.quality && <p data-testid="quality-summary"><strong>Chất lượng báo cáo:</strong> {qualitySummary(v.quality)}
            {" "}<a href="#rui-ro">Xem ở tab Thuyết minh & rủi ro</a></p>}
          <p className="caption"><Link href="/fair-value">So sánh với các mã khác ở Định giá</Link></p>
        </>}
      </section></TabPart>
        {p.watched && v && <TabPart block="quality"><section className="surface" aria-label="Chất lượng báo cáo">
          <h2>Chất lượng báo cáo</h2>
          <QualityList symbol={p.symbol} q={v.quality} heading={false} />
          {!v.quality && <p className="muted">Chưa có kết quả chất lượng báo cáo cho mã này.</p>}
        </section></TabPart>}
        {p.watched && v && <TabPart block="capital"><section className="surface" aria-label="Chi phí vốn và bội số">
          <h2>Chi phí vốn và bội số</h2>
          <CapmTicker symbol={p.symbol} />
          <MultipleCharts symbol={p.symbol} />
        </section></TabPart>}
        {p.watched && <TabPart block="tables"><section className="surface" aria-label="Bảng số tài chính">
        <h2>Bảng số tài chính</h2>
        <AnnualPlans symbol={p.symbol} />
        <FinancialTables symbol={p.symbol} />
      </section></TabPart>}
        {p.watched && <TabPart block="fixed-assets"><FixedAssetNotes symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="balance-summary"><BalanceSummary symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="balance-watch"><BalanceWatch symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="related-receivables"><RelatedReceivables symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="esop"><EsopBook symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="five-forces"><FiveForces symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="segments"><SegmentNote symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="indirect-notes"><IndirectNotes symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="commitments"><CommitmentBook symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="doc-ask"><DocAsk symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="projects"><PropertyProjects symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="thesis-model"><ThesisModel symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="profit-bridge"><ProfitBridge symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="report-reaction"><ReportReaction symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="early-lights"><section className="surface" aria-label="Bảng đèn chỉ báo sớm">
        <h2>Bảng đèn chỉ báo sớm</h2>
        <EarlyLights symbol={p.symbol} />
      </section></TabPart>}
        {p.watched && <TabPart block="peers"><section className="surface" id="so-sanh-cung-nganh" aria-label="So sánh cùng ngành">
        <h2>So sánh cùng ngành{p.sector ? `: ${p.sector}` : ""}</h2>
        <PeerCompare symbol={p.symbol} />
      </section></TabPart>}
        {p.watched && <TabPart block="operating"><section className="surface" aria-label="Số liệu vận hành">
        <h2>Số liệu vận hành</h2>
        <OperatingFigures symbol={p.symbol} />
      </section></TabPart>}
        {p.watched && <TabPart block="forward-valuation"><ForwardValuation symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="bank"><BankFigures symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="dividends"><DividendHistory symbol={p.symbol} /></TabPart>}
        {p.watched && <TabPart block="people"><CompanyPeople symbol={p.symbol} /></TabPart>}
        <TabPart block="funds"><FundsHoldingStock symbol={p.symbol} /></TabPart>
        {p.watched && <TabPart block="insider"><InsiderDeals symbol={p.symbol} /></TabPart>}
        <TabPart block="events"><section className="surface" aria-label="Sự kiện">
        <h2>Sự kiện</h2>
        <h3>Sắp tới</h3><EventTable label={`Sự kiện sắp tới của ${p.symbol}`} rows={p.events.upcoming} symbol={false} />
        <h3>12 tháng qua</h3><EventTable label={`Sự kiện đã qua của ${p.symbol}`} rows={p.events.past} symbol={false} />
        {p.events.undated.length > 0 && <><h3>Chưa có ngày</h3><EventTable label={`Sự kiện chưa có ngày của ${p.symbol}`} rows={p.events.undated} symbol={false} /></>}
        {p.events.insider.length > 0 && <>
          <button className="btn" aria-expanded={insider} onClick={() => setInsider(!insider)}>
            {insider ? "Ẩn" : "Xem"} giao dịch nội bộ 90 ngày qua ({p.events.insider.length})</button>
          {insider && <EventTable label={`Giao dịch nội bộ của ${p.symbol}`} rows={p.events.insider} symbol={false} />}</>}
      </section></TabPart>
        <TabPart block="sector-views"><section className="surface" aria-label="Nhận định về ngành">
        <h2>Nhận định về ngành{p.sector ? `: ${p.sector}` : ""}</h2>
        {!s ? <p className="muted">Không có báo cáo nào trong {p.insights.window_days} ngày qua nói về ngành này.</p> : <>
          <p>{s.benefit} nhận định hưởng lợi, {s.harm} nhận định bất lợi trong {p.insights.window_days} ngày qua
            {s.mixed && <> <span className="pill warn">Các nguồn khác ý</span></>}.</p>
          <ul>{s.claims.map((c, i) => (
            <li key={i} className="ins-claim"><span className={`pill ${c.effect === "benefit" ? "good" : "bad"}`}>{c.effect === "benefit" ? "Hưởng lợi" : "Bất lợi"}</span>
              {" "}{c.reason} <span className="caption">— <a href={c.url} target="_blank" rel="noreferrer">{SOURCE[c.source] ?? c.source}, tr. {c.page}</a> «{c.quote}»</span></li>))}
          </ul>
          <p className="caption"><Link href="/insights">Xem toàn bộ ở Nhận định</Link></p>
        </>}
      </section></TabPart>
        {after}
      </StockTabs>
    </>
  );
}
