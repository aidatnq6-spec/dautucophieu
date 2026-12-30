import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { AGE_RECORD, BounceLine, ageText, bounceNotes, bounceShort, bounceSummary, bounceText } from "./bounce-line";
import type { PullbackNow, PullbackView } from "./pullback-line";

const bounce = { from: "2026-12-14", end: null, depth: "near" as const, base_at: null, sessions: null };
const now: PullbackNow = { order: "down", green: true, close: 54, fast: 53, middle: 53.5, base: 57.25, dip: null, bounce, lows: { running: null, past: [], count: 0, usual: null }, fall: { from: "2026-11-23", sessions: 25, whole: true } };
const over = { ...now, bounce: { ...bounce, end: "2026-12-22", sessions: 3 } };
const deep = { ...now, bounce: { ...over.bounce, depth: "base" as const, base_at: "2026-12-18" } };
const view = (n: PullbackNow | null, index = false): PullbackView => ({ symbol: "FPT", index, reason: null, bar: "2026-12-25", now: n, phase: null, neck: null, gaps: null });
const text = (d: PullbackView) => renderToStaticMarkup(<BounceLine pullback={{ data: d, failed: false }} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const noted = (d: PullbackView) => renderToStaticMarkup(<>{bounceNotes(d)}</>);

describe("Nhịp hồi", () => {
  it("says which line the bounce has reached and whether it has turned red again", () => {
    expect(bounceText(now)).toBe("Đang có nhịp hồi từ ngày 14/12/2026: mới chạm EMA6, MA10, chưa chạm MA30.");
    expect(bounceText(deep)).toBe("Nhịp hồi gần nhất từ ngày 14/12/2026, nến đỏ lại ngày 22/12/2026: đã chạm MA30 (lần đầu ngày 18/12/2026).");
    expect(bounceText({ ...now, bounce: null })).toBe("Đang xếp lớp giảm, chưa có nhịp hồi nào trong 20 phiên qua.");
    expect(bounceText({ ...now, order: null, bounce: null })).toBe("Ba đường chưa xếp lại lớp tăng, không có nhịp hồi nào trong 20 phiên qua.");
    expect([bounceSummary(now), bounceSummary(over), bounceSummary({ ...now, bounce: null })])
      .toEqual(["lớp giảm đã 25 phiên · đang hồi từ 14/12/2026, mới chạm EMA6, MA10", "lớp giảm đã 25 phiên · đỏ lại ngày 22/12/2026, mới chạm EMA6, MA10", "lớp giảm đã 25 phiên · không có nhịp hồi trong 20 phiên qua"]);
  });
  it("never calls a running bounce a turn, and tells that the record has faded", () => {
    expect(bounceShort(view(now))).toBe("nến xanh trong lớp giảm chưa phải đảo chiều");
    expect(bounceShort(view(over))).toBe("hồi chỉ chạm EMA6, MA10 rồi đỏ lại thì kém hơn thường, nhưng không còn rõ từ 7/2021");
    expect(bounceShort(view(deep))).toBe("hồi chạm MA30 rồi đỏ lại thì kém hơn thường một chút sau 20 phiên, nhưng không còn rõ từ 7/2021");
    expect(noted(view(over))).toContain("4.721 nhịp");
    expect(noted(view(over))).toContain("phần lớn là do xu hướng giảm đang có");
  });
  it("tells how old the fall is, and that an old one is no nearer its end", () => {
    expect(ageText(now.fall!)).toBe("Lớp giảm này tính từ ngày 23/11/2026, đã 25 phiên.");
    expect(ageText({ ...now.fall!, whole: false })).toContain("đã ít nhất 25 phiên");
    expect(text(view(now))).toContain("một nửa số đợt trước dài hơn 23 phiên");
    expect(text(view(now))).toContain("Đã lâu không có nghĩa là sắp hết");
    expect(AGE_RECORD).toContain("16 đến 17 phiên");
    expect(noted(view(now))).toContain("xáo trộn");
    expect(text(view(now, true))).toContain("đã 25 phiên");
    expect(text(view(now, true))).not.toContain("23 phiên");
  });
  it("is there only for a fall, and tells no record for an index", () => {
    expect(text(view(now))).toContain("Nhịp hồi");
    for (const d of [view(null), view({ ...now, order: "up" }), view({ ...now, order: null, fall: null })]) expect([text(d), noted(d)]).toEqual(["", ""]);
    expect(text(view({ ...over, order: null }))).toContain("đỏ lại ngày 22/12/2026");
    expect(bounceShort(view(over, true))).toContain("chưa đo cho chỉ số");
    expect(noted(view(over, true))).not.toContain("4.721");
  });
});
