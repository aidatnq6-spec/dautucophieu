import { describe, expect, it } from "vitest";
import { type Fit, type Own, fitText, ownText } from "./strategy-styles";
import { percent } from "../lib/format";

const OWN: Own = { strategy: 3, traits: [], unknown: [], unpriced: [] };
const FIT: Fit = { rows: [], votes: { A: 0, B: 4, C: 1 }, known: 5, profiles: ["B"], strategies: [2, 1], target: [15, 20] };

describe("việc đang làm giống chiến lược nào", () => {
  it("names it, and what is still not known", () => {
    expect(ownText(OWN)).toBe("Việc bạn đang làm giống nhất chiến lược 3: cổ phiếu đầu ngành, tái cấu trúc linh hoạt.");
    expect(ownText({ ...OWN, unknown: ["mix"] })).toContain("Chưa biết tỷ trọng cổ phiếu nên kết quả có thể đổi.");
    expect(ownText({ ...OWN, strategy: null, unknown: ["size"] })).toBe("Chưa kết luận được bạn đang làm giống chiến lược nào. Chưa biết cỡ công ty.");
    expect(ownText({ ...OWN, strategy: null, unknown: ["stocks"] })).toContain("chưa nắm cổ phiếu nào");
    expect(ownText({ ...OWN, strategy: null, unknown: ["stocks"], unpriced: ["AAA"] })).toContain("chưa có giá");
  });
});

describe("nguồn lực theo bảng của bài", () => {
  it("names one investor, or the two it falls between", () => {
    expect(fitText(FIT)).toBe("Nguồn lực của bạn gần nhà đầu tư B của bài nhất (khớp 4/5 dữ kiện đã có): bài ưu tiên chiến lược 2 hoặc 1, lời kỳ vọng 15% đến 20% một năm.");
    expect(fitText({ ...FIT, votes: { A: 2, B: 0, C: 2 }, profiles: ["A", "C"], target: null })).toContain("nằm giữa nhà đầu tư A và C");
    expect(fitText({ ...FIT, profiles: [], known: 0 })).toContain("Chưa có dữ kiện");
  });
});

it("rounds a fall instead of cutting it", () => {
  expect([percent("0.4209"), percent("-0.0716"), percent("0.0005"), percent("0.0000")]).toEqual(["42,1%", "−7,2%", "0,1%", "0,0%"]);
});
