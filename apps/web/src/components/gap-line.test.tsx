import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type Gap, GapLine, type Gaps, type Island, gapNotes, gapShort, gapSummary, gapText, islandText } from "./gap-line";
import type { PullbackView } from "./pullback-line";

const gap: Gap = { way: "up", on: "2026-12-12", low: 72.1, high: 73, sessions: 9 };
const island: Island = { kind: "top", from: "2026-12-14", to: "2026-12-18", on: "2026-12-21", sessions: 3, back: null };
const view = (g: Gaps | null, index = false): PullbackView => ({ symbol: "FPT", index, reason: null, bar: "2026-12-25", now: null, phase: null, neck: null, gaps: g });
const html = (d: PullbackView | null) => renderToStaticMarkup(<GapLine pullback={{ data: d }} onAlert={() => undefined} />);
const noted = (d: PullbackView) => renderToStaticMarkup(<>{gapNotes(d)}</>);

describe("Khoảng trống giá", () => {
  it("tells the zone of the gap and the close that would go through it", () => {
    expect(gapText(gap, 75)).toBe("Gap lên ngày 12/12/2026, vùng 72,10 đến 73,00, chưa phiên nào đóng cửa xuyên qua. Đóng cửa dưới 72,10 mới coi là gap bị phá; bóng nến xuyên qua chưa tính.");
    expect(gapText(gap, 72.5)).toContain("Giá đang nằm trong vùng này.");
    expect(gapText({ ...gap, way: "down" }, 70)).toContain("Gap xuống ngày 12/12/2026, vùng 72,10 đến 73,00, chưa phiên nào đóng cửa xuyên qua. Đóng cửa trên 73,00 mới");
    expect(gapSummary({ close: 75, gap, island: null })).toBe("gap lên ngày 12/12/2026, vùng 72,10 đến 73,00");
    expect(html(view({ close: 75, gap, island: null }))).toContain("Đặt cảnh báo FPT dưới 72,10");
    expect(html(view({ close: 70, gap: { ...gap, way: "down" }, island: null }))).toContain("Đặt cảnh báo FPT trên 73,00");
  });
  it("puts an island first, with the close that came back", () => {
    expect(islandText(island)).toBe("Ốc đảo đỉnh: giá trơ trọi từ 14/12/2026 đến 18/12/2026, gap cứng ở cả hai đầu, rời đảo bằng gap xuống ngày 21/12/2026.");
    expect(islandText({ ...island, to: island.from, back: "2026-12-23" })).toBe("Ốc đảo đỉnh: giá trơ trọi trong phiên 14/12/2026, gap cứng ở cả hai đầu, rời đảo bằng gap xuống ngày 21/12/2026. Ngày 23/12/2026 giá đã đóng cửa trở lại vùng đảo.");
    expect(islandText({ ...island, kind: "low" })).toContain("Ốc đảo đáy");
    expect(islandText({ ...island, kind: "low" })).toContain("bằng gap lên ngày 21/12/2026");
    expect(gapSummary({ close: 75, gap, island })).toBe("ốc đảo đỉnh, rời đảo ngày 21/12/2026");
    expect(html(view({ close: 75, gap: null, island }))).not.toContain("Đặt cảnh báo");
  });
  it("tells what was measured, none for an index, and nothing without a gap", () => {
    expect(gapShort(view({ close: 75, gap, island: null }))).toBe("vùng gap không đỡ hay cản giá hơn mức giá khác");
    expect(gapShort(view({ close: 75, gap, island }))).toBe("sau ốc đảo đỉnh giá kém hơn thường sau 20 phiên, nhưng không còn rõ từ 7/2021");
    expect(gapShort(view({ close: 75, gap, island: { ...island, kind: "low" } }))).toBe("ốc đảo đáy không khác thường rõ");
    expect(gapShort(view({ close: 75, gap, island }, true))).toContain("chưa đo cho chỉ số");
    expect(noted(view({ close: 75, gap, island }))).toContain("149 lần: kém 3,4 đến 4,1 điểm % sau 20 phiên (rõ ở mọi cách chia");
    expect(noted(view({ close: 75, gap, island }))).toContain("sau 60 phiên kém 3,6 đến 5,5, lúc rõ lúc không");
    expect(noted(view({ close: 75, gap, island }, true))).not.toContain("149 lần");
    expect(noted(view({ close: 75, gap, island }))).toContain("Không phải tín hiệu mua bán");
    for (const d of [null, view(null)]) expect(html(d)).toBe("");
  });
});
