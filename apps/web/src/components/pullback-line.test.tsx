import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PullbackLine, type PullbackNow, type PullbackView, baseToWatch, dipShort, dipSummary, dipText, lowsText, orderText, pullbackNotes } from "./pullback-line";

const dip = { from: "2026-12-14", end: null, depth: "near" as const, base_at: null, sessions: null };
const past = [{ from: "2026-11-20", end: "2026-11-25", low: 52.1 }, { from: "2026-10-30", end: "2026-11-04", low: 46.8 }];
const lows = { running: 49.3, past, count: 41, usual: [47.2, 58.9] as [number, number] };
const now: PullbackNow = { order: "up", green: false, close: 60, fast: 61, middle: 60.5, base: 57.25, dip, bounce: null, fall: null, lows };
const view = (over: Partial<PullbackView>): PullbackView => ({ symbol: "FPT", index: false, reason: null, bar: "2026-12-25", now, phase: null, neck: null, gaps: null, ...over });
const noted = (over: Partial<PullbackView>) => renderToStaticMarkup(<>{pullbackNotes(view(over))}</>);
const text = (over: Partial<PullbackView>) => renderToStaticMarkup(<PullbackLine pullback={{ data: view(over), failed: false }} onAlert={() => {}} />)
  .replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

describe("Nhịp chỉnh", () => {
  it("says how deep the dip has gone and whether it is over", () => {
    expect(dipText(now)).toBe("Đang có nhịp chỉnh từ ngày 14/12/2026: mới chạm EMA6, MA10, chưa chạm MA30.");
    expect(dipText({ ...now, dip: { ...dip, end: "2026-12-22", depth: "base", base_at: "2026-12-18", sessions: 3 } }))
      .toBe("Nhịp chỉnh gần nhất từ ngày 14/12/2026, nến xanh lại ngày 22/12/2026: đã chạm MA30 (lần đầu ngày 18/12/2026).");
    expect(dipText({ ...now, dip: null })).toContain("Không có nhịp chỉnh");
    expect(orderText({ ...now, order: "down" })).toContain("xếp lớp giảm");
    expect(orderText({ ...now, order: null })).toContain("chưa xếp thành lớp");
  });
  it("tells the same in a few words", () => {
    expect([dipSummary(now), dipSummary({ ...now, dip: { ...dip, end: "2026-12-22", depth: "base", base_at: "2026-12-18" } }), dipSummary({ ...now, dip: null })])
      .toEqual(["đang chỉnh từ 14/12/2026, mới chạm EMA6, MA10", "xong ngày 22/12/2026, đã chạm MA30", "không có trong 20 phiên qua"]);
  });
  it("offers an alert at MA30 only while it has not been reached in a rise", () => {
    expect(baseToWatch(now)).toBe(true);
    expect(baseToWatch({ ...now, dip: { ...dip, depth: "base", base_at: "2026-12-18" } })).toBe(false);
    expect(baseToWatch({ ...now, order: null })).toBe(false);
    expect(baseToWatch({ ...now, close: 57 })).toBe(false);
    expect(text({})).toContain("MA30 phiên này ở 57,25");
  });
  it("sets the RSI of the running dip beside the ticker's own dips before (Elliott, Bài 22)", () => {
    const before = "Nửa giữa của 41 nhịp chỉnh đã xong của mã này xuống tới RSI 47,2 đến 58,9; gần đây nhất: 52,1 (từ 20/11/2026), 46,8 (từ 30/10/2026).";
    expect(lowsText(lows)).toBe(`RSI (14) thấp nhất của nhịp đang chạy đến nay là 49,3, trong khoảng thường gặp. ${before}`);
    expect(lowsText({ ...lows, running: 47.1 })).toContain("là 47,1, thấp hơn khoảng thường gặp.");
    expect(lowsText({ ...lows, running: 60 })).toContain("là 60,0, chưa xuống tới khoảng thường gặp.");
    expect(lowsText({ ...lows, running: null })).toBe(before);
    expect(lowsText({ ...lows, count: 2, usual: null })).toBe("RSI (14) thấp nhất của nhịp đang chạy đến nay là 49,3. Mới có 2 nhịp chỉnh đã xong, chưa đủ 8 để nêu khoảng thường gặp; gần đây nhất: 52,1 (từ 20/11/2026), 46,8 (từ 30/10/2026).");
    expect(lowsText({ running: null, past: [], count: 0, usual: null })).toBeNull();
    expect(text({})).toContain("Nửa giữa của 41 nhịp chỉnh");
    expect(text({ now: { ...now, order: "down", dip: null } })).not.toContain("Nửa giữa của 41");
    expect([noted({}), noted({ index: true })].map((s) => s.includes("37% số cặp"))).toEqual([true, false]);
  });
  it("tells no record for an index, nor with no rise and no dip", () => {
    expect(noted({})).toContain("4.276 nhịp");
    expect(noted({ index: true })).not.toContain("4.276 nhịp");
    expect(noted({ now: { ...now, order: "down", dip: null } })).not.toContain("4.276 nhịp");
    expect([noted({ now: null }), dipShort(view({ now: { ...now, order: "down", dip: null } }))]).toEqual(["", null]);
    expect(dipShort(view({ index: true }))).toContain("chưa đo cho chỉ số");
    expect(dipShort(view({ now: { ...now, dip: { ...dip, end: "2026-12-22", depth: "base" } } }))).toBe("nhịp đã chạm MA30 thì kém hơn thường sau 20 và 60 phiên");
    expect(text({ now: null })).toContain("Chưa đủ 30 phiên");
  });
});
