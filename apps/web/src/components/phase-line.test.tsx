import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { HourPhaseLine, PhaseLine, hourPhaseNotes, type PhaseNow, phaseNotes, phaseShort, phaseText } from "./phase-line";
import type { PullbackView } from "./pullback-line";

const phase = (side: PhaseNow["side"], step: PhaseNow["step"]): PhaseNow => ({ side, step, since: side && "2026-12-14", at: side && "2026-12-22", macd: side ?? "up", long: side ?? "down" });
const view = (p: PhaseNow | null, index = false): PullbackView => ({ symbol: "FPT", index, reason: null, bar: "2026-12-25", now: null, phase: p, neck: null, gaps: null });
const text = (d: PullbackView | null) => renderToStaticMarkup(<PhaseLine pullback={{ data: d }} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const noted = (d: PullbackView) => renderToStaticMarkup(<>{phaseNotes(d)}</>);

describe("Ba đường đồng pha", () => {
  it("tells the step of the lesson and since when", () => {
    expect(phaseText(phase("up", 1))).toBe("Bước 1: MACD và Stochastic dài cùng tăng từ ngày 14/12/2026, Stochastic ngắn chưa chỉnh ngược lại.");
    expect(phaseText(phase("up", 2))).toBe("Bước 2: MACD và Stochastic dài cùng tăng từ ngày 14/12/2026, Stochastic ngắn đang chỉnh từ ngày 22/12/2026.");
    expect(phaseText(phase("up", 3))).toBe("Bước 3: MACD và Stochastic dài cùng tăng từ ngày 14/12/2026, Stochastic ngắn đã chỉnh rồi cắt lên lại ngày 22/12/2026. Bài 17 gọi đây là lúc mua.");
    expect(phaseText(phase("down", 3))).toContain("cắt xuống lại ngày 22/12/2026. Bài 17 gọi đây là lúc bán.");
    expect(phaseText(phase(null, null))).toBe("Chưa đồng pha: MACD đang tăng, Stochastic dài đang giảm.");
  });
  it("tells how little was measured beside the third step, and nothing while the lines part", () => {
    expect(phaseShort(view(phase("up", 3)))).toBe("sau lúc mua của bài, giá chỉ hơn thường 0,6 đến 0,8 điểm %, và không còn rõ từ 7/2021");
    expect(phaseShort(view(phase("down", 3)))).toBe("sau lúc bán của bài, giá kém thường 0,5 đến 0,7 điểm %, và không còn rõ từ 7/2021");
    expect(phaseShort(view(phase("up", 1)))).toBe("mới đồng pha thì giá không khác thường");
    expect(phaseShort(view(phase("down", 1)))).toBeNull();
    expect(phaseShort(view(phase(null, null)))).toBeNull();
    expect(noted(view(phase("up", 3)))).toContain("2.477 lần");
    expect(noted(view(phase("up", 3)))).toContain("Không phải tín hiệu mua bán");
  });
  it("tells hours on hourly candles, without the daily record", () => {
    const at: PhaseNow = { ...phase("up", 3), since: "2026-12-24T10:00:00", at: "2026-12-25T13:00:00" }, data = { symbol: "FPT", index: false, reason: null, bar: "2026-12-25T14:00:00", phase: at };
    const told = renderToStaticMarkup(<HourPhaseLine hours={{ data, failed: false }} />);
    expect(told).toContain("cùng tăng từ lúc 10:00 ngày 24/12/2026");
    expect(told).toContain("bước 3 từ 13:00 25/12/2026");
    expect(told).toContain("chưa đo cho khung 1 giờ");
    expect(renderToStaticMarkup(<>{hourPhaseNotes(data)}</>)).not.toContain("2.477");
    expect(renderToStaticMarkup(<HourPhaseLine hours={{ data: null, failed: true }} />)).toContain("Chưa tính được");
  });
  it("tells no record for an index, and leaves waiting and failure to the line above", () => {
    expect(phaseShort(view(phase("up", 3), true))).toContain("chưa đo cho chỉ số");
    expect(noted(view(phase("up", 3), true))).not.toContain("2.477");
    expect(text(null)).toBe("");
    expect(text({ ...view(null), reason: "Nguồn lỗi" })).toBe("");
    expect(text(view(null))).toContain("Chưa đủ 34 phiên để tính MACD.");
    expect(text(view(phase("up", 2)))).toContain("Ba đường đồng pha");
  });
});
