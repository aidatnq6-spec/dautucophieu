import { formatDecimal, formatRatio } from "../lib/format";

/** The running fall from the highest close of the prices read. floor: 0,1 to 0,4, how deep it stands now; from: the first day read; past: the ticker's own falls as deep. */
export type WayBack = { top: { t: string; price: number }; off: number; floor: number; sessions: number; from: string; past: { top: string; back: string; sessions: number }[] };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const whole = (v: number) => formatRatio(String(v), 0);

export const backSummary = (b: WayBack) => `thấp hơn đỉnh cao nhất ${whole(b.off)}`;
export const backText = (b: WayBack) =>
  `Đang thấp hơn ${formatRatio(String(b.off), 1)} so với đỉnh cao nhất ${formatDecimal(String(b.top.price), 2)} (${dmy(b.top.t)}, giá đã điều chỉnh, tính từ ${dmy(b.from)}), đã ${b.sessions} phiên.`;

const LONG = 60;
// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 24); a fixed record, not worked out on the page.
// By depth: [times, back within 60 sessions, within 250, within 250 since 7/2021], first while under 60 sessions from the high, then from 60 on.
type Cell = [times: number, soon: number, year: number, late: number];
const MEASURED: Record<string, [young: Cell, old: Cell]> = {
  "0.1": [[871, 48, 70, 64], [433, 28, 58, 50]], "0.2": [[339, 22, 43, 39], [330, 10, 35, 23]],
  "0.3": [[130, 8, 20, 14], [261, 2, 22, 15]], "0.4": [[42, 5, 12, 8], [206, 1, 16, 10]],
};
export function backRecord(b: WayBack): string {
  const old = b.sessions >= LONG, [times, soon, year, late] = MEASURED[String(b.floor)][old ? 1 : 0];
  const depth = b.floor >= 0.4 ? "từ 40% trở lên" : `từ ${whole(b.floor)} đến dưới ${whole(b.floor + 0.1)}`;
  return `Đã đo trên các mã VN100 từ 2016, lúc giá thấp hơn đỉnh ${depth}, ${old ? "đã từ" : "chưa tới"} ${LONG} phiên (${times} lần): ${soon}% về lại đỉnh trong 60 phiên tiếp theo, ${year}% trong 250 phiên; riêng từ 7/2021 là ${late}% trong 250 phiên.`;
}

export function pastText({ past, floor }: WayBack): string {
  const deep = `giảm từ ${whole(floor)} trở lên`, one = (p: WayBack["past"][number]) => `${p.sessions} phiên (đỉnh ${dmy(p.top)})`;
  if (past.length === 0) return `Trong giá đọc được, mã này chưa có lần nào ${deep} rồi về lại đỉnh.`;
  const all = past.map((p) => p.sessions);
  const told = past.length > 3 ? `, mất từ ${Math.min(...all)} đến ${Math.max(...all)} phiên tính từ đỉnh; ba lần gần nhất: ${past.slice(-3).map(one).join(", ")}` : `, tính từ đỉnh: ${past.map(one).join(", ")}`;
  return `Trước đó mã này có ${past.length} lần ${deep} và ${past.length > 1 ? "đều " : ""}đã về lại đỉnh${told}. Lần nào chưa về thì chính là lần đang chạy, nên danh sách này không nói lần này cũng sẽ về.`;
}

export const WayBackText = ({ back }: { back: WayBack }) => <p>{backText(back)} {backRecord(back)} {pastText(back)}</p>;

export function WayBackNotes() {
  return <p>Về lại đỉnh cũ (Elliott, Bài 24): đỉnh cao nhất là giá đóng cửa cao nhất trong giá đọc được; mỗi đợt giảm tính một lần cho mỗi mức. Đợt chưa về tới lúc đo vẫn được tính vào, theo thời gian đã theo dõi. Số đo còn đẹp hơn thực tế, vì chỉ gồm các mã
    hiện còn trong VN100. Giảm càng sâu thì càng khó về; cùng một mức giảm thì chờ lâu hơn không làm cơ hội tăng lên. Để đối chiếu ý nghĩ &quot;giữ rồi sẽ về&quot;, không báo ngày và không phải tín hiệu mua bán.</p>;
}
