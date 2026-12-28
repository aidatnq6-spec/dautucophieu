import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ChartNotes, Short, shortRecord } from "./chart-notes";
import type { Rule } from "./rule-checks";

const rule = (verdict: Rule["verdict"], gap: number | null): Rule => {
  const h = { n: 1, windows: 1, median: 0, usual: 0, won: 0, usual_won: 0, gap, verdict };
  return { id: "x", lesson: "Bài 02", scope: "stocks", expect: "better", text: "x", h: { "20": h, "60": h }, verdict };
};

describe("Số đo và cách tính", () => {
  it("keeps one conclusion in words, and says when it goes against the lesson", () => {
    expect(shortRecord(rule("yes", 0.01), "20")).toBe("tốt hơn thường sau 20 phiên");
    expect(shortRecord(rule("opposite", -0.01), "60")).toBe("kém hơn thường sau 60 phiên, ngược với bài");
    expect(shortRecord(rule("none", -0.01), "20")).toBe("không khác thường rõ sau 20 phiên");
    expect([shortRecord(rule("few", null), "20"), shortRecord(null, "20")]).toEqual(["chưa đủ lần để kết luận", null]);
    expect(renderToStaticMarkup(<Short text={null} />)).toBe("");
  });
  it("is closed at first and names only the blocks that have something to tell", () => {
    const seen = renderToStaticMarkup(<ChartNotes notes={[["Nhịp chỉnh", <p key="a">một</p>], ["Phân kỳ RSI", null]]} />);
    expect(seen).toContain("<h3>Nhịp chỉnh</h3><p>một</p>");
    expect(seen).not.toContain("Phân kỳ RSI");
    expect(seen).not.toMatch(/<details[^>]* open/);
  });
});
