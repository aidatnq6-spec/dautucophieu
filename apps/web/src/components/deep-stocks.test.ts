import { describe, expect, it } from "vitest";
import { deepRecord, tickerText, type DeepView } from "./deep-stocks";

const g = (group: "under30" | "from30" | "from50", median: number, loss30: number) => ({ group, buys: 100, median, up50: 0.2, loss30 });
const view = (v: Partial<DeepView>) => ({ once: { days: 9, groups: [g("under30", 0.1468, 0.1306), g("from30", 0.0881, 0.2764), g("from50", -0.0908, 0.5515)] },
  spread: { days: 40, groups: [g("under30", 0.098, 0.1588), g("from30", 0.0787, 0.2539), g("from50", 0.1669, 0.3234)] }, deeper_loses_more: true, ...v }) as DeepView;

describe("Mã đã rơi sâu thì sau đó ra sao", () => {
  it("says the deeper group lost more often, and that the gain depends on the way of buying", () => {
    expect(deepRecord(view({}))).toBe("Rơi càng sâu thì càng hay mất thêm từ 30%: mua một lần, 55% số lượt ở nhóm đã giảm từ 50% có lúc mất thêm từ 30%, nhóm giảm dưới 30% là 13%; mua rải là 32% và 16%. Lời hơn hay không thì tùy cách mua, nên chưa kết luận được.");
  });
  it("does not say the gain depends on the way when both ways agree", () => {
    expect(deepRecord(view({ spread: view({}).once }))).not.toContain("tùy cách mua");
  });
  it("changes when the numbers no longer show it, or are missing", () => {
    expect(deepRecord(view({ deeper_loses_more: false }))).toBe("Chưa thấy khác biệt: nhóm rơi sâu hơn không mất thêm từ 30% thường xuyên hơn ở cả hai cách mua.");
    expect(deepRecord(view({ deeper_loses_more: null }))).toBe("Chưa đủ số để so ba nhóm.");
  });
  it("tells a ticker's fall, and the risk only when it was measured", () => {
    const t = { reason: null, date: "2026-12-31", fall: -0.352, group: "from30" as const, index: -0.1805, loss30: 0.2764, buys: 738 };
    expect(tickerText(t)).toBe("Thấp hơn đỉnh 1 năm 35,2% (phiên 31/12/2026), thuộc nhóm giảm từ 30% đến dưới 50%. Trước đây, khi VN-Index cũng thấp hơn đỉnh từ 15%, 28% số lượt mua ở nhóm này có lúc mất thêm từ 30% trong 250 phiên sau.");
    expect(tickerText({ ...t, loss30: null, buys: null })).toBe("Thấp hơn đỉnh 1 năm 35,2% (phiên 31/12/2026), thuộc nhóm giảm từ 30% đến dưới 50%.");
    expect(tickerText({ ...t, fall: 0, group: "under30", loss30: null, buys: null })).toBe("Đang ở đỉnh 1 năm (phiên 31/12/2026).");
    expect(tickerText({ reason: "short" })).toContain("chưa đủ 200 phiên trên HOSE");
  });
});
