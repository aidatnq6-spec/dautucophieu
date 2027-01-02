"use client";
import Link from "next/link";
import { GoalScorecard } from "./goal-scorecard";
import { useCallback, useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd } from "../lib/format";
import { DecisionSummary, type Decision, type Item } from "./decision-summary";
import { HoldingsTable, type HoldingRow } from "./holdings-table";
import { NOTE_TEXT } from "./labels";
import { QuickNumbers, WorthALook, day, type Glance } from "./overview-glance";

type Overview = { provenance: string; as_of: string; setup: { profile: boolean; risk: boolean; universe_version: number; universe_status: string | null };
  decision: Decision; items: Item[]; holdings: HoldingRow[]; quality_notes: string[];
  capital: { investable_capital: string | null; status: string } | null; ledger: { cash: string; realized_gain: string } };

export function OverviewView() {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [budget, setBudget] = useState<string | null>(null);
  const [glance, setGlance] = useState<Glance | null>(null);
  const [glanceError, setGlanceError] = useState<string | null>(null);
  useEffect(() => { api<Overview>("overview").then(setData, (e) => setError(e instanceof ApiError ? e.failure.message : "Không tải được tổng quan.")); }, []);
  // Once total financial assets are entered, the rest of the app measures on the stock budget; say the same here.
  // Said when it fails: both blocks used to vanish without a word when the answer took over 15 seconds (owner, 02/01/2027).
  const loadGlance = useCallback(() => api<Glance>("glance").then(setGlance, (e) => setGlanceError(e instanceof ApiError ? e.failure.message : "Có lỗi xảy ra.")), []);
  useEffect(() => { void loadGlance(); }, [loadGlance]);
  useEffect(() => { api<{ budget: { status: string; budget?: string } }>("equity-budget").then((v) => setBudget(v.budget.status === "ok" ? v.budget.budget ?? null : null), () => setBudget(null)); }, []);
  const head = <div className="pagehead"><h1>Tổng quan</h1>
    <p className="muted">{glance?.session_date ? `Phiên ${day(glance.session_date)}` : "Kết luận trước, danh mục ngay bên dưới."}</p></div>;
  if (error) return <>{head}<p className="errors" role="alert">{error}</p></>;
  if (!data) return <>{head}<p className="muted fx-loading" role="status">Đang tải…</p></>;
  return (
    <>
      {head}
      {data.provenance === "synthetic" && <p className="notice"><strong>Dữ liệu thị trường tổng hợp</strong> để kiểm thử: không phải giá hay khuyến nghị thật.</p>}
      {data.provenance === "none" && <p className="notice">Chưa kết nối nguồn dữ liệu thị trường được phép dùng: chưa có giá và khuyến nghị thật.</p>}
      {(!data.setup.profile || !data.setup.risk) && <p className="notice">Chưa hoàn tất hồ sơ và khảo sát. <Link href="/onboarding">Thiết lập ngay</Link></p>}
      {data.setup.universe_status !== "complete" && <p className="caption">Danh sách 50 mã nghiên cứu chưa được duyệt đầy đủ (phiên bản {data.setup.universe_version}).</p>}
      {!glance && (glanceError
        ? <div className="errors" role="alert">Chưa tải được Số liệu nhanh và Cần để ý: {glanceError} Nếu máy vừa khởi động, chờ khoảng một phút rồi thử lại.{" "}
          <button type="button" className="btn" onClick={() => { setGlanceError(null); void loadGlance(); }}>Thử lại</button></div>
        : <p className="muted fx-loading" role="status">Đang tải Số liệu nhanh và Cần để ý…</p>)}
      {glance && <QuickNumbers g={glance} />}
      {glance && <WorthALook g={glance} />}
      <GoalScorecard />
      <DecisionSummary decision={data.decision} items={data.items} />
      <section className="surface">
        <div className="row"><h2>Cổ phiếu đang nắm giữ</h2><Link href="/portfolio#giao-dich">Sổ giao dịch</Link></div>
        <p className="caption">{budget !== null ? `Vốn dành cho cổ phiếu: ${formatVnd(budget)}` : `Vốn có thể đầu tư: ${formatVnd(data.capital?.investable_capital ?? null)}`}
          {" "}· Tiền trong sổ: {formatVnd(data.ledger.cash)}</p>
        <HoldingsTable rows={data.holdings} />
        {data.quality_notes.map((n) => <p key={n} className="caption">{NOTE_TEXT(n)}</p>)}
      </section>
    </>
  );
}
