"use client";
import { useState } from "react";
import { CORRECTION_LABELS, type Corrected, type Inner, type KeptInner, type Kind, KIND_NAME, type Legs, type MacdPoint, correctedWave, correctionChecks, correctionLevels, correctionLines, type Aside, countInner, degreeCheck, innerChecks, isTriangle, readInner, swapWave, triangleEntries, triangleVolume, waveBefore } from "../lib/correction-count";
import { type CountBar, type Pick, share } from "../lib/wave-count";
import { formatDecimal } from "../lib/format";
import { EntryRecord } from "./entry-record";
import { AlertButton, AlertNote, useLevelAlert } from "./swing-marks";
import { CountFrame, type Counted, store, stored, type useWaveCount } from "./wave-count";

export const CORRECTION: Counted = { key: "trend-correction-count", labels: CORRECTION_LABELS, lines: correctionLines };
const ASK = ["nơi sóng trước nhịp chỉnh bắt đầu", "nơi sóng trước kết thúc", "nơi sóng A kết thúc", "nơi sóng B kết thúc", "nơi sóng C kết thúc", "nơi sóng D kết thúc (chỉ khi xét tam giác)", "nơi sóng E kết thúc"];
const dmy = (t: string) => t.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(v.toFixed(2), 2);

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 03); fixed records, not worked out on the page.
const SAME = "không khác ngày thường rõ";
export function measuredOf(kind: Kind | null): string {
  if (kind === "regular") return "flat tiêu chuẩn trong nhịp tăng hơn ngày thường sau 20 phiên, nhưng chỉ 49 lần và phần hơn đến từ 12 lần trước giữa 2021; từ đó đến nay (37 lần) không rõ";
  if (kind === "zigzag" || kind === "running" || kind === "expanded") return `sau ${KIND_NAME[kind]} trong nhịp tăng, giá ${SAME}`;
  if (kind === "elongated") return "flat kéo dài chưa đo riêng";
  if (isTriangle(kind)) return `phá lên khỏi tam giác thu hẹp thì giá ${SAME}, và rất ít lần (khoảng 30); các dạng tam giác khác chưa đo riêng`;
  return `phần lớn nhịp chỉnh có tên hay không có tên, giá sau đó ${SAME}`;
}

function Entries({ bars, picks, symbol, onAlert }: { bars: CountBar[]; picks: Pick[]; symbol: string; onAlert: () => void }) {
  const alert = useLevelAlert(`${symbol}-${picks.map((p) => p.t).join()}`, onAlert), entry = triangleEntries(bars, picks);
  if (!entry) return null;
  const { ratio, before } = triangleVolume(bars, picks)!, five = before ? `5 phiên trước ngày ${dmy(before)}` : "5 phiên gần nhất";
  const { side, line, top } = entry, word = side === "above" ? "trên" : "dưới";
  return <>
    <p>Điểm vào 1 của bài: đóng cửa {word} đường B-D{line.on ? `, đã có ngày ${dmy(line.on)}.` : `; ở nến mới nhất đường này là ${num(line.price)}, đổi theo từng phiên.`}</p>
    <p>Điểm vào 2 của bài: đóng cửa {word} điểm D ({num(top.price)}){top.on ? `, đã có ngày ${dmy(top.on)}.` : <>. <AlertButton alert={alert} symbol={symbol} side={side} price={top.price.toFixed(2)} /></>}</p>
    <p>{ratio === null ? `Chưa đủ 50 phiên có khối lượng để so ${five}.` : `Khối lượng ${five} bằng ${share(ratio)} trung bình 50 phiên; bài: cạn dần ở cuối tam giác.`}</p>
    <AlertNote alert={alert} />
  </>;
}

// Measured 29/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 11).
const CONFIRMED = "vượt đường giữa hay vượt đỉnh B, giá 20 và 60 phiên sau đều không khác ngày thường rõ, nên chờ xác nhận không phải lý do để mua tối đa";

/** Ba mốc của nhịp chỉnh (Bài 11): what the lesson reads in each level, with an alert at B, the only one that does not move. */
function Levels({ bars, picks, symbol, onAlert }: { bars: CountBar[]; picks: Pick[]; symbol: string; onAlert: () => void }) {
  const alert = useLevelAlert(`${symbol}-${picks.map((p) => p.t).join()}`, onAlert), levels = correctionLevels(bars, picks);
  if (!levels) return null;
  const { side, first, middle, edge, top, lost } = levels, rising = side === "above", word = rising ? "trên" : "dưới";
  const line = (name: string, says: string, entry: { price: number; on: string | null }) =>
    <p>{name} ({says}): đóng cửa {word} đường này{entry.on ? `, đã có ngày ${dmy(entry.on)}.` : lost ? ", chưa có." : `; ở nến mới nhất là ${num(entry.price)}, đổi theo từng phiên.`}</p>;
  return <>
    {middle && line("Đường giữa kênh", "bài: chỉ theo dõi", middle)}
    {edge && line(`Biên ${rising ? "trên" : "dưới"} kênh`, "bài: lệnh nhỏ", edge)}
    <p>{rising ? "Đỉnh" : "Đáy"} B (bài: xác nhận): đóng cửa {word} {num(top.price)}{top.on ? `, đã có ngày ${dmy(top.on)}.` : lost ? ", chưa có." : <>. <AlertButton alert={alert} symbol={symbol} side={side} price={top.price.toFixed(2)} /></>}</p>
    {lost && <p>Đã đóng cửa {rising ? "dưới" : "trên"} điểm C ngày {dmy(lost)}: nhịp chỉnh chưa xong ở C, các mốc trên không còn dùng; xem lại điểm C.</p>}
    {!middle && <p>Flat tiêu chuẩn đi ngang nên bài không vẽ kênh, chỉ chờ {rising ? "đỉnh" : "đáy"} B.</p>}
    {edge && first === "top" && <p>B đã qua điểm 1 nên kênh dốc theo sóng trước: giá luôn qua B trước hoặc cùng lúc với biên kênh, ngược thứ tự bài nêu.</p>}
    <p className="caption">{rising ? `Đã đo: ${CONFIRMED}.` : "Các mốc sau sóng giảm chưa đo."}</p>
    <AlertNote alert={alert} />
  </>;
}

const INNER = "trend-correction-inner";
/** The inner waves the owner counted in the waves of a correction (Bài 13), kept on this browser. */
export function useInnerCount(symbol: string) {
  const [edited, setEdited] = useState<Record<string, KeptInner>>({});
  const kept = edited[symbol] ?? stored<KeptInner>(INNER)[symbol] ?? {};
  const choose = (picks: Pick[], wave: keyof Inner, legs: Legs | null) => {
    const next = countInner(kept, picks, wave, legs);
    setEdited((old) => ({ ...old, [symbol]: next }));
    store(INNER, symbol, Object.keys(next).length > 0 ? next : null);
  };
  return { kept, choose };
}

const ASIDE = "trend-correction-aside";
/** The correction of wave 2 while wave 4 is looked at, and the other way round (Bài 13), kept on this browser. */
export function useAside(symbol: string) {
  const [edited, setEdited] = useState<Record<string, Aside>>({});
  const put = (next: Aside) => { setEdited((old) => ({ ...old, [symbol]: next })); store(ASIDE, symbol, Object.keys(next).length > 0 ? next : null); };
  return { aside: edited[symbol] ?? stored<Aside>(ASIDE)[symbol] ?? {}, put };
}

/** Bài 13: asks how many inner waves A and the last wave have; the app does not count them. A second press takes the answer back. */
function InnerWaves({ picks, rising, inner, choose }: { picks: Pick[]; rising: boolean; inner: Inner; choose: (wave: keyof Inner, legs: Legs | null) => void }) {
  if (picks.length < 3) return null;
  const ask = (wave: keyof Inner, name: string) =>
    <p role="group" aria-label={`Số sóng con của ${name}`}>Bạn đếm {name} có mấy sóng con?{" "}
      {([3, 5] as const).map((legs) => <span key={legs}><button type="button" className={`btn ${inner[wave] === legs ? "primary" : ""}`} aria-pressed={inner[wave] === legs}
        onClick={() => choose(wave, inner[wave] === legs ? null : legs)}>{legs} sóng con</button>{" "}</span>)}</p>;
  return <>
    {ask("a", "sóng A")}
    {picks.length === 5 && ask("last", "nhịp cuối (B đến C)")}
    {inner.a === 5 && picks.length < 5 && <p className="caption">Bài: nhịp đầu có 5 sóng con mới là sóng A, bắt buộc còn sóng B và C. {rising ? "Đã đo: 53% đến 68% số lần giá lập đỉnh mới mà không đóng cửa dưới điểm A, giá xáo trộn ngẫu nhiên cũng 57% đến 66%, nên sóng C không chắc sẽ đến." : "Sau sóng giảm chưa đo."}</p>}
  </>;
}

/** Bài 09: takes the wave before wave 2 or 4 of Đếm sóng to Đếm nhịp chỉnh, whose own points it replaces unless they are of that wave already. The correction of
 * the other wave is put aside and comes back with its button (Bài 13). */
export function CorrectWave({ bars, waves, correction, kept, onStart }: { bars: CountBar[]; waves: Pick[]; kept: ReturnType<typeof useAside>; correction: ReturnType<typeof useWaveCount>; onStart: (done: boolean) => void }) {
  const now = correctedWave(waves, correction.picks), offered = ([2, 4] as const).filter((wave) => waveBefore(waves, wave));
  if (offered.length === 0) return null;
  const go = (wave: Corrected, button: HTMLElement) => {
    const next = swapWave(bars, waves, correction.picks, kept.aside, wave);
    if (now !== wave) { correction.set(next.picks); kept.put(next.aside); }
    onStart(next.picks.length === CORRECTION_LABELS.length);
    button.closest(".tb-chart")?.querySelector(".tb-canvas")?.scrollIntoView({ block: "center" });  // the next press is on the chart above
  };
  return <p>{offered.map((wave) => <span key={wave}><button type="button" className="btn" onClick={(e) => go(wave, e.currentTarget)}>Xét sóng {wave} trong Đếm nhịp chỉnh{now !== wave && correction.picks.length > 0 && (now ? ` (sóng ${now} được giữ lại)` : " (thay nhịp chỉnh đang đếm)")}</button>{" "}</span>)}</p>;
}

/** Đếm nhịp chỉnh (28/12/2026): names the correction the owner picked by its prices. Finds none by itself; gives no price target. */
export function CorrectionCount({ count, inner, waves, bars, macd, picking, symbol, onAlert }: { count: ReturnType<typeof useWaveCount>; inner: ReturnType<typeof useInnerCount>; waves: Pick[]; bars: CountBar[]; macd?: MacdPoint[]; picking: boolean; symbol: string; onAlert: () => void }) {
  const { picks } = count, wave = correctedWave(waves, picks), degree = degreeCheck(bars, picks, wave, macd), { rising, kind, checks } = correctionChecks(bars, picks, wave), legs = readInner(inner.kept, picks);
  return (
    <CountFrame count={count} bars={bars} picking={picking} name="Nhịp chỉnh của bạn" tool="Đếm nhịp chỉnh" labels={CORRECTION_LABELS} ask={ASK} checks={[...checks, ...(degree ? [degree] : []), ...innerChecks(bars, picks, legs)]} measured={measuredOf(kind)}
      head={<><strong>Nhịp chỉnh của bạn{picks.length > 1 && ` (${wave ? `sóng ${wave} trong Đếm sóng, ` : ""}sau sóng ${rising ? "tăng" : "giảm"})`}</strong>
        {picks.length > 0 && <>: {kind ? `${kind === "none" ? "" : "khớp "}${KIND_NAME[kind]}` : "chưa đủ điểm, cần tới điểm C"}</>}</>}>
      <InnerWaves picks={picks} rising={rising} inner={legs} choose={(wave, n) => inner.choose(picks, wave, n)} />
      <Entries bars={bars} picks={picks} symbol={symbol} onAlert={onAlert} />
      <Levels bars={bars} picks={picks} symbol={symbol} onAlert={onAlert} />
      <EntryRecord kind={kind} rising={rising} />
    </CountFrame>
  );
}

export function correctionNotes(picks: Pick[], bars: CountBar[]) {
  const { rising, kind } = correctionChecks(bars, picks);
  return picks.length > 0 && <>
    <p>Bạn chọn điểm, app gọi tên theo tỷ lệ giá; sóng con (3-3-5, 5-3-5, 3-3-3-3-3) thì app không tự đếm, nên khớp ở đây chưa phải đúng mọi điều kiện của bài. Bài không cho giới hạn bằng số, đây là mức app chọn: flat khi B từ 0,9 lần A; tiêu chuẩn khi C
      lệch A tối đa 25%; chạy đà, mở rộng khi B quá điểm đầu sóng A; kéo dài khi C từ 2,618 lần A; zigzag khi B dưới 0,8 lần A và C qua điểm A; cạnh tam giác nằm ngang khi hai điểm lệch nhau tối đa 10% sóng A. Hai cạnh A-C và B-D kẻ tới nến mới
      nhất; bài bỏ qua sóng E khi kẻ.</p>
    <p>Đã đo trên VN100 từ 2016, các nhịp chỉnh trong nhịp tăng, đảo chiều 5%. Flat tiêu chuẩn: 49 lần, sau 20 phiên hơn ngày thường khoảng 6,2 điểm % so với VN-Index, sau 60 phiên không rõ; 12 lần trước giữa 2021 hơn 17,1 điểm %, 37 lần từ đó đến nay hơn 1,5 điểm % và không rõ. Flat chạy đà
      1.581 lần, flat mở rộng 290 lần, zigzag 299 lần: không khác ngày thường rõ. Sau zigzag, 46% về lại đỉnh cũ trước khi thủng đáy C, ngày bất kỳ với cùng khoảng cách là 45%.</p>
    {picks.length === 5 && kind !== null && kind !== "none" && !isTriangle(kind) && <p>Ba mốc của nhịp chỉnh (Bài 11): kênh kẻ qua điểm 1 và B, song song qua A, thẳng theo số nến tới nến mới nhất. Trên VN100 từ 2016 (nhịp chỉnh sau nhịp tăng, đảo chiều 5%), đóng cửa qua đường giữa 1.438 lần và qua đỉnh B 1.519 lần:
      sau 20 phiên đều hơn ngày thường 0,2 điểm %, sau 60 phiên +0,6 và −0,2, không khoảng nào rõ; ở mức đảo chiều 7% và 10% cũng vậy. Khi vượt đỉnh B giá đã cao hơn đáy C khoảng 11%. Bài còn nêu nhân đôi kênh khi sóng C kéo dài, nhưng không nói rõ khi nào dùng mức nào, nên app không vẽ.</p>}
    <p>Cấp độ (Bài 15): bài nêu cấp tuần kéo dài ít nhất 5 đến 8 tuần và MACD ngày cắt Signal ít nhất 2 nhịp, cấp ngày thì ngắn hơn và cắt 1 nhịp. App lấy từ 25 phiên và từ 2 lần cắt, tính từ sau điểm 1 tới điểm cuối bạn chọn. Trên VN100 từ 2016 (nhịp chỉnh sau nhịp tăng, đảo chiều 10%), 66% số nhịp từ 25 phiên
      có từ 2 lần cắt, nhịp dưới 15 phiên chỉ 2%; 13% số nhịp có hai dấu hiệu không cùng chiều. Hai dấu hiệu phần lớn cùng nói một điều là nhịp dài hay ngắn. Bài nói nhịp nhỏ sau nhịp lớn là lúc sóng 3 mở rộng; đã đo chỉ có 17 đến 33 lần, giá sau đó không khác ngày thường rõ, nên cấp độ chỉ để gán nhãn.</p>
    <p>Số sóng con (Bài 13): bạn tự đếm, app chỉ đối chiếu. Sóng A có 3 sóng con thì loại zigzag, 5 thì chỉ còn zigzag; nhịp cuối 5 sóng là A-B-C, 3 sóng là W-X-Y. App không đếm hộ vì trên VN100 từ 2016 (đảo chiều 5%, 7%, 10%), đổi cỡ sóng con từ 0,3 lên 0,5 mức đảo chiều thì 64%, 71% và 76% số nhãn 3 hoặc 5
      bị đổi; nhịp cuối 3 hay 5 sóng con thì giá sau đó cũng không khác rõ. Vì vậy đây là cách loại một cách đếm sai, không phải tín hiệu. Câu trả lời được nhớ theo hai đầu của sóng, dời điểm thì phải chọn lại.</p>
    <p>App không nêu giá mục tiêu của tam giác: 44% số lần tới nơi, ngày bất kỳ 39% (45 lần), và ở mức đảo chiều 10% thì kém ngày bất kỳ. Các mốc 1,236 đến 1,382 của sóng B, 1; 1,618; 2,618 của sóng C không hơn mốc bất kỳ.</p>
    <p>Ba điều kiện (Bài 09): bài chỉ cho số cho độ sâu (từ 1/3 sóng trước); thời gian thì app so với độ dài sóng trước, tính tới điểm cuối bạn chọn. Đủ kết cấu mà thiếu cả hai thì bài nói phải mở rộng. Trên VN100 từ 2016 (nhịp chỉnh sau nhịp tăng, đảo chiều 5%), nhịp lùi dưới 1/3 và
      ngắn hơn nhịp tăng thủng đáy trước khi có đỉnh mới 54 trong 290 lần (19%), nhịp lùi từ 1/3 là 966 trong 2.953 lần (33%); giá xáo trộn ngẫu nhiên cho 20% và 31%, và giá 20, 60 phiên sau không khác ngày thường rõ.</p>
    {isTriangle(kind) && <p>Khối lượng các sóng A đến E (Bài 09): trong 329 tam giác thu hẹp trên VN100 từ 2016 (đảo chiều 5%), sóng E có khối lượng thấp nhất 35% số lần, giảm dần đủ A đến E 7%; giá xáo trộn ngẫu nhiên là 24% và 1%. E thấp nhất hay không, giá sau đó không khác rõ, nên khác bài ở
      đây là chuyện thường.</p>}
    {isTriangle(kind) && <p>Tam giác ở sóng 2 (Bài 09): bài cấm, nhưng số đo cho thấy đây là quy ước gọi tên. Trên VN100 từ 2016 (đảo chiều 5%), hình tam giác
      xuất hiện ở 2,1% số nhịp chỉnh mở đầu từ một đáy mới, nơi sóng 2 đứng (77 trong 3.618), và 2,5% ở các nhịp chỉnh khác (114 trong 4.520). App biết sóng 2 hay sóng 4 khi hai điểm đầu ở đây trùng với hai điểm trong Đếm sóng.</p>}
    {isTriangle(kind) && <p>Khối lượng cuối tam giác (Bài 04): 50 phiên gồm cả 5 phiên kia; đã đóng cửa qua đường B-D thì tính ngay trước ngày đó.{kind === "contracting" && rising && " Đã đo trên VN100 từ 2016: tam giác thu hẹp có khối lượng 5 phiên dưới 80% trung bình 50 phiên rồi phá lên chỉ có 15 lần, giá sau đó chưa khác ngày thường rõ."}</p>}
  </>;
}
