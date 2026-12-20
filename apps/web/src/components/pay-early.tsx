"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatVnd, groupDigitsInput } from "../lib/format";
import { parseDong, type BookLoan, type LoanInput } from "./loan-calc";
import { breakEven, payEarly } from "./pay-early-calc";

export type SavedLoan = BookLoan & { id: string };
type Marks = { deposit: { value: string; date: string } | null; vnindex: { rate: string | null; from: string; to: string } | null };
export const PAY_EARLY_DEFAULTS = { surplus: "", earlyFee: "0", earlyFeeMonths: "", yearly: "" };
export type PayEarlyFields = typeof PAY_EARLY_DEFAULTS;

const WAYS: [number, string][] = [[1, "Trả nợ hết"], [0.5, "Chia đôi"], [0, "Chỉ đầu tư"]];
const num = (s: string) => { const t = s.trim().replace(",", "."); return /^\d+(\.\d+)?$/.test(t) ? Number(t) : null; };
const vnd = (v: number) => formatVnd(String(Math.round(v)));
const pct = (v: number | string) => `${formatDecimal(String(v), 2)}%`;

/** Trả nợ sớm hay đầu tư: in the browser only; what is typed here is neither saved nor sent. */
export function PayEarly({ input, v, onField, saved, onOpen }: { input: LoanInput; v: PayEarlyFields; onField: (k: keyof PayEarlyFields, value: string) => void; saved: SavedLoan[]; onOpen: (id: string) => void }) {
  const [marks, setMarks] = useState<Marks | null>(null);
  const [markError, setMarkError] = useState(false);
  useEffect(() => { api<Marks>("property-book/marks").then(setMarks, () => setMarkError(true)); }, []);
  const extra = parseDong(v.surplus), percent = num(v.earlyFee), until = v.earlyFeeMonths.trim() === "" ? null : num(v.earlyFeeMonths), yearly = v.yearly.trim() === "" ? null : num(v.yearly);
  const problems = [
    v.surplus.trim() !== "" && extra === null ? "Tiền dư là số đồng, không có phần lẻ." : "",
    percent === null || percent > 100 ? "Phí trả trước từ 0 đến 100%." : "",
    v.earlyFeeMonths.trim() !== "" && (until === null || !Number.isInteger(until)) ? "Số tháng tính phí là số nguyên, hoặc để trống." : "",
    v.yearly.trim() !== "" && (yearly === null || yearly > 100) ? "Lợi suất đầu tư từ 0 đến 100%." : ""].filter(Boolean);
  const ready = problems.length === 0 && extra !== null && extra > 0;
  const fee = { percent: percent ?? 0, months: until };
  const rows = ready ? WAYS.map(([share, name]) => ({ name, ...payEarly(input, extra, share, fee, yearly) })) : [];
  const even = ready ? breakEven(input, extra, fee) : null;
  const best = yearly === null ? null : Math.max(...rows.map((r) => r.value!));
  return (
    <section className="surface" aria-label="Trả nợ sớm hay đầu tư">
      <h2>Trả nợ sớm hay đầu tư</h2>
      <p className="caption wrap">Mỗi tháng có thêm một khoản dư: dùng để trả bớt gốc khoản vay ở trên, đem đầu tư, hay chia đôi? Cả ba cách bỏ ra cùng số tiền mỗi tháng đến hết hạn vay; trả xong nợ thì toàn bộ số đó chuyển sang đầu tư.</p>
      <div className="formgrid">
        {saved.length > 0 && <label className="field">Lấy từ sổ khoản vay<select value="" onChange={(e) => { if (e.target.value) onOpen(e.target.value); }}>
          <option value="">Chọn khoản vay đã lưu…</option>{saved.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select></label>}
        <label className="field">Tiền dư mỗi tháng, ngoài khoản trả nợ (đ)<input inputMode="numeric" value={v.surplus} onChange={(e) => onField("surplus", groupDigitsInput(e.target.value))} /></label>
        <label className="field">Phí trả trước (% phần trả bớt)<input inputMode="decimal" value={v.earlyFee} onChange={(e) => onField("earlyFee", e.target.value)} /></label>
        <label className="field">Phí áp dụng trong (tháng, trống = cả kỳ)<input inputMode="numeric" value={v.earlyFeeMonths} onChange={(e) => onField("earlyFeeMonths", e.target.value)} /></label>
        <label className="field">Lợi suất đầu tư giả định (%/năm)<input inputMode="decimal" value={v.yearly} onChange={(e) => onField("yearly", e.target.value)} /></label>
      </div>
      {problems.length > 0 && <ul className="errors" role="alert">{problems.map((x) => <li key={x}>{x}</li>)}</ul>}
      {problems.length === 0 && !ready && <p className="muted">Nhập tiền dư mỗi tháng lớn hơn 0 để so ba cách.</p>}
      {ready && <>
        <p data-testid="pe-even">{even === null ? "Ngay cả lãi 100%/năm, đầu tư vẫn không bằng trả nợ." : even === 0 ? "Trả sớm không lợi hơn giữ tiền: khoản vay không có lãi, hoặc phí trả trước đã lớn hơn phần lãi tiết kiệm được."
          : <>Đầu tư phải lãi trên <strong>{pct(even)}/năm</strong>, sau thuế và phí, thì mới hơn trả nợ.</>}</p>
        {marks && (marks.deposit || marks.vnindex?.rate) && <p className="caption" data-testid="pe-marks">Để so: {[marks.deposit ? `tiết kiệm 12 tháng ${pct(marks.deposit.value)}` : null,
          marks.vnindex?.rate ? `VN-Index bình quân ${pct(marks.vnindex.rate)}/năm từ ${marks.vnindex.from.slice(0, 4)} (chỉ giá, chưa gồm cổ tức, không đều qua các năm)` : null].filter(Boolean).join("; ")}.</p>}
        {marks && !marks.deposit && !marks.vnindex?.rate && <p className="caption">Chưa có lãi tiết kiệm và VN-Index trong kho để so.</p>}
        {markError && <p className="caption">Không đọc được lãi tiết kiệm và VN-Index để so.</p>}
        <div className="tablewrap"><table className="fv-table" aria-label="So ba cách dùng tiền dư">
          <thead><tr><th scope="col">Cách</th><th scope="col" className="num">Hết nợ sau</th><th scope="col" className="num">Tổng lãi vay</th><th scope="col" className="num">Phí trả trước</th><th scope="col" className="num">Tiền đầu tư có được khi hết hạn vay</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.name}><th scope="row">{r.name}</th><td className="num">{r.cleared} tháng</td><td className="num">{vnd(r.interest)}</td><td className="num">{vnd(r.fee)}</td>
            <td className="num">{r.value === null ? <span className="muted">nhập lợi suất</span> : best !== null && best - r.value < 1 ? <strong>{vnd(r.value)}</strong> : vnd(r.value)}</td></tr>)}</tbody>
        </table></div>
        <p className="caption wrap">Khi hết hạn vay cả ba cách đều hết nợ, nên số cuối bảng so được trực tiếp. Trả bớt gốc làm ngắn thời gian vay, khoản trả gốc theo lịch giữ nguyên. Lợi suất đầu tư là giả định của bạn và thực tế không đều từng năm. Phép tính chưa xét quỹ dự phòng: tiền đã trả vào nợ khó lấy lại khi cần. Không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
