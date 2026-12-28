"use client";
import { CORRECTION_LABELS, type Kind, KIND_NAME, correctionChecks, isTriangle, triangleEntries, triangleLines } from "../lib/correction-count";
import type { CountBar, Pick } from "../lib/wave-count";
import { formatDecimal } from "../lib/format";
import { AlertButton, AlertNote, useLevelAlert } from "./swing-marks";
import { CountFrame, type Counted, type useWaveCount } from "./wave-count";

export const CORRECTION: Counted = { key: "trend-correction-count", labels: CORRECTION_LABELS, lines: triangleLines };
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
  const { side, line, top } = entry, word = side === "above" ? "trên" : "dưới";
  return <>
    <p>Điểm vào 1 của bài: đóng cửa {word} đường B-D{line.on ? `, đã có ngày ${dmy(line.on)}.` : `; ở nến mới nhất đường này là ${num(line.price)}, đổi theo từng phiên.`}</p>
    <p>Điểm vào 2 của bài: đóng cửa {word} điểm D ({num(top.price)}){top.on ? `, đã có ngày ${dmy(top.on)}.` : <>. <AlertButton alert={alert} symbol={symbol} side={side} price={top.price.toFixed(2)} /></>}</p>
    <AlertNote alert={alert} />
  </>;
}

/** Đếm nhịp chỉnh (28/12/2026): names the correction the owner picked by its prices. Finds none by itself; gives no price target. */
export function CorrectionCount({ count, bars, picking, symbol, onAlert }: { count: ReturnType<typeof useWaveCount>; bars: CountBar[]; picking: boolean; symbol: string; onAlert: () => void }) {
  const { picks } = count, { rising, kind, checks } = correctionChecks(bars, picks);
  return (
    <CountFrame count={count} bars={bars} picking={picking} name="Nhịp chỉnh của bạn" tool="Đếm nhịp chỉnh" labels={CORRECTION_LABELS} ask={ASK} checks={checks} measured={measuredOf(kind)}
      head={<><strong>Nhịp chỉnh của bạn{picks.length > 1 && (rising ? " (sau sóng tăng)" : " (sau sóng giảm)")}</strong>
        {picks.length > 0 && <>: {kind ? `${kind === "none" ? "" : "khớp "}${KIND_NAME[kind]}` : "chưa đủ điểm, cần tới điểm C"}</>}</>}>
      <Entries bars={bars} picks={picks} symbol={symbol} onAlert={onAlert} />
    </CountFrame>
  );
}

export function correctionNotes(picks: Pick[]) {
  return picks.length > 0 && <>
    <p>Bạn chọn điểm, app gọi tên theo tỷ lệ giá; không xét được sóng con (3-3-5, 5-3-5, 3-3-3-3-3) nên khớp ở đây chưa phải đúng mọi điều kiện của bài. Bài không cho giới hạn bằng số, đây là mức app chọn: flat khi B từ 0,9 lần A; tiêu chuẩn khi C
      lệch A tối đa 25%; chạy đà, mở rộng khi B quá điểm đầu sóng A; kéo dài khi C từ 2,618 lần A; zigzag khi B dưới 0,8 lần A và C qua điểm A; cạnh tam giác nằm ngang khi hai điểm lệch nhau tối đa 10% sóng A. Hai cạnh A-C và B-D kẻ tới nến mới
      nhất; bài bỏ qua sóng E khi kẻ.</p>
    <p>Đã đo trên VN100 từ 2016, các nhịp chỉnh trong nhịp tăng, đảo chiều 5%. Flat tiêu chuẩn: 49 lần, sau 20 phiên hơn ngày thường khoảng 6,2 điểm % so với VN-Index, sau 60 phiên không rõ; 12 lần trước giữa 2021 hơn 17,1 điểm %, 37 lần từ đó đến nay hơn 1,5 điểm % và không rõ. Flat chạy đà
      1.581 lần, flat mở rộng 290 lần, zigzag 299 lần: không khác ngày thường rõ. Sau zigzag, 46% về lại đỉnh cũ trước khi thủng đáy C, ngày bất kỳ với cùng khoảng cách là 45%.</p>
    <p>App không nêu giá mục tiêu của tam giác: 44% số lần tới nơi, ngày bất kỳ 39% (45 lần), và ở mức đảo chiều 10% thì kém ngày bất kỳ. Các mốc 1,236 đến 1,382 của sóng B, 1; 1,618; 2,618 của sóng C không hơn mốc bất kỳ.</p>
  </>;
}
