"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatVnd } from "../lib/format";

export type Condition = { level: number; state: "met" | "short" | "debt" | "unknown"; value: string | null; need: string | null; gap: string | null; reason: string | null };
export type LevelView = { version: number; level: number | null; status: "ok" | "unknown" | "outside"; next: number | null; in_debt: boolean | null; conditions: Condition[];
  years_covered: string | null; milestone: number | null; independent_from: "own" | "spending"; spending_from: { source: "cashflow" | "wealth_check"; months: string[] } | null;
  rent: string; rent_missing: string[]; property_missing: string[]; unpriced: string[]; gives: boolean;
  change: { month: string; level: number; change: "up" | "down" | "same" } | null; history: { month: string; level: number; in_debt: boolean | null }[] };

export const LEVEL_NAME: Record<number, string> = { 1: "Phụ thuộc tài chính", 2: "Có khả năng thanh toán", 3: "Ổn định tài chính", 4: "Không nợ", 5: "An toàn tài chính",
  6: "Độc lập tài chính", 7: "Tự do tài chính", 8: "Hạnh phúc tài chính" };
const NEED: Record<number, string> = { 2: "Thu nhập lớn hơn chi tiêu", 3: "Tiền rút được ngay và sổ đến hạn trong 3 tháng đủ 6 tháng chi tiêu", 4: "Tài sản nhiều hơn nợ và không còn nợ",
  5: "Tài sản tài chính đủ 12 tháng chi tiêu", 6: "Dòng tiền từ tài sản đủ chi tiêu mức độc lập", 7: "Dòng tiền từ tài sản đủ chi tiêu mức tự do", 8: "Có đóng góp cho cộng đồng" };
const REASON: Record<string, string> = { no_cashflow: "chưa có Thu chi hằng tháng hay Sức khỏe tài chính", no_deposit_book: "chưa có Sổ tài sản",
  no_property_book: "chưa lưu sổ nhà đất và khoản vay ở tab Tài sản (không có khoản nào thì chỉ cần lưu ngưỡng trả nợ của sổ đó)", no_tower: "chưa có Tháp tài sản", property_incomplete: "sổ nhà đất và khoản vay còn dòng thiếu số",
  no_deposit_rate: "chưa có lãi tiền gửi 12 tháng ở trang Vĩ mô", freedom_not_set: "chưa đặt Mức tự do ở Mục tiêu dòng tiền thụ động" };
const my = (month: string) => `${month.slice(5, 7)}/${month.slice(0, 4)}`;

/** The level in one line; without one, why there is none. */
export function levelHeadline(v: LevelView): string {
  if (v.level !== null) return `Cấp ${v.level}: ${LEVEL_NAME[v.level]}${v.in_debt && v.level > 1 ? " (còn nợ)" : ""}`;
  if (v.status === "outside") return "Chi tiêu không thấp hơn thu nhập nhưng tài sản nhiều hơn nợ: tài liệu không xếp cấp cho trường hợp này.";
  const missing = v.conditions.find((c) => c.state === "unknown");
  return `Chưa xếp được cấp: ${REASON[missing?.reason ?? ""] ?? "thiếu số liệu"}.`;
}

/** Where one condition stands and how much is missing. */
export function conditionText(c: Condition): string {
  if (c.state === "unknown") return `chưa xét được: ${REASON[c.reason ?? ""] ?? "thiếu số liệu"}`;
  if (c.level === 8) return c.state === "met" ? "bạn đã đánh dấu" : "bạn chưa đánh dấu";
  const month = c.level === 2 || c.level >= 6 ? "/tháng" : "";
  if (c.state === "debt") return `tài sản ròng ${formatVnd(c.value!)}, còn nợ ${formatVnd(c.gap!)}`;
  if (c.level === 2) return c.state === "met" ? `để dành ${formatVnd(c.value!)}/tháng` : `chi bằng hoặc vượt thu ${formatVnd(c.gap!)}/tháng`;
  if (c.level === 4) return c.state === "met" ? `tài sản ròng ${formatVnd(c.value!)}, không nợ` : `nợ bằng hoặc vượt tài sản ${formatVnd(c.gap!)}`;
  const have = `có ${formatVnd(c.value!)}${month}, cần ${formatVnd(c.need!)}${month}`;
  return c.state === "met" ? have : `${have}, thiếu ${formatVnd(c.gap!)}${month}`;
}

const PILL: Record<Condition["state"], [string, string]> = { met: ["đạt", "good"], short: ["chưa đạt", "warn"], debt: ["còn nợ", "warn"], unknown: ["chưa xét được", ""] };
const CHANGE = { up: "tăng từ", down: "giảm từ", same: "giữ nguyên so với" };

/** Cấp độ tài chính 1–8 (26/12/2026): what is met, what is missing for the next level, and how the level moved. */
export function FinancialLevel({ refresh }: { refresh?: string } = {}) {
  const [view, setView] = useState<LevelView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    let live = true;
    api<LevelView>("financial-level").then((v) => { if (live) { setView(v); setMessage(null); } }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [refresh]);
  async function tick(gives: boolean) {
    if (!view) return;
    setSaving(true);
    try {
      setView(await api<LevelView>("financial-level", { method: "PUT", body: { gives, expected_version: view.version, request_id: requestId() } }));
      setMessage(null);
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); }
    setSaving(false);
  }
  const v = view;
  return (
    <section className="surface" aria-label="Cấp độ tài chính">
      <h2>Cấp độ tài chính</h2>
      {message && <p className="errors" role="alert">{message}</p>}
      {!v && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {v && <>
        <p data-testid="fl-level"><strong>{levelHeadline(v)}</strong>{v.change && <span className="caption"> · {CHANGE[v.change.change]} {v.change.change === "same" ? "" : `cấp ${v.change.level} của `}tháng {my(v.change.month)}</span>}</p>
        {v.next !== null && v.level !== null && <p>Cấp tiếp theo cần xét là cấp {v.next}: {conditionText(v.conditions.find((c) => c.level === v.next)!)}.</p>}
        <table className="fv-table" aria-label="Điều kiện từng cấp độ">
          <thead><tr><th>Cấp</th><th>Điều kiện</th><th>Kết quả</th><th>Số liệu</th></tr></thead>
          <tbody>{v.conditions.map((c) => <tr key={c.level}><td data-label="Cấp">{c.level}. {LEVEL_NAME[c.level]}</td><td data-label="Điều kiện">{NEED[c.level]}</td>
            <td data-label="Kết quả"><span className={`pill ${PILL[c.state][1]}`}>{PILL[c.state][0]}</span></td><td data-label="Số liệu">{conditionText(c)}
              {c.level === 5 && v.years_covered && <span className="caption"> (đủ {v.years_covered.replace(".", ",")} năm chi tiêu{v.milestone ? `, qua mốc ${v.milestone} năm` : ""})</span>}</td></tr>)}</tbody>
        </table>
        <label className="db-check"><input type="checkbox" checked={v.gives} disabled={saving} onChange={(e) => void tick(e.target.checked)} /> Tôi có đóng góp cho cộng đồng (cấp 8, bạn tự đánh dấu)</label>
        {v.history.length > 1 && <p className="caption">Đã lưu theo tháng: {v.history.map((h) => `${my(h.month)} cấp ${h.level}`).join(", ")}.</p>}
        {v.unpriced.length > 0 && <p className="notice">Chưa có giá nên chưa tính vào tài sản: {v.unpriced.join(", ")}.</p>}
        {v.property_missing.length > 0 && <p className="notice">Sổ nhà đất và khoản vay thiếu số ở: {v.property_missing.join(", ")}.</p>}
        {v.rent_missing.length > 0 && <p className="notice">Chưa nhập tiền thuê nên chưa tính: {v.rent_missing.join(", ")}.</p>}
        <p className="caption">Tám cấp theo tài liệu Wealth Intelligence buổi 1. Cấp hiện tại là cấp cao nhất mà các điều kiện từ cấp 2 trở lên đều đạt; còn nợ mà tài sản ròng dương thì
          vẫn được xét cấp 5 trở đi và ghi &ldquo;còn nợ&rdquo;. {v.spending_from && (v.spending_from.source === "cashflow" ? `Thu, chi là trung bình các tháng ${v.spending_from.months.map(my).join(", ")} ở Thu chi hằng tháng.`
            : "Thu, chi lấy từ Sức khỏe tài chính.")} Dòng tiền từ tài sản là ước tính ở Mục tiêu dòng tiền thụ động cộng tiền thuê {formatVnd(v.rent)}/tháng, chưa trừ chi phí và trả nợ.
          {v.independent_from === "spending" && " Chưa đặt Mức độc lập nên cấp 6 dùng chi tiêu hằng tháng."} So sánh, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
