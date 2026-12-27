import { percent } from "../lib/format";
import { STRATEGIES } from "./six-steps-text";

type Move = { to: string; change: number; excess: number | null };
export type ViewResult = { status: "ok"; passed: number; after: Record<"20" | "60", Move | null>; now: Move | null } | { status: "no_start" | "no_price" | "no_index" };
type Told = { n: number; median: number | null; beat: number | null };
export type ByStrategy = { strategy: string; written: number; h: Record<"20" | "60", Told> };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: number) => `${v > 0 ? "+" : ""}${percent(String(v))}`;
const WHY = { no_start: "Lúc ghi chưa có giá đã lưu nên không so được với giá sau đó.", no_price: "Kho giá nay không còn phiên của nhận định này nên không so được.",
  no_index: "Thiếu VN-Index phiên của nhận định này nên không so được." };
const moveText = (m: Move) => `giá ${signed(m.change)}, ${m.excess === null ? "thiếu VN-Index phiên đó" : `hơn kém VN-Index ${signed(m.excess)}`}`;

/** One line under a Nhận định of Nhật ký. */
export function resultText(r: ViewResult): string {
  if (r.status !== "ok") return WHY[r.status];
  if (!r.now) return "Từ đó tới nay: chưa có phiên mới.";
  const done = (["20", "60"] as const).flatMap((h) => { const m = r.after[h]; return m ? [`sau ${h} phiên ${moveText(m)}`] : []; });
  return `Từ đó tới nay: ${[...done, `đến ${dmy(r.now.to)} (${r.passed} phiên) ${moveText(r.now)}`].join("; ")}.`;
}
export function toldText(t: Told): string {
  if (t.n === 0) return "chưa có";
  return t.median === null || t.beat === null ? `${t.n} nhận định, chưa đủ 10 để nói` : `${signed(t.median)}; hơn VN-Index ${t.beat} trong ${t.n} lần`;
}

/** Các Nhận định đã lưu và giá sau đó (27/12/2026). Shown once there is a view. */
export function ViewResults({ rows }: { rows: ByStrategy[] }) {
  if (rows.length === 0) return null;
  const order = STRATEGIES.map(([id]) => id), name = Object.fromEntries(STRATEGIES);
  return (
    <section className="surface" aria-label="Các Nhận định và giá sau đó">
      <h2>Các Nhận định và giá sau đó</h2>
      <p className="caption">Giá mã sau khi ghi hơn hay kém VN-Index trong cùng số ngày. Nếu “Đứng ngoài” đúng ý thì con số thường âm, “Mua ngay” thì thường dương.</p>
      <table className="fv-table" aria-label="Giá sau từng loại nhận định">
        <thead><tr><th>Kết luận đã ghi</th><th className="num">Số nhận định</th><th className="num">Giữa, sau 20 phiên</th><th className="num">Giữa, sau 60 phiên</th></tr></thead>
        <tbody>{[...rows].sort((a, b) => order.indexOf(a.strategy) - order.indexOf(b.strategy)).map((r) => <tr key={r.strategy}><td data-label="Kết luận đã ghi">{name[r.strategy] ?? r.strategy}</td>
          <td data-label="Số nhận định" className="num">{r.written}</td><td data-label="Giữa, sau 20 phiên" className="num">{toldText(r.h["20"])}</td><td data-label="Giữa, sau 60 phiên" className="num">{toldText(r.h["60"])}</td></tr>)}</tbody>
      </table>
      <p className="caption">Tính theo giá đóng cửa đã điều chỉnh từ phiên của nhận định, chưa tính phí, thuế. Nhiều nhận định ghi cùng thời gian đi theo cùng một thị trường nên không phải là nhiều bằng chứng riêng; vài chục nhận định trải nhiều tháng mới đáng tin.</p>
    </section>
  );
}
