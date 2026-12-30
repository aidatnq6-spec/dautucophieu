"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { ONE_EVIDENCE } from "./one-evidence";
import type { Segment } from "./channel-overlay";
import type { Overlay } from "./swing-marks";

type Size = "narrow" | "usual" | "wide";
type Frame = "1W" | "1D";
type Name = "upper" | "middle" | "lower";
/** narrower: the share of the two years (daily: 250 sessions) before with a narrower channel; out: the newest week closed past the channel before it, of size out_size. */
export type Channel20 = { upper: number; middle: number; lower: number; width: number; narrower: number | null; size: Size | null; out: "up" | "down" | null; out_size: Size | null;
  lines: Record<Name, { t: string; p: number }[]> };
/** The newest first close past the channel, in sessions or in weeks named by their Monday; edge: the one passed, level: how many of them it had not moved; back: the first close on its other side since; inside: the last one is there too; hot: the other frame's Stochastic was over 80 then, null when it has too few bars; rsi: the RSI of its own frame then. */
export type Break = { way: "up" | "down"; on: string; ago: number; edge: number; level: number; body: "big" | "small" | null; back: string | null; inside: boolean; hot: boolean | null; rsi: number | null };
/** The newest close across the middle line, with that day's edges, neither touched since. */
export type Middle = { way: "up" | "down"; on: string; ago: number; middle: number; upper: number; lower: number };
type Level = { upper: number; lower: number };
export type DonchianView = { symbol: string; index: boolean; frame: Frame; reason: string | null; bar: string | null; close: number | null; channel: Channel20 | null; level: Level | null; break: Break | null; middle: Middle | null };

const KEY: Record<Frame, string> = { "1W": "trend-donchian", "1D": "trend-donchian-day" };
const WORD = { "1W": { unit: "tuần", newest: "Tuần gần nhất", past: "2 năm trước", need: "2 năm" }, "1D": { unit: "phiên", newest: "Phiên gần nhất", past: "250 phiên trước", need: "250 phiên" } } as const;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
/** The daily chart already carries averages and highs, lows, so its channel starts hidden. */
export const shownFrom = (kept: string | null, frame: Frame) => (frame === "1W" ? kept !== "0" : kept === "1");
const readShown = (frame: Frame) => { try { return shownFrom(typeof window === "undefined" ? null : window.localStorage.getItem(KEY[frame]), frame); } catch { return shownFrom(null, frame); } };

/** The three lines to the last finished week or session; the middle one dashed. */
export function donchianOverlay(d: DonchianView): Overlay | null {
  if (!d.channel) return null;
  const segments: Segment[] = (["upper", "middle", "lower"] as const).filter((n) => d.channel!.lines[n].length > 1)
    .map((n) => ({ key: `dc-${n}`, color: "var(--muted)", width: 1, style: n === "middle" ? 2 : 0, points: d.channel!.lines[n] }));
  return { segments, markers: [] };
}

export const edgesText = (c: Channel20) => `Cạnh trên ${num(c.upper)}, đường giữa ${num(c.middle)}, cạnh dưới ${num(c.lower)}; rộng ${formatRatio(String(c.width), 1)}.`;
export function sizeText(c: Channel20, frame: Frame): string {
  if (c.size === null || c.narrower === null) return `Chưa đủ ${WORD[frame].need} để biết kênh đang hẹp hay rộng.`;
  return `Kênh ${{ narrow: "đang hẹp", usual: "rộng vừa phải", wide: "đang rộng" }[c.size]}: ${formatRatio(String(c.narrower), 0)} số ${WORD[frame].unit} trong ${WORD[frame].past} có kênh hẹp hơn.`;
}
export function outText(c: Channel20, frame: Frame): string | null {
  if (!c.out) return null;
  return `${WORD[frame].newest} đóng cửa ${c.out === "up" ? "trên cạnh trên" : "dưới cạnh dưới"} của 20 ${WORD[frame].unit} trước đó${c.out_size === "narrow" ? ", lúc ấy kênh hẹp" : ""}.`;
}

const FLAT = { "1D": 10, "1W": 4 } as const;  // the lesson's flat edge has no number: sessions as LEVEL of domain/donchian.py, weeks as in WEEK_LEVEL below
export function levelText(l: Level | null, frame: Frame = "1D"): string | null {
  const unit = WORD[frame].unit, flat = l ? ([["trên", l.upper], ["dưới", l.lower]] as const).filter(([, n]) => n >= FLAT[frame]) : [];
  return flat.length ? `Cạnh ${flat.map(([side, n], i) => `${side}${i ? "" : " đã nằm ngang"} ${n} ${unit}`).join(", cạnh ")}.` : null;
}
export function breakText(b: Break, frame: Frame = "1D"): string {
  const unit = WORD[frame].unit, week = frame === "1W";
  const [side, other] = b.way === "up" ? ["trên", "dưới"] : ["dưới", "trên"];
  const candle = b.body ? `, thân nến ${b.body === "big" ? "lớn" : "không lớn"}` : "";
  const since = b.ago === 0 ? `Đó là ${unit} gần nhất.` : b.back ? `${week ? "Tuần bắt đầu" : "Ngày"} ${dmy(b.back)} đã đóng cửa lại ${other} mức này, nay ${b.inside ? `vẫn ở ${other}` : `lại ở ${side}`}.` : `Từ đó chưa ${unit} nào đóng cửa lại ${other} mức này.`;
  return `${week ? "Tuần bắt đầu" : "Phiên"} ${dmy(b.on)} đóng cửa ${side} cạnh ${side} ${num(b.edge)}, lần đầu trong 20 ${unit}${candle}${b.level >= FLAT[frame] ? `; cạnh đó đã nằm ngang ${b.level} ${unit}` : ""}. ${since}`;
}
/** The lesson's trap (Chuyên đề Donchian): a big candle over a flat upper edge while RSI is overbought, as rule ell_edge_hot of domain/elliott_breaks.py. */
const isHotEdge = (b: Break, frame: Frame) => b.way === "up" && b.body === "big" && b.level >= FLAT[frame] && b.rsi !== null && b.rsi >= 70;
export const isTrap = (b: Break, frame: Frame = "1D") => frame === "1D" && isHotEdge(b, frame);  // the weekly one did no worse
const breakSummary = (b: Break, frame: Frame) => `vượt cạnh ${b.way === "up" ? "trên" : "dưới"} ${frame === "1W" ? "tuần " : ""}${dmy(b.on).slice(0, 5)}${b.inside ? `, nay đã về ${b.way === "up" ? "dưới" : "trên"}` : ""}`;

export const donchianSummary = (c: Channel20, frame: Frame): string => [`${num(c.lower)} đến ${num(c.upper)}`, c.size && { narrow: "đang hẹp", usual: "rộng vừa phải", wide: "đang rộng" }[c.size],
  c.out && `${WORD[frame].newest.toLowerCase()} ${c.out === "up" ? "trên cạnh trên" : "dưới cạnh dưới"}`].filter(Boolean).join(" · ");

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-phan-ky-macd-tuan-design.md); fixed records, not worked out on the page.
export const NARROW_RECORD = "Kênh hẹp là hẹp hơn ít nhất 80% số tuần trong 2 năm trước. Đã đo 279 lần giá đóng cửa tuần vượt kênh hẹp lần đầu trong 20 tuần: sau 20 phiên hơn ngày thường khoảng 2,0 điểm % so với VN-Index, rõ; 46% số lần vẫn kém VN-Index. "
  + "Kết quả này không chắc: đổi số tuần của kênh hoặc mức hẹp thì phần lớn không còn rõ.";
export const MIDDLE_RECORD = "Đường giữa không phải chỗ đỡ: 2.862 lần giá chạm đường này khi MA50 trên MA200, sau 20 phiên kém ngày thường khoảng 0,9 điểm %, sau 60 phiên khoảng 1,4 điểm %, đều rõ. 53% số lần giá lên tới cạnh trên trước khi chạm cạnh dưới.";

// Measured 29/12/2026 the same way on the daily candles (same spec, "Khung Ngày").
export const DAY_RECORD = "Kênh hẹp là hẹp hơn ít nhất 80% số phiên trong 250 phiên trước. Đã đo trên VN100 từ 2016, so với ngày thường, đã trừ VN-Index. Vượt cạnh trên khi kênh hẹp, lần đầu trong 20 phiên: 1.149 lần, kém 1,1 điểm % sau 20 phiên và 2,7 sau 60 phiên, đều rõ, "
  + "ngược với bài và ngược với khung tuần; kênh 30 phiên cũng vậy, kênh 55 phiên thì không rõ. Vượt cạnh trên nói chung (2.536 lần) hay với khối lượng từ 1,5 lần (1.905 lần): không khác rõ.";
export const DAY_LOST = "Đóng cửa dưới cạnh dưới lần đầu trong 20 phiên: 2.465 lần, kém 0,9 điểm % sau 20 phiên (rõ), sau 60 phiên không rõ. Chạm đường giữa khi MA50 trên MA200 (8.043 lần): không khác rõ, nên đường giữa không phải chỗ đỡ.";

// Measured 30/12/2026 with first_outs() and big_body() of domain/donchian.py (spec 2026-12-28-song-elliott-design.md, Bài 14).
const CAME_BACK = {
  "1D": { up: { big: ["57%", "1.824"], small: ["71%", "808"], all: ["61%", "2.632"] }, down: { big: ["61%", "1.812"], small: ["69%", "770"], all: ["63%", "2.582"] } },
  "1W": { up: { big: ["57%", "396"], small: ["72%", "160"], all: ["62%", "556"] }, down: { big: ["67%", "351"], small: ["79%", "126"], all: ["70%", "477"] } },
} as const;
export function breakRecord(b: Break, frame: Frame = "1D"): string {
  const [share, n] = CAME_BACK[frame][b.way][b.body ?? "all"], candle = b.body ? ` với thân nến ${b.body === "big" ? "lớn" : "không lớn"}` : "";
  return `Đã đo trên VN100 từ 2016: vượt cạnh ${b.way === "up" ? "trên" : "dưới"}${candle} thì ${share} trong ${n} lần đóng cửa lại ${b.way === "up" ? "dưới" : "trên"} mức cũ trong 10 ${WORD[frame].unit} sau.`;
}
// Measured 30/12/2026 the same way (same spec, "Bài 16"): the lesson calls such a break a fifth wave, or one to wait on. A break down is not measured.
export function hotText(b: Break, frame: Frame = "1D"): string | null {
  if (!b.hot || b.way !== "up") return null;
  return frame === "1W" ? "Cuối tuần đó Stochastic ngày trên 80 (quá mua). Bài 16 nói giá sẽ lùi trước nên chờ, nhưng đo không thấy vậy: lùi từ 3% trong 10 phiên sau có ở 57% trong 270 lần, còn khi không quá mua là 56% trong 291 lần. Đây không phải lý do để chờ, cũng không phải lý do để mua."
    : "Lúc đó Stochastic tuần trên 80 (quá mua). Bài 16 nói đây dễ là phá vỡ giả, nhưng đo không thấy vậy: đóng cửa lại dưới mức cũ trong 10 phiên ở 53% trong 317 lần, còn khi không quá mua là 63% trong 2.315 lần. Đây không phải lý do để bỏ qua, cũng không phải lý do để mua: sau 20 và 60 phiên không khác ngày thường rõ.";
}
// Measured 30/12/2026 the same way (same spec, "Chuyên đề Donchian"); an index is told its RSI only.
const TRAP = " Nến thân lớn vượt cạnh nằm ngang lúc RSI từ 70: bài nói đây là bẫy, đừng mua, và số đo cùng chiều: 81 lần, kém ngày thường 3,3 điểm % sau 20 phiên so với VN-Index, rõ; sau 60 phiên không rõ. Khi RSI dưới 70 thì không kém. "
  + "Đừng nhầm với vượt đỉnh cũ lúc RSI từ 70, vốn hơn ngày thường; khi hai chuyện xảy ra cùng phiên (21 lần) thì không khác ngày thường rõ.";
const WEEK_HOT = " Nến thân lớn vượt cạnh nằm ngang lúc RSI tuần từ 70: bài nói đây là bẫy, nhưng đo ở khung Tuần không thấy vậy, nên đây không phải lý do để tránh. Các lần đó còn hơn ngày thường, nhưng mới có 25 lần và bỏ 3 lần tăng mạnh nhất thì sau 20 phiên phần hơn chỉ còn khoảng một nửa, nên cũng không phải lý do để mua. "
  + "Ở khung Ngày thì ngược lại: RSI ngày từ 70 lúc vượt cạnh ngang là dấu hiệu xấu.";
export function overText(b: Break, frame: Frame = "1D", index = false): string | null {
  if (b.rsi === null) return null;
  return `RSI ${frame === "1W" ? "tuần đó" : "hôm đó"} là ${b.rsi}.${isHotEdge(b, frame) && !index ? (frame === "1W" ? WEEK_HOT : TRAP) : ""}`;
}
// Weekly: measured 30/12/2026 over the 40 weeks after, a cross counted once in 4 weeks.
const WENT_ON = {
  "1D": { down: ["56% trong 7.317 lần, có 49% trong 20 phiên", "59%"], up: ["65% trong 7.433 lần, có 57% trong 20 phiên", "65%"] },
  "1W": { down: ["52% trong 1.968 lần, có 36% trong 10 tuần", "52%"], up: ["66% trong 1.939 lần, có 46% trong 10 tuần", "69%"] },
} as const;
export function middleText(m: Middle, frame: Frame = "1D", index = false): string {
  const down = m.way === "down", [share, chance] = WENT_ON[frame][m.way];
  return `${frame === "1W" ? "Tuần bắt đầu" : "Phiên"} ${dmy(m.on)} đóng cửa ${down ? "dưới" : "trên"} đường giữa ${num(m.middle)}.${index ? "" : ` Bài nói 99% giá sẽ đi tiếp tới ${down ? `cạnh dưới ${num(m.lower)}` : `cạnh trên ${num(m.upper)}`}; đo trên VN100 từ 2016 thì giá chạm cạnh đó trước cạnh kia ở ${share}. `
    + `Nến xáo trộn thứ tự cũng cho ${chance}, nên qua đường giữa không báo thêm được gì.`}`;
}
export const TRAP_RECORD = "Vượt cạnh ngang bằng nến thân lớn lúc RSI từ 70 (bài gọi là bẫy cạn quán tính): RSI càng cao thì kém càng nhiều, từ 7/2021 kém 3,7 điểm % sau 20 phiên, trước đó chưa rõ. Kết quả này là một trong nhiều cách đã thử và chỉ có 81 lần; bỏ điều kiện thân nến lớn thì đổi RSI nửa điểm là hết rõ. "
  + "Giá không quay xuống dưới cạnh ngay như bài nói: có ở 44% trong 80 lần trong 10 phiên sau, còn khi RSI dưới 70 là 58% trong 230 lần.";
export const LEVEL_RECORD = "Theo Elliott, Bài 14, nên chờ nến thân lớn vượt cạnh nằm ngang. App tính nằm ngang là từ 10 phiên, thân lớn là từ 1,5 lần trung bình 20 phiên trước và cùng chiều vượt, vì bài không cho số. Vượt cạnh trên như vậy: 318 lần, kém ngày thường 1,3 điểm % sau 20 phiên và 1,8 sau 60 phiên, "
  + "không rõ; từ 7/2021 kém 2,1 và 3,6, đều rõ, ngược bài. Đóng cửa dưới cạnh dưới nằm ngang (363 lần): kém 1,0 và 1,3, không rõ. Thân lớn ít quay lại hơn một phần vì đóng cửa xa cạnh hơn.";

// Measured 30/12/2026 the same way on the weekly candles (same spec, "Khung Tuần").
export const WEEK_LEVEL = "Vượt cạnh trên lần đầu trong 20 tuần: 560 lần, không khác ngày thường rõ. Theo Elliott, Bài 14, nên chờ nến thân lớn vượt cạnh nằm ngang; bài không cho số nên app tính nằm ngang là từ 4 tuần, thân lớn là từ 1,5 lần trung bình 20 tuần trước và cùng chiều vượt. "
  + "Vượt như vậy: 177 lần, hơn ngày thường 2,5 điểm % sau 20 phiên và 6,1 sau 60 phiên. Kết quả này không chắc: dời mốc chia đợt thì chỉ khoảng một nửa số cách thấy rõ, phần hơn chủ yếu ở lúc kênh hẹp, và chỉ tính từ 7/2021 thì không còn rõ (hơn 3,2 và 3,6). "
  + "Khung ngày thì ngược lại, vượt kiểu này kém ngày thường.";
export const WEEK_LOST = "Đóng cửa dưới cạnh dưới lần đầu trong 20 tuần: 484 lần, không khác ngày thường rõ, nên chưa thấy là báo giảm tiếp; từ 7/2021 còn hơn ngày thường 2,3 điểm % sau 20 phiên, rõ. Tỷ lệ đóng cửa lại phía bên kia mức cũ gần như do cách vẽ kênh: nến tuần xáo trộn thứ tự cũng cho 60% ở cạnh trên và 69% ở cạnh dưới, giá thật là 62% và 70%.";

const DONCHIAN_SHORT = { "1W": "vượt kênh hẹp thì tốt hơn thường sau 20 phiên nhưng không chắc; đường giữa không phải chỗ đỡ", "1D": "vượt kênh hẹp ở khung ngày thì kém hơn thường, ngược với bài; đường giữa không phải chỗ đỡ" };

/** The channel of the ticker on its weekly or daily chart; each chart's switch is remembered on this browser. */
export function useDonchian(symbol: string, frame: Frame | null) {
  const [shown, setShown] = useState<Record<Frame, boolean>>(() => ({ "1W": readShown("1W"), "1D": readShown("1D") }));
  const on = frame !== null && shown[frame];
  const key = on ? `${encodeURIComponent(symbol)}${frame === "1D" ? "?frame=1D" : ""}` : null;
  const [got, setGot] = useState<{ symbol: string; data: DonchianView | null } | null>(null);
  useEffect(() => {
    if (!key) return;
    let alive = true;
    api<DonchianView>(`trend/donchian/${key}`).then((data) => { if (alive) setGot({ symbol: key, data }); }, () => { if (alive) setGot({ symbol: key, data: null }); });
    return () => { alive = false; };
  }, [key]);
  const choose = (v: boolean) => { if (!frame) return; setShown((old) => ({ ...old, [frame]: v })); try { window.localStorage.setItem(KEY[frame], v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = key !== null && got?.symbol === key ? got : null;
  return { frame, on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, 28/12/2026) beside the weekly chart, 20 phiên beside the daily one (29/12/2026). Not a buy or sell signal. */
export function DonchianChannel({ donchian }: { donchian: ReturnType<typeof useDonchian> }) {
  const { on, data, failed } = donchian, c = data?.channel, frame = donchian.frame ?? "1W", unit = WORD[frame].unit;
  if (!on) return null;
  return (
    <ChartLine name={`Kênh Donchian 20 ${unit}`} label="Kênh Donchian" waiting={!data && !failed} testId="donchian"
      trouble={failed ? "Chưa tính được kênh." : data?.reason ? `${data.reason}.` : data && !c && `Chưa đủ 20 ${unit} đã xong.`}
      summary={c && [donchianSummary(c, frame), data.break && (data.break.ago > 0 || !c.out) && breakSummary(data.break, frame), data.break && !data.index && isTrap(data.break, frame) && `RSI ${data.break.rsi} lúc vượt cạnh ngang: kém hơn thường`].filter(Boolean).join(" · ")} short={data?.index ? NOT_FOR_INDEX : DONCHIAN_SHORT[frame]}>
      {c && <><p>{edgesText(c)} {sizeText(c, frame)}</p>{levelText(data.level, frame) && <p>{levelText(data.level, frame)}</p>}{outText(c, frame) && <p>{outText(c, frame)}</p>}
        {data.break && <p>{breakText(data.break, frame)}{!data.index && ` ${breakRecord(data.break, frame)}`}</p>}{data.break && overText(data.break, frame, data.index) && <p>{overText(data.break, frame, data.index)}</p>}{data.break && !data.index && !isTrap(data.break, frame) && hotText(data.break, frame) && <p>{hotText(data.break, frame)}</p>}
        {data.middle && <p>{middleText(data.middle, frame, data.index)}</p>}</>}
    </ChartLine>
  );
}

export function donchianNotes(data: DonchianView | null) {
  const day = data?.frame === "1D", unit = day ? "phiên" : "tuần";
  return data?.bar && data.channel ? <>
    {!data.index && <><p>{day ? DAY_RECORD : NARROW_RECORD}</p><p>{day ? DAY_LOST : MIDDLE_RECORD}</p>{day ? <><p>{LEVEL_RECORD}</p><p>{TRAP_RECORD}</p><p>{ONE_EVIDENCE}</p></> : <><p>{WEEK_LEVEL}</p><p>{WEEK_LOST}</p></>}</>}
    <p>Cạnh trên và cạnh dưới là giá cao nhất và thấp nhất 20 {unit}, kể cả râu nến, đến {unit} đã xong gần nhất ({!day && "bắt đầu "}{dmy(data.bar)}); nét đứt là đường giữa.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
