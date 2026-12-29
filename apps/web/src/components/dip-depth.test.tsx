import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type Dip, DipNotes, dipDepth, dipMeasured, dipText } from "./dip-depth";

const dip = (over: Partial<Dip> = {}): Dip => ({ start: { t: "2026-09-01", price: 50 }, top: { t: "2026-10-01", price: 70 }, low: { t: "2026-10-12", price: 63 }, given: 0.35, gap: 0.045, gap_known: 0.05, sessions: 3, ...over });

describe("Nhịp lùi nông hay sâu (Elliott, Bài 05)", () => {
  it("names the depth by the two groups that were measured, and what lies between", () => {
    expect([0.382, 0.383, 0.567, 0.568].map((given) => dipDepth({ given }))).toEqual(["nông", "vừa", "vừa", "sâu"]);
  });
  it("tells the share given back and the way left to the old high", () => {
    expect(dipText(dip())).toBe("Nhịp lùi gần nhất: từ đỉnh 70,00 (01/10/2026) về 63,00 (12/10/2026), lùi 35% nhịp tăng trước (nông). Còn cách đỉnh cũ 4,5%.");
    expect(dipText(dip({ gap: 0 }))).toContain("Đang ngang đỉnh cũ.");
  });
  it("gives the record of the distance the price was at when the low became known", () => {
    expect(dipMeasured(dip())).toContain("lùi nông 62%, lùi vừa 56%, lùi sâu 40%");
    expect(dipMeasured(dip({ gap_known: 0.03 }))).toContain("lùi nông 62%, lùi vừa 56%, lùi sâu 40%");
    expect(dipMeasured(dip({ gap_known: 0.02 }))).toContain("nông hay sâu đều khoảng 80%");
    expect(dipMeasured(dip({ gap_known: 0.1 }))).toContain("lùi vừa 31%, lùi sâu 11%");
  });
  it("does not lend that record to a dip older than its 20 sessions", () => {
    expect(dipMeasured(dip({ sessions: 20 }))).toContain("62%");
    expect(dipMeasured(dip({ sessions: 21 }))).toBe("Đã 21 phiên từ khi biết đáy mà chưa có đỉnh mới; số đo chỉ nói về 20 phiên đầu.");
  });
  it("says in the notes that a quicker high is no better return", () => {
    expect(renderToStaticMarkup(<DipNotes />)).toContain("không hơn ngày thường rõ");
  });
});
