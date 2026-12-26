"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio, formatVnd } from "../lib/format";

type Tier = { tier: number; total: string; share: string | null; parts: { id: string; amount: string }[] };
export type TiersView = { status: "ok"; tiers: Tier[]; total: string; home: string; above: string; below: string; inverted: boolean | null; reason: string | null; missing: string[];
  vn30_date: string | null; bonds_whole: boolean };
type View = TiersView | { status: "no_tower" };

const TIER: Record<number, string> = { 5: "Rủi ro", 4: "Tăng trưởng", 3: "Mang lại thu nhập", 2: "Bảo vệ" };
const PART: Record<string, string> = { home: "nhà để ở", reserve: "quỹ dự phòng", gold: "vàng", insurance: "bảo hiểm nhân thọ", cash: "tiền", deposit: "tiền gửi", bond: "trái phiếu và quỹ trái phiếu", rental: "bất động sản cho thuê",
  rent_share: "góp vốn cho thuê", vn30: "cổ phiếu VN30", equity_fund: "quỹ cổ phiếu, quỹ cân bằng", land: "bất động sản đầu tư", other_stocks: "cổ phiếu ngoài VN30", crypto: "tiền số", ventures: "góp vốn, nghỉ dưỡng và đầu tư riêng khác" };
const REASON: Record<string, string> = { no_property_book: "chưa lưu sổ nhà đất và khoản vay (không có khoản nào thì chỉ cần lưu ngưỡng trả nợ của sổ đó)", no_vn30: "chưa có danh sách VN30 để xếp cổ phiếu", empty: "chưa có tài sản nào ngoài nhà để ở" };

export function verdictText(v: TiersView): string {
  if (v.inverted === null) return `Chưa kết luận được: ${v.reason === "missing" ? `chưa có giá trị hoặc chưa biết xếp tầng nào cho ${v.missing.join(", ")}` : REASON[v.reason ?? ""] ?? "thiếu số liệu"}.`;
  return v.inverted ? `Tháp đang lộn ngược: tầng 4 và 5 (${formatVnd(v.above)}) nặng hơn tầng 2 và 3 (${formatVnd(v.below)}), không tính nhà để ở.`
    : `Tháp đứng vững: tầng 2 và 3 (${formatVnd(v.below)}) không nhẹ hơn tầng 4 và 5 (${formatVnd(v.above)}), không tính nhà để ở.`;
}

/** Each tier's bar in percent of the widest one; the home lived in is left out, as in the verdict. */
export function barWidths(v: TiersView): Record<number, number> {
  const size = (t: Tier) => Number(t.total) - Number(t.parts.find((p) => p.id === "home")?.amount ?? 0);
  const top = Math.max(...v.tiers.map(size), 0);
  return Object.fromEntries(v.tiers.map((t) => [t.tier, top ? Math.round((size(t) / top) * 100) : 0]));
}

/** Tháp 5 tầng (26/12/2026): all that is owned on the lesson's tiers, and whether the tower stands on its head. */
export function AssetTiers({ refresh }: { refresh?: string } = {}) {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("asset-tiers").then((v) => { if (live) { setView(v); setMessage(null); } }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [refresh]);
  const v = view?.status === "ok" ? view : null;
  const widths = v ? barWidths(v) : {};
  return (
    <section className="surface" aria-label="Tháp 5 tầng">
      <h2>Tháp 5 tầng</h2>
      <p className="caption">Toàn bộ tài sản, kể cả nhà đất và bảo hiểm, xếp theo tài liệu Wealth Intelligence buổi 2. Khung mục tiêu ở Tháp tài sản không đổi.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view?.status === "no_tower" && <p className="notice">Chưa có Tháp tài sản theo từng lớp: nhập Sổ tài sản hoặc các lớp ở Tháp tài sản, và làm khảo sát rủi ro.</p>}
      {v && <>
        <p className={v.inverted ? "notice" : undefined} data-testid="at-verdict"><strong>{verdictText(v)}</strong></p>
        <table className="fv-table" aria-label="Tài sản theo 5 tầng">
          <thead><tr><th>Tầng</th><th className="num">Giá trị</th><th className="num">Tỷ trọng</th><th>Độ rộng (không tính nhà để ở)</th><th>Gồm</th></tr></thead>
          <tbody>
            {v.tiers.map((t) => <tr key={t.tier}><td data-label="Tầng">{t.tier}. {TIER[t.tier]}</td><td data-label="Giá trị" className="num">{formatVnd(t.total)}</td><td data-label="Tỷ trọng" className="num">{formatRatio(t.share, 1)}</td>
              <td data-label="Độ rộng"><div className="at-bar" aria-hidden="true"><span className={t.tier > 3 ? "at-top" : undefined} style={{ width: `${widths[t.tier]}%` }} /></div></td>
              <td data-label="Gồm" className="wrap">{t.parts.length ? t.parts.map((p) => `${PART[p.id] ?? p.id} ${formatVnd(p.amount)}`).join("; ") : "chưa có"}</td></tr>)}
            <tr><td data-label="Tầng">1. Vô hình</td><td data-label="Giá trị" className="num">—</td><td data-label="Tỷ trọng" className="num">—</td><td data-label="Độ rộng">—</td><td data-label="Gồm" className="wrap">năng lực, quan hệ, uy tín cá nhân: không tính bằng tiền; tiền học ghi ở Tài sản vô hình bên dưới</td></tr>
          </tbody>
        </table>
        {v.reason !== "missing" && v.missing.length > 0 && <p className="notice">Chưa xếp vì thiếu giá trị hoặc chưa biết loại quỹ: {v.missing.join(", ")}.</p>}
        <p className="caption">Cổ phiếu VN30{v.vn30_date && ` (danh sách ngày ${v.vn30_date.split("-").reverse().join("/")})`} ở tầng 4, còn lại ở tầng 5. Lộn ngược là khi tầng 4 và 5 cộng lại lớn hơn tầng 2 và 3; nhà để ở vẫn nằm ở tầng 2 nhưng không tính khi xét vì khó bán lúc cần tiền.
          {v.bonds_whole && " Lớp trái phiếu nhập một số tổng nên xếp cả vào tầng 3."} So sánh, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
