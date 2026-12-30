"use client";
import { type ReactNode, useMemo, useState } from "react";
import { Undo2, X } from "lucide-react";
import { type Check, type CountBar, type Pick, type Reading, type Shape, WAVE_LABELS, addPick, channelLines, countChecks, diagonalLines, finalChannel, FOURTH, fourthGuess, num, priceOf, readPicks, share, startWatch, temporaryChannel } from "../lib/wave-count";
import { type Structures, structureCheck } from "../lib/correction-count";
import { formatDecimal } from "../lib/format";
import type { At } from "./chart-drawings";
import { OVERLAY } from "./channel-overlay";
import { EntryRecord } from "./entry-record";
import { AlertButton, AlertNote, type Overlay, useLevelAlert } from "./swing-marks";

const dmy = (t: string) => t.split("-").reverse().join("/");
/** What is counted: its points' names, where it is kept, and the dashed lines drawn beside the waves. */
export type Counted = { key: string; labels: string[]; lines: (bars: CountBar[], picks: Pick[]) => { t: string; p: number }[][] };
const WAVES: Counted = { key: "trend-wave-count", labels: WAVE_LABELS, lines: (bars, picks) => [...diagonalLines(bars, picks), ...channelLines(bars, picks)] };
/** What a count keeps on this browser, by ticker; whoever reads it checks its shape. */
export const stored = <T,>(key: string): Record<string, T> => { try { const kept = JSON.parse(window.localStorage.getItem(key) ?? "{}"); return kept && typeof kept === "object" ? kept : {}; } catch { return {}; } };
export function store<T>(key: string, symbol: string, value: T | null) {
  try { const all = stored<T>(key); if (value === null) delete all[symbol]; else all[symbol] = value; window.localStorage.setItem(key, JSON.stringify(all)); } catch { /* not kept */ }
}
const SHAPE: Record<Shape, string> = { impulse: "khớp sóng đẩy", narrowing: "khớp sóng chéo thu hẹp", widening: "khớp sóng chéo mở rộng", none: "không khớp sóng đẩy, cũng không khớp sóng chéo" };
const LOOK = { ok: ["positive", "Đúng"], bad: ["negative", "Phạm"], off: ["", "Khác bài"], wait: ["muted", "Chờ"], info: ["muted", ""] } as const;

/** The owner's own count of the ticker shown, kept on this browser. `of` must be a constant. */
export function useWaveCount(symbol: string, bars: CountBar[] | null, of: Counted = WAVES) {
  const { key, labels, lines } = of;
  const [edited, setEdited] = useState<Record<string, Pick[]>>({});
  const [why, setWhy] = useState<{ symbol: string; text: string } | null>(null);
  const picks = useMemo(() => (bars ? readPicks(JSON.stringify(edited[symbol] ?? stored<Pick[]>(key)[symbol] ?? []), bars, labels) : []), [bars, edited, symbol, key, labels]);
  const keep = (next: Pick[]) => {
    setEdited((old) => ({ ...old, [symbol]: next }));
    setWhy(null);
    store(key, symbol, next.length > 0 ? next : null);
  };
  /** Whether the count now has all its points. */
  const add = (at: At): boolean => {
    const got = addPick(bars ?? [], picks, at, undefined, labels);
    if ("why" in got) { setWhy({ symbol, text: got.why }); return picks.length === labels.length; }
    keep(got.picks);
    return got.picks.length === labels.length;
  };
  const overlay = useMemo((): Overlay | null => {
    if (!bars || picks.length === 0) return null;
    const points = picks.map((p) => ({ t: p.t, p: priceOf(bars.find((b) => b.t === p.t)!, p.side) }));
    const dashed = lines(bars, picks).map((two, i) => ({ key: `wave-line-${i}`, color: OVERLAY.zone, width: 1 as const, style: 2 as const, points: two }));
    return { segments: [...points.slice(1).map((z, i) => ({ key: `wave-${i + 1}`, color: "var(--brand)", width: 2 as const, style: 0 as const, points: [points[i], z] })), ...dashed],
      markers: picks.map((p, i) => ({ time: p.t, position: p.side === "high" ? "aboveBar" : "belowBar", shape: p.side === "high" ? "arrowDown" : "arrowUp", color: "var(--brand)", text: labels[i] })) };
  }, [bars, picks, labels, lines]);
  return { picks, add, undo: () => keep(picks.slice(0, -1)), clear: () => keep([]), set: keep, why: why?.symbol === symbol ? why.text : null, overlay };
}

type CountProps = { count: ReturnType<typeof useWaveCount>; bars: CountBar[]; picking: boolean };

/** The box under the chart shared by the two counts: what to press next, the points, what the checks say. ask: more about a point, in the labels' order. */
export function CountFrame({ count, bars, picking, name, tool, labels, ask, checks, head, measured, children }: CountProps & { name: string; tool: string; labels: string[]; ask: string[]; checks: Check[]; head: ReactNode; measured: string; children?: ReactNode }) {
  const { picks, why, undo, clear } = count, n = picks.length;
  if (!picking && n === 0) return null;
  const side = n === 0 ? null : picks[n - 1].side === "low" ? "một đỉnh" : "một đáy", what = [side, ask[n]].filter(Boolean).join(", ");
  return (
    <div className="wave-count" role="group" aria-label={name}>
      <p>{head}</p>
      <p className="caption" role="status">{picking && n < labels.length && `Bấm vào điểm ${labels[n]}, ${what}. App lấy giá cao nhất hoặc thấp nhất trong 2 nến quanh chỗ bấm. Muốn cuộn biểu đồ thì bấm Con trỏ rồi quay lại ${tool}.`}</p>
      {why && <p className="errors" role="alert">{why}</p>}
      {n > 0 && <>
        <p className="caption">{picks.map((p, i) => `${labels[i]}: ${formatDecimal(String(priceOf(bars.find((b) => b.t === p.t)!, p.side)), 2)} (${dmy(p.t)})`).join(" · ")}</p>
        {checks.length > 0 && <ul aria-label="Kết quả kiểm tra">{checks.map((c) => <li key={c.id}>{LOOK[c.state][1] && <strong className={LOOK[c.state][0]}>{LOOK[c.state][1]}: </strong>}{c.text}</li>)}</ul>}
        {children}
        <p><button type="button" className="btn" onClick={undo}><Undo2 size={15} aria-hidden="true" />Bỏ điểm cuối</button>{" "}
          <button type="button" className="btn" onClick={clear}><X size={15} aria-hidden="true" />Xóa cách đếm</button></p>
        <p className="caption"><strong>Đã đo:</strong> {measured}. Chỉ kiểm tra số học, không phải tín hiệu mua bán.</p>
      </>}
    </div>
  );
}

/** The close that rules the count out, as the lessons have it: point 4 while wave 5 runs (Bài 07), point 0 after it (Bài 04). */
function StartWatch({ bars, picks, symbol, onAlert }: { bars: CountBar[]; picks: Pick[]; symbol: string; onAlert: () => void }) {
  const alert = useLevelAlert(`${symbol}-${picks.map((p) => p.t).join()}`, onAlert), watch = startWatch(bars, picks);
  if (!watch) return null;
  const { point, side, price, on } = watch, past = `${side === "below" ? "dưới" : "trên"} ${num(price)} (điểm ${point})`;
  const [done, ahead] = point === 4 ? ["cách đếm này không còn đúng", "cách đếm này không còn đúng; chưa tới mức đó thì chưa bị loại"]
    : ["5 sóng này không phải sóng 1 mà là sóng C của nhịp chỉnh", "5 sóng này không phải sóng 1"];
  return <>
    <p>{on ? `Đã đóng cửa ${past} ngày ${dmy(on)}: theo bài, ${done}.`
      : <>Đóng cửa {past} thì theo bài, {ahead}. <AlertButton alert={alert} symbol={symbol} side={side} price={price.toFixed(2)} /></>}</p>
    <AlertNote alert={alert} />
  </>;
}

/** Kênh tạm (Bài 08): what the lesson reads in the two lines, beside how often it was so on VN100. */
function TemporaryChannel({ bars, picks }: { bars: CountBar[]; picks: Pick[] }) {
  const channel = temporaryChannel(bars, picks);
  if (!channel) return null;
  const { rising, middle, edge, newer } = channel, word = rising ? "dưới" : "trên";
  if (newer) return <p>Kênh tạm: nến ngày {dmy(newer)} {rising ? "cao" : "thấp"} hơn điểm 3, sóng 3 còn chạy. Theo bài thì dời kênh theo {rising ? "đỉnh" : "đáy"} mới: bỏ điểm cuối rồi chọn lại điểm 3.</p>;
  const line = (name: string, { price, on }: { price: number; on: string | null }, says: string) =>
    <p>{name} ở nến mới nhất là {num(price)}, đổi theo từng phiên. {on ? `Đã đóng cửa ${word} đường này ngày ${dmy(on)}: ${says}.` : `Từ điểm 3 chưa đóng cửa ${word} đường này.`}</p>;
  return <>
    {line("Kênh tạm, đường giữa", middle, "bài coi là báo sớm sóng 4")}
    {line(`Kênh tạm, biên ${rising ? "dưới" : "trên"}`, edge, "bài coi là chắc chắn sóng 3 đã xong")}
    <p className="caption">{rising ? "Đã đo: sau khi đóng cửa dưới biên dưới, 52% đến 54% số lần giá vẫn lập đỉnh mới trước khi thủng điểm 2. Đây là lúc xem lại vị thế, chưa phải lý do để bán." : "Kênh tạm của sóng giảm chưa đo."}</p>
  </>;
}

// Bài 13: its table sends a simple second wave to a complex fourth; its MBB example leaves a flat second wave these two. Wave 2 may not be a triangle.
const OTHER = { zigzag: "là flat, tam giác hoặc W-X-Y", flat: "là zigzag hoặc tam giác", "W-X-Y": "không được là W-X-Y nữa" };
/** Sóng 4 theo bài (Bài 13): what the lesson reads in wave 2, where that breaks its own rule for wave 4, and how often it was so on VN100. */
function Fourth({ bars, picks, second }: { bars: CountBar[]; picks: Pick[]; second: Structures[2] }) {
  const guess = fourthGuess(bars, picks);
  if (!guess) return null;
  const { rising, back, depth, zone, limit, clash, days, before, quick } = guess;
  return <>
    <p>Sóng 4 theo bài, suy từ sóng 2: sóng 2 lùi {share(back)}, {depth === null ? "không nông cũng không sâu theo bài, nên không suy ra được sóng 4 nông hay sâu."
      : `${depth === "deep" ? "nông, nên sóng 4 phải sâu" : "sâu, nên sóng 4 phải nông"}: ${FOURTH[depth].map((v, i) => (i ? "đến " : "") + formatDecimal(String(v), 3)).join(" ")} lần sóng 3, từ ${num(zone![0])} ${rising ? "xuống" : "lên"} ${num(zone![1])}.`}
      {clash !== "none" && ` ${clash === "all" ? "Cả vùng" : "Một phần vùng"} này nằm trong vùng giá sóng 1 (từ ${num(limit)} trở ${rising ? "xuống" : "lên"}): sóng 4 tới đó thì phạm nguyên tắc của chính bài, trừ sóng chéo.`}</p>
    <p>Sóng 2 kéo dài {days} phiên, {quick ? "" : "không "}ngắn hơn sóng 1 ({before} phiên): bài cho sóng 4 {quick ? "lâu" : "nhanh"} hơn sóng 2.</p>
    {second && second !== "tam giác" && <p>Kết cấu: sóng 2 là {second}, nên theo bài sóng 4 {OTHER[second]}.</p>}
    <p className="caption">{rising ? `Đã đo: ${depth === "deep" ? "sau sóng 2 nông, chỉ 7% đến 12% số sóng 4 lùi từ 0,618 trở lên, nên đừng chờ mua ở vùng này; " : depth === "shallow" ? "sau sóng 2 sâu, 43% đến 46% số sóng 4 lùi tối đa 0,382, sau sóng 2 nông cũng 40% đến 54%; " : ""}${quick
      ? "sóng 2 ngắn hơn sóng 1 thì sóng 4 lâu hơn sóng 2 48% đến 52% số lần" : "sóng 2 không ngắn hơn sóng 1 thì sóng 4 nhanh hơn sóng 2 46% đến 59% số lần"}.` : "Cách suy này ở sóng giảm chưa đo."}</p>
  </>;
}

/** Kênh cuối (Bài 11): when price leaves the line 2-4; the lesson's two targets of wave 5 are told as measured, not as targets. */
function FinalChannel({ bars, picks }: { bars: CountBar[]; picks: Pick[] }) {
  const channel = finalChannel(bars, picks);
  if (!channel) return null;
  const { rising, base, middle, far, newer } = channel, word = rising ? "dưới" : "trên", last = picks.length - 1;
  if (newer) return <p>Kênh cuối: nến ngày {dmy(newer)} {rising ? "cao" : "thấp"} hơn điểm 5, sóng 5 còn chạy: bỏ điểm cuối rồi chọn lại điểm 5.</p>;
  return <>
    <p>Kênh cuối, đường 2-4 ở nến mới nhất là {num(base.price)}, đổi theo từng phiên. {base.on ? `Đã đóng cửa ${word} đường này ngày ${dmy(base.on)}: bài coi là 5 sóng đã xong${last === 4 ? `; nếu sóng 5 đã có ${rising ? "đỉnh" : "đáy"} thì bấm điểm 5` : ""}.` : `Từ điểm ${last} chưa đóng cửa ${word} đường này.`}</p>
    <p>Đường giữa {num(middle)}, biên {rising ? "trên" : "dưới"} {num(far)}: bài cho sóng 5 dừng ở một trong hai đường này; số đo không thấy vậy, đừng dùng làm giá mục tiêu.</p>
    <p className="caption">{rising ? `Đã đo${last === 4 ? " khi đã có điểm 5" : ""}: sau khi đóng cửa dưới đường 2-4, 39% đến 43% số lần giá vẫn lập đỉnh mới trước khi thủng điểm 4. Đây là lúc xem lại vị thế, chưa phải lý do để bán.` : "Kênh cuối của sóng giảm chưa đo."}</p>
  </>;
}

/** Kiểm tra cách đếm của bạn (28/12/2026): what the picked points break or keep. Checks arithmetic only; says nothing of the next wave. */
export function WaveCount({ count, bars, rsi, structures, picking, symbol, onAlert, children }: CountProps & { rsi: Reading[]; structures: Structures; symbol: string; onAlert: () => void; children?: ReactNode }) {
  const { picks } = count;
  const n = picks.length, { rising, broken, shape, checks } = countChecks(bars, picks, rsi);
  const alike = checks.some((c) => c.id === "alternate") ? structureCheck(structures) : null;
  const judged = checks.filter((c) => c.kind === "rule" && c.state !== "wait").length;
  return (
    <CountFrame count={count} bars={bars} picking={picking} name="Cách đếm của bạn" tool="Đếm sóng" labels={WAVE_LABELS} ask={["nơi sóng 1 bắt đầu"]} checks={alike ? [...checks, alike] : checks}
      head={<><strong>Cách đếm của bạn{n > 1 && (rising ? " (sóng tăng)" : " (sóng giảm)")}</strong>
        {n > 0 && <>: {shape ? <span className={shape === "none" ? "negative" : undefined}>{SHAPE[shape]}{broken > 0 && `, phạm ${broken} nguyên tắc`}</span> : broken > 0 ? <span className="negative">phạm {broken} nguyên tắc</span> : judged === 0 ? "chưa đủ điểm để xét nguyên tắc nào" : judged < 3 ? `chưa phạm nguyên tắc nào, còn ${3 - judged} nguyên tắc chờ thêm điểm` : "chưa phạm nguyên tắc nào"}</>}</>}
      measured="sau khi đủ 5 sóng, sóng đẩy hay sóng chéo, giá không khác ngày thường rõ; các tỷ lệ của bài không hơn tỷ lệ bất kỳ">
      <TemporaryChannel bars={bars} picks={picks} />
      <Fourth bars={bars} picks={picks} second={structures[2]} />
      <FinalChannel bars={bars} picks={picks} />
      <StartWatch bars={bars} picks={picks} symbol={symbol} onAlert={onAlert} />
      <EntryRecord kind={shape} rising={rising} />
      {children}
    </CountFrame>
  );
}
export function countNotes(picks: Pick[]) {
  return picks.length > 0 && <>
    <p>Bạn chọn điểm, app chỉ kiểm tra ba nguyên tắc của bài và so khối lượng; app không tự đếm và không đoán sóng tiếp theo. Độ dài sóng tính bằng giá, từ giá cao nhất, thấp nhất của nến. Khối lượng là trung bình một phiên của từng sóng, chỉ so
      khi đếm sóng tăng vì bảng của bài là cho 5 sóng tăng. Điểm ở nến mới nhất còn có thể đổi. Cách đếm được nhớ trên trình duyệt này.</p>
    <p>Vì sao cần thận trọng: trên VN100 từ 2016, trong 105 lần đủ 5 sóng đúng ba nguyên tắc (đảo chiều 10%), chỉ 5 lần ra cùng các điểm khi đổi mức đảo chiều sang 8% và 12%. Sau 89 lần đủ 5 sóng, giá 20 và 60 phiên tiếp theo không khác ngày
      thường rõ. Khối lượng đúng cả bảng của bài chỉ 8% số lần; sóng 2 lùi từ 70% đến 90% chỉ 12% số lần.</p>
    <p>Sóng đẩy hay sóng chéo (Bài 02): sóng 4 không chạm vùng giá sóng 1 thì xét là sóng đẩy; có chạm thì chỉ là sóng chéo khi sóng 1, 3, 5 ngắn dần (thu hẹp) hoặc dài dần (mở rộng), nét đứt là đường 1-3 và 2-4. App không xét được cấu
      trúc sóng con, nên khớp ở đây là khớp về giá, chưa phải đúng mọi điều kiện của bài. Khối lượng của sóng chéo so theo bảng riêng (Bài 06): giảm dần qua sóng 1, 3, 5 khi thu hẹp, tăng dần khi mở rộng. Trên VN100 từ 2016, đúng như vậy chỉ 29% đến 36% và 21%
      đến 30% số lần, nên khác bài ở đây là chuyện thường.</p>
    <p>Tỷ lệ đã đo (VN100 từ 2016, đảo chiều 10%): 49% số sóng 2 nằm gần 0,382; 0,5; 0,618, dời các mốc đi chỗ khác vẫn được 34% đến 47%. Sóng 3 gần 1,618; 2; 2,618; 3,618 lần sóng 1: 11%, dời đi được 10% đến 14%; 47% số sóng 3 ngắn hơn
      sóng 1. Khi sóng 3 mở rộng, sóng 5 dài gần bằng sóng 1 chỉ 14% số lần (76 lần).</p>
    <p>Sóng mở rộng (Bài 07): sóng dài nhất gấp từ 1,618 lần sóng dài nhì, tính theo giá như bài dặn. Các tỷ lệ của bài không đáng dùng làm giá mục tiêu: trên VN100 từ 2016 (đảo chiều 5%, 319 lần đủ 5 sóng), dời các mốc đi chỗ khác vẫn trúng ngang nhau. Trong
      các lần có sóng mở rộng, 72% là sóng 3, giá xáo trộn ngẫu nhiên cũng 72%, vì nguyên tắc sóng 3 không ngắn nhất đã loại bớt các cách đếm khác.</p>
    <p>Đóng cửa qua điểm 4 khi sóng 5 chưa xong (Bài 07) cũng chỉ là cách loại một cách đếm sai; đặt dừng lỗ ở đó thường xa giá, nên mỗi lần cắt lỗ nặng.</p>
    <p>Kênh tạm (Bài 08): khi điểm 3 là điểm cuối bạn chọn, nét đứt là đường qua điểm 1 và 3, đường song song qua điểm 2 và đường giữa, thẳng theo số nến và chỉ kẻ tới nến mới nhất. Bài nói thủng biên dưới là 100% hết sóng 3. Trên VN100 từ 2016 (đảo chiều 5%, 7%, 10%, tính
      theo giá đóng cửa), sau khi thủng đường giữa 62% đến 64% số lần giá vẫn lập đỉnh mới trước khi thủng đáy sóng 2, sau khi thủng biên dưới là 52% đến 54%; giá 20 và 60 phiên sau không khác ngày thường rõ. Các mốc Fibonacci của bài cho giá và cho ngày đảo chiều không hơn mốc bất
      kỳ, nên app không vẽ.</p>
    <p>Kênh cuối (Bài 11): từ điểm 4, nếu cách đếm còn hợp với sóng đẩy, nét đứt là đường qua điểm 2 và 4, đường song song qua điểm 3 và đường giữa. Bài nói sóng 2 nông, sóng 4 sâu thì sóng 5 dừng ở đường giữa, ngược lại thì tới biên. Trên VN100 từ 2016 (đảo chiều 5%, 7%, 10%), sóng 5
      dừng quanh đường giữa 12% đến 24% số lần (giá xáo trộn ngẫu nhiên 20% đến 23%), quanh biên 14% đến 22% (xáo trộn 13% đến 18%). Đóng cửa dưới đường 2-4 sau điểm 5: 236, 142 và 72 lần, 39%, 42% và 43% vẫn lập đỉnh mới trước khi thủng điểm 4; tính riêng theo khoảng cách tới hai mức
      đã được 36% đến 39%.</p>
    <p>Hoán đổi giữa sóng 2 và sóng 4 (Bài 05): coi là gần nhau khi độ sâu lệch dưới 10 điểm % và thời gian chưa gấp 1,5 lần; app chọn mức này vì bài không cho số. Đây không phải lý do để bỏ một cách đếm: trên
      VN100 từ 2016, 4% đến 8% số lần đủ 5 sóng giống nhau cả hai mặt, giá xáo trộn ngẫu nhiên cũng 5% đến 6%, và giá sau đó không khác rõ.</p>
    <p>Sóng 4 suy từ sóng 2 (Bài 13): khi điểm 3 là điểm cuối bạn chọn. Nông là sóng 2 lùi tối đa 0,5, sâu là từ 0,618, theo ví dụ và bảng của bài; nhanh là ngắn hơn sóng 1, app chọn vì bài không cho số. Trên VN100 từ 2016 (đảo chiều 5%, 7%, 10%), sau sóng 2 nông có 234, 139 và 63 sóng 4
      đúng nguyên tắc, 7%, 12% và 10% lùi từ 0,618 trở lên; giá xáo trộn ngẫu nhiên 8% đến 11%. Khi sóng 2 nông, cả vùng 0,618 đến 0,786 đã nằm trong vùng giá sóng 1 ở 61% đến 68% số lần. Sóng 2 ngắn hơn sóng 1 thì sóng 4 lâu hơn sóng 2 52%, 48% và 49%, giá xáo trộn 58% đến 62%.</p>
    <p>Hoán đổi về kết cấu (Bài 13): so tên của sóng 2 và sóng 4 bạn đã xét trong Đếm nhịp chỉnh; các kiểu flat tính là một, W-X-Y cần bạn chọn 3 sóng con cho cả sóng A và nhịp cuối. Trùng kiểu thì bài nói đang ở &quot;sóng 3 của sóng 3&quot;. Trên VN100 từ 2016 (đảo chiều 5%, 7%, 10%), 78%
      đến 81% số cặp nhịp chỉnh liền nhau trong nhịp tăng là cùng kiểu, phần lớn đều là flat, nên trùng kiểu là chuyện thường. Sau đó giá 20 và 60 phiên không hơn ngày thường rõ ở mức nào, nên trùng kiểu không phải lý do để mua.</p>
    <p>RSI ở các điểm (Bài 10): sóng 1, 3, 5 lấy RSI ngày cao nhất trong sóng, điểm 2, 4 lấy RSI thấp nhất trong 3 phiên quanh điểm. Bài đòi sóng 3 có RSI cao nhất và tới 80, đáy sóng 2 và 4 xấp xỉ nhau. App chỉ nêu số, không tính là phạm nguyên tắc: trên VN100 từ 2016 (đảo
      chiều 7% và 10%, 168 và 89 lần đủ 5 sóng), giá xáo trộn ngẫu nhiên cũng đạt các mức đó gần như vậy. Đáy sóng 2 và 4 thường lệch nhau 10,4 và 7,8 điểm, trên giá xáo trộn chỉ 7,5 và 6,4.</p>
    <p>Đóng cửa qua điểm 0 (Bài 04): trong 670 lần đủ 5 sóng tăng đúng ba nguyên tắc (VN100 từ 2016, đảo chiều 5%), 100 lần (15%) đóng cửa dưới điểm 0 trước khi có đỉnh mới. Đây là cách loại một cách đếm sai, không phải mức cắt lỗ.</p>
  </>;
}
