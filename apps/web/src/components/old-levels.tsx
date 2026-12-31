"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { patient } from "../lib/patient";
import { formatDecimal, formatRatio } from "../lib/format";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short, shortRecord } from "./chart-notes";
import { type Column, RowList } from "./row-list";
import type { Rule } from "./rule-checks";
import { measured } from "./swing-marks";

export type Break = { symbol: string; kind: "high" | "low"; how: "close" | "wick"; on: string; ago: number; level: number; level_on: string; volume_ratio: number | null; rsi: number | null; double?: [string, string] | null; close: number; away: number; holds: boolean;
  range?: { base: number; base_lost: boolean; marks: { times: number; price: number; reached: string | null }[] } | null };
type Board = { date: string | null; recent: number; checked: number; missing: string[]; rows: Break[]; records: Record<"high_closed" | "high_wick" | "low_closed", Rule | null>; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
const GROUPS = [["high_closed", "Đóng cửa vượt đỉnh cũ", "high", "close"], ["low_closed", "Đóng cửa dưới đáy cũ", "low", "close"], ["high_wick", "Chỉ râu nến vượt đỉnh cũ", "high", "wick"],
  ["low_wick", "Chỉ râu nến xuống dưới đáy cũ", "low", "wick"]] as const;
const MOMENT: Record<string, string> = { high_closed: "đóng cửa vượt đỉnh cũ", low_closed: "đóng cửa dưới đáy cũ", high_wick: "chỉ có râu nến vượt đỉnh cũ" };

function sideText(b: Break): string {
  if (b.away === 0) return "đúng ở mức cũ";
  const back = b.how === "close" && !b.holds ? (b.kind === "high" ? ", đã lùi về dưới" : ", đã hồi lên trên") : "";
  return `${b.away > 0 ? "cao hơn" : "thấp hơn"} mức cũ ${formatRatio(String(Math.abs(b.away)), 1)}${back}`;
}
/** Where the last close is against the level it passed. */
export const placeText = (b: Break): string => (b.away === 0 ? sideText(b) : `${num(b.close)}, ${sideText(b)}`);
/** The whole break in one line, for a narrow screen. */
export const lineText = (b: Break): string => `${dmy(b.on).slice(0, 5)} · ${sideText(b)}`;

/** The two marks of the range before the break, and which has been reached. */
export function marksText(r: NonNullable<Break["range"]>): string {
  const marks = r.marks.map((m) => `${formatDecimal(String(m.times), 1).replace(",0", "")} lần: ${num(m.price)}${m.reached ? ` (đã tới ${dmy(m.reached)})` : ""}`).join(" · ");
  return `Mốc biên độ ${marks}${r.base_lost ? `. Đã đóng cửa dưới đáy biên độ ${num(r.base)}` : ""}`;
}
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-moc-bien-do-design.md); a fixed record, not worked out on the page.
export const MARKS_RECORD = "Mốc biên độ = đỉnh cũ cộng 0,5 và 1 lần quãng giảm trước đó, là chỗ để xem lại phần lời. Đã đo 1.811 lần vượt đỉnh của các mã VN100 từ 2016: 77% tới mốc 0,5 lần và 61% tới mốc 1 lần "
  + "trong 250 phiên, trước khi thủng đáy biên độ. Mua ở một phiên bất kỳ, giá đi được quãng tương tự 69% và 53% số lần, nên vượt đỉnh chỉ hơn đôi chút.";

export const LOUD = 2;  // times the usual volume (DHE Bài 08)
export const isLoud = (b: Break) => b.how === "close" && b.volume_ratio !== null && b.volume_ratio >= LOUD;
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-khoi-luong-pha-dinh-design.md); fixed records, not worked out on the page.
export const VOLUME_RECORD: Partial<Record<string, string>> = {
  high_closed: "Khối lượng lúc vượt đỉnh: gấp từ 2 lần trung bình (819 lần) thì 20 phiên sau hơn ngày thường khoảng 1,5 điểm % so với VN-Index, rõ; dưới 2 lần (884 lần) hơn khoảng 0,9 điểm %, không rõ. "
    + "So thẳng hai nhóm với nhau thì chưa thấy khác biệt rõ, và gấp từ 3 lần không tốt hơn gấp 2 đến 3 lần.",
  low_closed: "Khối lượng lúc thủng đáy: gấp từ 2 lần (212 lần) thì 20 phiên sau kém ngày thường khoảng 1,7 điểm % so với VN-Index, khá rõ; dưới 2 lần (1.278 lần) kém khoảng 0,9 điểm %, không rõ. So thẳng hai nhóm thì chưa thấy khác biệt rõ.",
};

export const HOT = 70;  // daily RSI, the whole number shown (advanced course, Bài 04)
export const isHot = (b: Break) => b.how === "close" && b.kind === "high" && b.rsi !== null && b.rsi >= HOT;
// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-rsi-pha-dinh-design.md); a fixed record, not worked out on the page.
export const RSI_RECORD = "Bài cao cấp 04 dặn không mua đuổi khi RSI đã quá mua, nhưng số đo không ủng hộ: RSI từ 70 lúc vượt đỉnh (829 lần) thì 20 phiên sau hơn ngày thường khoảng 2 điểm % so với VN-Index, rõ; "
  + "RSI dưới 70 (874 lần) hơn khoảng 0,8 điểm %, không rõ. So thẳng hai nhóm thì chưa thấy khác biệt rõ. Chờ RSI nguội về dưới 60 rồi mới mua thì kém mua ngay khoảng 2 điểm %, rõ, và chỉ 55% số lần được giá rẻ hơn. "
  + "Từ giữa 2021 phần hơn của nhóm RSI từ 70 còn khoảng 1,2 điểm % sau 20 phiên và gần bằng 0 sau 60 phiên, không còn rõ.";

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-nhip-giam-tu-dinh-design.md); a fixed record, not worked out on the page.
export const DOUBLE_RECORD = "Đáy đôi là hai đáy liền nhau lệch nhau tối đa 3%, thủng khi giá đóng cửa dưới cả hai. Bài cao cấp 05 coi đó là giảm tiếp, và số đo ủng hộ: 128 lần thủng đáy đôi thì 20 phiên sau kém ngày thường khoảng 3 điểm % "
  + "so với VN-Index và 60 phiên sau kém khoảng 4 điểm %, đều rõ; 36% số lần hơn VN-Index sau 20 phiên. Các lần thủng đáy khác (1.362 lần) không khác ngày thường rõ. So thẳng hai loại, đáy đôi kém hơn khoảng 2 điểm % sau 20 phiên (chỉ khá rõ) "
  + "và 4 điểm % sau 60 phiên, rõ. Tính riêng từ giữa 2021 thì cùng chiều nhưng không còn rõ.";

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-cho-hoi-roi-ban-design.md); fixed records, not worked out on the page.
export const WAIT_RECORD = "Bán ngay hay chờ hồi: so bán ở giá đóng cửa phiên thủng với chờ giá hồi 5% rồi mới bán, sau 20 phiên không hồi đủ thì bán theo giá lúc đó. Thủng đáy cũ (1.490 lần): 64% hồi đủ, nhưng tính chung chờ kém bán ngay 0,7% "
  + "sau khi trừ VN-Index, không rõ, vì những lần không hồi đủ giá thấp hơn 7,2% (mức đứng giữa). Riêng đáy đôi (128 lần): 59% hồi đủ, chờ kém 2,1%, rõ, từ giữa 2021 vẫn rõ (2,5%); chờ hồi 7% kém 3,0%, rõ. "
  + "Ở một phiên bất kỳ, chờ như vậy gần như ngang bán ngay. Chưa trừ phí, thuế và coi như bán được đúng giá hồi.";
// Measured 30/12/2026 the same way (spec 2026-12-28-song-elliott-design.md, Bài 23).
export const BUY_WAIT_RECORD = "Mua ngay hay chờ lùi: so mua ở giá đóng cửa phiên vượt với chờ giá lùi 3% rồi mới mua, sau 20 phiên không lùi đủ thì mua theo giá lúc đó. Vượt đỉnh cũ (1.669 lần): 70% lùi đủ, nhưng tính chung chờ kém mua ngay 1,8%, rõ, "
  + "sau khi trừ VN-Index; riêng từ giữa 2021 kém 1,6%, vẫn rõ. Những lần không lùi đủ, giá đã cao hơn 10,4% (mức đứng giữa). Chờ lùi 5% kém 2,3%, chờ về đúng đỉnh cũ kém 1,7%, đều rõ. Ở một phiên bất kỳ, chờ lùi 3% chỉ kém 0,4%. "
  + "Bắt đầu chờ càng muộn thì càng ít khác: từ phiên thứ 5 sau khi vượt, riêng từ giữa 2021 không còn rõ. Chưa trừ phí và coi như mua được đúng giá lùi. Số này chỉ so hai cách mua cùng một mã, không nói mã nào nên mua.";
export const COLD_RECORD = "Bài cao cấp 06 nói thủng lúc RSI đã quá bán là bẫy, giá dễ bật lên. Số đo không ủng hộ: RSI ngày từ 30 trở xuống lúc thủng đáy cũ (715 lần) thì 20 và 60 phiên sau không khác ngày thường rõ, "
  + "và ở mô hình vai đầu vai thì còn kém hơn thường.";

/** The short conclusion over one group's table; null for the group that was never measured. */
export function groupShort(id: (typeof GROUPS)[number][0], rule: Rule | null): string | null {
  const own = shortRecord(rule, "20"), hot = id === "high_closed" ? "nhóm RSI từ 70 không kém hơn, nhưng từ giữa 2021 lợi thế của nhóm này không còn rõ" : null;
  const twice = id === "low_closed" ? "thủng đáy đôi thì kém hơn thường rõ sau 20 và 60 phiên, nhưng riêng từ giữa 2021 không còn rõ" : null;
  const wait = id === "low_closed" ? "chờ hồi rồi bán không hơn bán ngay, với đáy đôi thì kém hơn rõ" : null;
  const dip = id === "high_closed" ? "chờ lùi rồi mới mua thì kém mua ngay, rõ" : null;
  return [own, hot, twice, wait, dip].filter(Boolean).join("; ") || null;
}

const NEW = 5;  // sessions shown at first: chosen for length, not measured
const COLUMNS: Column[] = [["Phiên", true], ["Mức cũ", true], ["Khối lượng", true], ["RSI ngày", true], ["Giá đóng cửa gần nhất"]];

function BreakRows({ label, rows }: { label: string; rows: Break[] }) {
  const pill = (on: unknown, text: string) => !!on && <> <span className="pill">{text}</span></>;
  return <RowList label={label} columns={COLUMNS} rows={rows.map((r) => ({ key: `${r.symbol}-${r.on}`, symbol: r.symbol,
    line: <>{lineText(r)}{pill(r.double, "đáy đôi")}{pill(isLoud(r), "khối lượng lớn")}{pill(isHot(r), "RSI từ 70")}</>,
    cells: [
      <>{dmy(r.on)}<div className="caption">{r.ago === 0 ? "phiên gần nhất" : `${r.ago} phiên trước`}</div></>,
      <>{num(r.level)}<div className="caption">{r.kind === "high" ? "đỉnh" : "đáy"} {dmy(r.level_on)}</div>{r.double && <><span className="pill">đáy đôi</span><div className="caption">{r.double.map(dmy).join(" và ")}; đã đo: chờ hồi 5% kém bán ngay 2,1%</div></>}</>,
      r.volume_ratio === null ? <span className="muted">chưa có</span> : <>gấp {formatDecimal(String(r.volume_ratio), 1)} lần<div className="caption">trung bình 20 phiên</div>{isLoud(r) && <span className="pill">khối lượng lớn</span>}</>,
      r.rsi === null ? <span className="muted">chưa có</span> : <>{r.rsi}<div className="caption">phiên đó</div>{isHot(r) && <span className="pill">RSI từ 70</span>}</>,
      <>{placeText(r)}{r.range && <div className="caption">{marksText(r.range)}</div>}</>] }))} />;
}

/** Phá đỉnh, thủng đáy (DHE Bài 04, 27/12/2026): the watched tickers that passed an old high or low lately. Not a buy or sell signal. */
export function OldLevels() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  useEffect(() => {
    let live = true;
    patient(() => api<Board>("trend/breaks"), () => live).then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const shown = board?.rows.filter((r) => inHeld(r.symbol, board.held, mode)) ?? [];
  const groups = GROUPS.map(([id, title, kind, how]) => ({ id, title, how, rule: id === "low_wick" ? null : board?.records[id] ?? null, rows: shown.filter((r) => r.kind === kind && r.how === how) })).filter((g) => g.rows.length > 0);
  return (
    <section className="surface" aria-label="Phá đỉnh, thủng đáy">
      <h2>Phá đỉnh, thủng đáy</h2>
      <p className="caption">Mã theo dõi vừa đi qua đỉnh cũ hoặc đáy cũ trong 20 phiên gần nhất. Chỉ giá đóng cửa mới tính là phá; râu nến vượt rồi rút lại được ghi riêng.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.date && <>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        {shown.length === 0 && <p>Không có mã nào trong {board.recent} phiên gần nhất.</p>}
        {groups.map(({ id, title, how, rule, rows }) => {
          const short = groupShort(id, rule), recent = rows.filter((r) => r.ago <= NEW), older = rows.filter((r) => r.ago > NEW);
          const told = short ? <Short text={short} /> : <p className="caption">{id === "low_wick" ? "Nhóm này chưa đo." : "Chưa có kết quả đo tháng này."}</p>;
          if (how === "wick") return <details key={id}><summary>{title} ({rows.length})</summary>{told}<BreakRows label={title} rows={rows} /></details>;
          return <div key={id}>
            <h3>{title} ({rows.length})</h3>
            {told}
            {recent.length > 0 && <BreakRows label={title} rows={recent} />}
            {older.length > 0 && <details><summary>{older.length} lần cũ hơn {NEW} phiên</summary><BreakRows label={`${title}, cũ hơn ${NEW} phiên`} rows={older} /></details>}
          </div>;
        })}
        <p className="caption">Tính đến phiên {dmy(board.date)}, {board.checked} mã, giá đã điều chỉnh (nghìn đồng), cập nhật lúc 20:00.
          {board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Dùng để xem lại, không phải tín hiệu mua bán.</p>
        <NotesButton>
          {groups.map(({ id, title, rule, rows }) => { const record = rule && measured(rule, "20", MOMENT[id]); return (record || VOLUME_RECORD[id]) && <div key={id}>
            <h3>{title}</h3>
            {record && <p>{record}</p>}
            {VOLUME_RECORD[id] && <p>{rows.filter(isLoud).length} trong {rows.length} lần ở bảng có khối lượng lớn. {VOLUME_RECORD[id]}</p>}
            {id === "high_closed" && <p>{rows.filter(isHot).length} trong {rows.length} lần ở bảng có RSI từ 70. {RSI_RECORD}</p>}
            {id === "low_closed" && <p>{rows.filter((r) => r.double).length} trong {rows.length} lần ở bảng là đáy đôi. {DOUBLE_RECORD}</p>}
            {id === "low_closed" && <><p>{WAIT_RECORD}</p><p>{COLD_RECORD}</p></>}
            {id === "high_closed" && <><p>{BUY_WAIT_RECORD}</p><p>{MARKS_RECORD}</p></>}
          </div>; })}
          <p>Đỉnh, đáy là chỗ giá đóng cửa đảo chiều từ 10%, trong vòng 250 phiên.</p>
        </NotesButton>
      </>}
    </section>
  );
}
