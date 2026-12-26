import { formatVnd } from "../lib/format";

type Tried = { rate: string; capital: string; ran_out: Record<string, string | null>; worst: { years: string; from: string } | null };
export type WithdrawalHistoryData = { status: "ok"; from: string; to: string; starts: Record<string, number>; rows: Tried[]; own: Tried | null }
  | { status: "missing"; reason: string; missing: string | null };

const HORIZONS = ["10", "15", "20"];
const vn = (v: string) => v.replace(".", ",");
const my = (month: string) => `${month.slice(5, 7)}/${month.slice(0, 4)}`;

/** Why the history could not be tried, naming what is missing. */
export function missingText(reason: string, missing: string | null): string {
  if (reason === "no_index") return "chưa có lịch sử VN-Index trên máy";
  if (reason === "no_cpi") return "chưa có CPI bình quân năm của World Bank (đọc một lần một ngày cùng lịch vĩ mô)";
  if (reason === "index_gap") return `lịch sử VN-Index thiếu tháng ${missing ? my(missing) : ""}`;
  if (reason === "cpi_gap") return `World Bank chưa có CPI năm ${missing}`;
  return "lịch sử chung của VN-Index và CPI chưa đủ một năm";
}

/** The share of starting months that ran out; "0%" only when none did. */
export function ranOutText(v: string | null): string {
  if (v === null) return "chưa đủ lịch sử";
  const x = Number(v) * 100;
  return x > 0 && x < 1 ? "dưới 1%" : `${Math.round(x)}%`;
}

/** Thử mốc tự do bằng lịch sử (26/12/2026): had the capital followed VN-Index from each past month, would the withdrawals have emptied it? */
export function WithdrawalHistory({ data, spending }: { data: WithdrawalHistoryData; spending: string }) {
  if (data.status === "missing") return <p className="caption">Thử mốc tự do bằng lịch sử: chưa tính được, {missingText(data.reason, data.missing)}.</p>;
  const row = (r: Tried, name: string, key: string) => <tr key={key}>
    <td data-label="Rút mỗi năm">{name}</td><td data-label="Vốn" className="num">{formatVnd(r.capital)}</td>
    {HORIZONS.map((y) => <td key={y} data-label={`Hết tiền trong ${y} năm`} className="num">{ranOutText(r.ran_out[y])}</td>)}
    <td data-label="Lần xấu nhất">{r.worst ? `hết sau ${vn(r.worst.years)} năm (bắt đầu cuối ${my(r.worst.from)})` : "không lần nào hết"}</td></tr>;
  return (
    <section aria-label="Thử mốc tự do bằng lịch sử">
      <h3>Thử mốc tự do bằng lịch sử</h3>
      <p className="caption">Nếu toàn bộ vốn đi theo VN-Index và mỗi đầu tháng rút {formatVnd(spending)} theo sức mua (tăng theo CPI), thì bắt đầu ở mỗi tháng của lịch sử
        {" "}{my(data.from)}–{my(data.to)}, bao nhiêu phần trăm số lần hết tiền trước hạn.</p>
      <table className="fv-table" aria-label="Tỷ lệ rút và số lần hết tiền">
        <thead><tr><th>Rút mỗi năm</th><th className="num">Vốn cần có</th>{HORIZONS.map((y) => <th key={y} className="num">Hết trong {y} năm</th>)}<th>Lần xấu nhất</th></tr></thead>
        <tbody>{data.rows.map((r) => row(r, `${vn(r.rate)}% vốn`, r.rate))}{data.own && row(data.own, `Vốn hiện có (${vn(data.own.rate)}%)`, "own")}</tbody>
      </table>
      <p className="caption">Số tháng bắt đầu đã thử: {HORIZONS.map((y) => `${y} năm: ${data.starts[y]}`).join(", ")}. Các kỳ chồng lên nhau và số tháng thử của mỗi hạn khác nhau nên đây không phải
        xác suất, cũng không so chéo giữa các cột. Chỉ tính giá, chưa gồm cổ tức, phí và thuế. CPI là số cả năm của World Bank chia đều 12 tháng. Kết quả nói về quá khứ, không
        phải dự báo hay khuyến nghị.</p>
    </section>
  );
}
