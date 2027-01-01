"use client";
import { formatRatio } from "../lib/format";

type Level = { date: string; index: number; tickers: number; median: number; from30: number; from50: number; from70: number };
type Session = { date: string; floor: number; counted: number };
type Floor = { last: Session; most: Session; years: { year: string; sessions: number }[] };
export type Falls = { now: Level; lows: (Level & { over: boolean })[]; waiting: number; floor: Floor | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const whole = (v: number) => formatRatio(String(v), 0);
const size = (v: number) => formatRatio(String(Math.abs(v)), 1);
const PARTS: ["from30" | "from50" | "from70", string][] = [["from30", "Giảm từ 30%"], ["from50", "Giảm từ 50%"], ["from70", "Giảm từ 70%"]];

export function fallsLead({ now }: Falls): string {
  return `VN-Index thấp hơn đỉnh 1 năm ${size(now.index)}, còn mã đứng giữa thấp hơn đỉnh của chính nó ${size(now.median)}: ${whole(now.from30)} số mã đã giảm từ 30%, ${whole(now.from50)} đã giảm từ 50%.`;
}

export function floorText({ last, most, years }: Floor): string {
  const head = `Phiên ${dmy(last.date)}: ${last.floor}/${last.counted} mã giảm sát sàn`;
  const top = most.date === last.date ? ", nhiều nhất trong 60 phiên." : `. Nhiều nhất trong 60 phiên: ${most.floor}/${most.counted} mã, phiên ${dmy(most.date)}.`;
  return `${head}${top} Năm ${years[0].year} có ${years[0].sessions} phiên từ 10% số mã giảm sát sàn.`;
}

/** Mức rơi của cả sàn (01/01/2027): how far the tickers are under their own year's high, beside the lows of VN-Index's past falls. */
export function MarketFalls({ f }: { f: Falls }) {
  const row = (r: Level, note: string) => (
    <tr key={`${r.date}${note}`}><td data-label="Phiên">{dmy(r.date)}{note && <div className="caption">{note}</div>}</td>
      <td data-label="VN-Index so với đỉnh" className="num">{r.index < 0 ? "−" : ""}{size(r.index)}</td><td data-label="Mã đứng giữa" className="num">{r.median < 0 ? "−" : ""}{size(r.median)}</td>
      {PARTS.map(([id, name]) => <td key={id} data-label={name} className="num">{whole(r[id])}</td>)}</tr>
  );
  return (
    <div role="group" aria-label="Mức rơi của cả sàn">
      <h3>Mức rơi của cả sàn</h3>
      <p>{fallsLead(f)}</p>
      <table className="fv-table" aria-label="Hôm nay cạnh các đáy trước">
        <thead><tr><th>Phiên</th><th className="num">VN-Index so với đỉnh</th><th className="num">Mã đứng giữa</th>{PARTS.map(([id, name]) => <th key={id} className="num">{name}</th>)}</tr></thead>
        <tbody>{row(f.now, "phiên gần nhất")}{f.lows.map((r) => row(r, r.over ? "" : "thấp nhất đến nay"))}</tbody>
      </table>
      {f.floor && <><p>{floorText(f.floor)}</p>
        {f.floor.years.length > 1 && <details><summary>Số phiên như vậy từng năm trước</summary>
          <ul>{f.floor.years.slice(1).map((y) => <li key={y.year}>{y.year}: {y.sessions} phiên</li>)}</ul></details>}</>}
      <p className="caption">So giá đóng cửa với mức cao nhất 250 phiên của chính mã đó; chỉ tính mã có từ 200 phiên trên HOSE ({f.now.tickers} mã{f.waiting > 0 && `, còn ${f.waiting} mã chưa đủ`}); mã chuyển từ HNX tính từ ngày vào HOSE. Mỗi đáy là phiên thấp nhất của một đợt VN-Index giảm từ 15%, tính từ 2018.
        Giảm sát sàn là giảm từ 6,5% trong một phiên. Thiếu các mã đã hủy niêm yết nên những năm cũ có thể còn tệ hơn; mỗi mã tính như nhau, kể cả mã ít giao dịch. Nhiều mã giảm sàn không cho biết thị trường sắp hồi.</p>
    </div>
  );
}
