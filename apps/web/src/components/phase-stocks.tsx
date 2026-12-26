"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio } from "../lib/format";

type Sector = { name: string; share: string; symbols: string[]; beat: number; years: number };
type Phase = { phase: string; gdp: string; cpi: string; share: string; sectors: Sector[] };
type Beta = { defensive: string | null; aggressive: string | null; missing: string[] };
export type PhaseView = { status: "ok" | "no_prices" | "no_stocks"; now: { phase: string; leaning: boolean; period: string } | null; phases: Phase[]; unpriced: string[]; unsorted: string[]; beta: Beta };

const upper = (s: string) => s[0].toUpperCase() + s.slice(1);

export function nowText(v: PhaseView): string {
  const share = v.phases.find((p) => p.phase === v.now?.phase)?.share;
  if (!v.now || share === undefined) return "Chưa xếp được pha hiện tại: xem lý do ở Đồng hồ đầu tư, trang Vĩ mô.";
  return `${upper(v.now.period)} ${v.now.leaning ? "đang nghiêng về" : "ở"} pha ${v.now.phase}: ${formatRatio(share, 1)} cổ phiếu của bạn thuộc ngành bài nêu cho pha này.`;
}

export const recordText = (s: Sector) => (s.years === 0 ? "chưa có năm nào để đối chiếu" : `hơn thị trường ${s.beat}/${s.years} năm`);

export function betaText(b: Beta): string {
  const split = b.defensive === null ? "" : `Theo beta: ${formatRatio(b.defensive, 1)} phòng thủ (dưới 1), ${formatRatio(b.aggressive, 1)} tấn công (trên 1).`;
  return [split, b.missing.length ? `Chưa có beta: ${b.missing.join(", ")}.` : ""].filter(Boolean).join(" ");
}

/** Cổ phiếu của bạn theo pha kinh tế (26/12/2026): how much of the stocks held sits in the sectors the lesson names for each phase. */
export function PhaseStocks() {
  const [view, setView] = useState<PhaseView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<PhaseView>("phase-stocks").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  return (
    <section className="surface" aria-label="Cổ phiếu của bạn theo pha kinh tế">
      <h2>Cổ phiếu của bạn theo pha kinh tế</h2>
      <p className="caption">Cổ phiếu đang nắm thuộc các ngành mà bài học nêu cho từng pha của Đồng hồ đầu tư (trang Vĩ mô), và các ngành đó đã thật sự hơn thị trường mấy năm khi ở pha đó.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view?.status === "no_stocks" && <p className="muted">Chưa có cổ phiếu nào trong sổ.</p>}
      {view?.status === "no_prices" && <p className="notice">Chưa có giá của mã nào đang nắm nên chưa tính được tỷ trọng.</p>}
      {view?.status === "ok" && <>
        <p data-testid="ps-now"><strong>{nowText(view)}</strong></p>
        <table className="fv-table" aria-label="Tỷ trọng cổ phiếu theo pha kinh tế">
          <thead><tr><th>Pha</th><th className="num">Tỷ trọng</th><th>Ngành bài nêu mà bạn đang nắm</th></tr></thead>
          <tbody>{view.phases.map((p) => <tr key={p.phase}><td data-label="Pha">{upper(p.phase)}{view.now?.phase === p.phase && <> <span className="pill">{view.now.leaning ? "Đang nghiêng" : "Hiện tại"}</span></>}
              <div className="caption">GDP {p.gdp}, lạm phát {p.cpi}</div></td>
            <td data-label="Tỷ trọng" className="num">{formatRatio(p.share, 1)}</td>
            <td data-label="Ngành">{p.sectors.length === 0 ? <span className="muted">không có mã nào</span> : <ul className="bm-list">{p.sectors.map((s) => <li key={s.name}>{s.name} {formatRatio(s.share, 1)} ({s.symbols.join(", ")}): {recordText(s)}</li>)}</ul>}</td></tr>)}</tbody>
        </table>
        {(view.beta.defensive !== null || view.beta.missing.length > 0) && <p data-testid="ps-beta">{betaText(view.beta)}</p>}
        {view.unsorted.length > 0 && <p className="notice">Chưa biết ngành: {view.unsorted.join(", ")} (vẫn tính trong tổng).</p>}
        {view.unpriced.length > 0 && <p className="notice">Chưa có giá nên chưa tính: {view.unpriced.join(", ")}.</p>}
        <p className="caption">Một ngành có thể thuộc nhiều pha nên các tỷ trọng không cộng thành 100%. Bảng ngành theo bài MAI buổi 5; tài liệu Wealth Intelligence buổi 3 xếp cổ phiếu phòng thủ (điện, nước, dược,
          tiêu dùng thiết yếu) vào pha suy thoái thay vì đình lạm. Số năm đối chiếu còn ít. So sánh, không phải khuyến nghị mua bán.</p>
      </>}
    </section>
  );
}
