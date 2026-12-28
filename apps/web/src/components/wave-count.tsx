"use client";
import { useMemo, useState } from "react";
import { Undo2, X } from "lucide-react";
import { type CountBar, POINTS, type Pick, type Shape, addPick, countChecks, diagonalLines, priceOf, readPicks } from "../lib/wave-count";
import { formatDecimal } from "../lib/format";
import type { At } from "./chart-drawings";
import { OVERLAY } from "./channel-overlay";
import type { Overlay } from "./swing-marks";

const KEY = "trend-wave-count";
const dmy = (t: string) => t.split("-").reverse().join("/");
const stored = (): Record<string, Pick[]> => { try { const kept = JSON.parse(window.localStorage.getItem(KEY) ?? "{}"); return kept && typeof kept === "object" ? kept : {}; } catch { return {}; } };
const SHAPE: Record<Shape, string> = { impulse: "khớp sóng đẩy", narrowing: "khớp sóng chéo thu hẹp", widening: "khớp sóng chéo mở rộng", none: "không khớp sóng đẩy, cũng không khớp sóng chéo" };
const LOOK = { ok: ["positive", "Đúng"], bad: ["negative", "Phạm"], off: ["", "Khác bài"], wait: ["muted", "Chờ"], info: ["muted", ""] } as const;

/** The owner's own count of the ticker shown, kept on this browser. */
export function useWaveCount(symbol: string, bars: CountBar[] | null) {
  const [edited, setEdited] = useState<Record<string, Pick[]>>({});
  const [why, setWhy] = useState<{ symbol: string; text: string } | null>(null);
  const picks = useMemo(() => (bars ? readPicks(JSON.stringify(edited[symbol] ?? stored()[symbol] ?? []), bars) : []), [bars, edited, symbol]);
  const keep = (next: Pick[]) => {
    setEdited((old) => ({ ...old, [symbol]: next }));
    setWhy(null);
    try { const all = stored(); if (next.length > 0) all[symbol] = next; else delete all[symbol]; window.localStorage.setItem(KEY, JSON.stringify(all)); } catch { /* not kept */ }
  };
  const add = (at: At): number => {
    const got = addPick(bars ?? [], picks, at);
    if ("why" in got) { setWhy({ symbol, text: got.why }); return picks.length; }
    keep(got.picks);
    return got.picks.length;
  };
  const overlay = useMemo((): Overlay | null => {
    if (!bars || picks.length === 0) return null;
    const points = picks.map((p) => ({ t: p.t, p: priceOf(bars.find((b) => b.t === p.t)!, p.side) }));
    const lines = diagonalLines(bars, picks).map((two, i) => ({ key: `wave-line-${i}`, color: OVERLAY.zone, width: 1 as const, style: 2 as const, points: two }));
    return { segments: [...points.slice(1).map((z, i) => ({ key: `wave-${i + 1}`, color: "var(--brand)", width: 2 as const, style: 0 as const, points: [points[i], z] })), ...lines],
      markers: picks.map((p, i) => ({ time: p.t, position: p.side === "high" ? "aboveBar" : "belowBar", shape: p.side === "high" ? "arrowDown" : "arrowUp", color: "var(--brand)", text: String(i) })) };
  }, [bars, picks]);
  return { picks, add, undo: () => keep(picks.slice(0, -1)), clear: () => keep([]), why: why?.symbol === symbol ? why.text : null, overlay };
}

/** Kiểm tra cách đếm của bạn (28/12/2026): what the picked points break or keep. Checks arithmetic only; says nothing of the next wave. */
export function WaveCount({ count, bars, picking }: { count: ReturnType<typeof useWaveCount>; bars: CountBar[]; picking: boolean }) {
  const { picks, why, undo, clear } = count;
  if (!picking && picks.length === 0) return null;
  const n = picks.length, { rising, broken, shape, checks } = countChecks(bars, picks);
  const next = picks.at(-1)?.side === "low" ? "đỉnh" : "đáy", judged = checks.filter((c) => c.kind === "rule" && c.state !== "wait").length;
  return (
    <div className="wave-count" role="group" aria-label="Cách đếm của bạn">
      <p><strong>Cách đếm của bạn{n > 1 && (rising ? " (sóng tăng)" : " (sóng giảm)")}</strong>
        {n > 0 && <>: {shape ? <span className={shape === "none" ? "negative" : undefined}>{SHAPE[shape]}{broken > 0 && `, phạm ${broken} nguyên tắc`}</span> : broken > 0 ? <span className="negative">phạm {broken} nguyên tắc</span> : judged === 0 ? "chưa đủ điểm để xét nguyên tắc nào" : judged < 3 ? `chưa phạm nguyên tắc nào, còn ${3 - judged} nguyên tắc chờ thêm điểm` : "chưa phạm nguyên tắc nào"}</>}</p>
      <p className="caption" role="status">{picking && (n === 0 ? "Bấm vào điểm 0, nơi sóng 1 bắt đầu. " : n < POINTS ? `Bấm vào điểm ${n}, một ${next}. ` : "")}
        {picking && n < POINTS && "App lấy giá cao nhất hoặc thấp nhất trong 2 nến quanh chỗ bấm. Muốn cuộn biểu đồ thì bấm Con trỏ rồi quay lại Đếm sóng."}</p>
      {why && <p className="errors" role="alert">{why}</p>}
      {n > 0 && <>
        <p className="caption">{picks.map((p, i) => `${i}: ${formatDecimal(String(priceOf(bars.find((b) => b.t === p.t)!, p.side)), 2)} (${dmy(p.t)})`).join(" · ")}</p>
        {n > 1 && <ul aria-label="Kết quả kiểm tra">{checks.map((c) => <li key={c.id}>{LOOK[c.state][1] && <strong className={LOOK[c.state][0]}>{LOOK[c.state][1]}: </strong>}{c.text}</li>)}</ul>}
        <p><button type="button" className="btn" onClick={undo}><Undo2 size={15} aria-hidden="true" />Bỏ điểm cuối</button>{" "}
          <button type="button" className="btn" onClick={clear}><X size={15} aria-hidden="true" />Xóa cách đếm</button></p>
        <p className="caption"><strong>Đã đo:</strong> sau khi đủ 5 sóng, sóng đẩy hay sóng chéo, giá không khác ngày thường rõ; các tỷ lệ của bài không hơn tỷ lệ bất kỳ. Chỉ kiểm tra số học, không phải tín hiệu mua bán.</p>
      </>}
    </div>
  );
}

export function countNotes(picks: Pick[]) {
  return picks.length > 0 && <>
    <p>Bạn chọn điểm, app chỉ kiểm tra ba nguyên tắc của bài và so khối lượng; app không tự đếm và không đoán sóng tiếp theo. Độ dài sóng tính bằng giá, từ giá cao nhất, thấp nhất của nến. Khối lượng là trung bình một phiên của từng sóng, chỉ so
      khi đếm sóng tăng vì bảng của bài là cho 5 sóng tăng. Điểm ở nến mới nhất còn có thể đổi. Cách đếm được nhớ trên trình duyệt này.</p>
    <p>Vì sao cần thận trọng: trên VN100 từ 2016, trong 105 lần đủ 5 sóng đúng ba nguyên tắc (đảo chiều 10%), chỉ 5 lần ra cùng các điểm khi đổi mức đảo chiều sang 8% và 12%. Sau 89 lần đủ 5 sóng, giá 20 và 60 phiên tiếp theo không khác ngày
      thường rõ. Khối lượng đúng cả bảng của bài chỉ 8% số lần; sóng 2 lùi từ 70% đến 90% chỉ 12% số lần.</p>
    <p>Sóng đẩy hay sóng chéo (Bài 02): sóng 4 không chạm vùng giá sóng 1 thì xét là sóng đẩy; có chạm thì chỉ là sóng chéo khi sóng 1, 3, 5 ngắn dần (thu hẹp) hoặc dài dần (mở rộng), nét đứt là đường 1-3 và 2-4. App không xét được cấu
      trúc sóng con, nên khớp ở đây là khớp về giá, chưa phải đúng mọi điều kiện của bài.</p>
    <p>Tỷ lệ đã đo (VN100 từ 2016, đảo chiều 10%): 49% số sóng 2 nằm gần 0,382; 0,5; 0,618, dời các mốc đi chỗ khác vẫn được 34% đến 47%. Sóng 3 gần 1,618; 2; 2,618; 3,618 lần sóng 1: 11%, dời đi được 10% đến 14%; 47% số sóng 3 ngắn hơn
      sóng 1. Khi sóng 3 mở rộng, sóng 5 dài gần bằng sóng 1 chỉ 14% số lần (76 lần).</p>
  </>;
}
