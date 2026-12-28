import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { RsiDivergence, divergenceNotes, divergenceOverlay } from "./rsi-divergence";
import type { Divergence, RsiStory } from "./rsi-zones";

const d: Divergence = { highs: [{ t: "2026-09-01", price: 60, rsi_t: "2026-08-31", rsi: 74.1 }, { t: "2026-10-01", price: 62, rsi_t: "2026-10-01", rsi: 66 }], known: "2026-10-09", confirm: { t: "2026-09-15", price: "54.20" }, broken: null };
const story = (divergence: Divergence | null): RsiStory => ({ symbol: "FPT", index: false, reason: null, bar: "2026-10-23", close: 55, trend: "up", frames: { day: null, week: null, month: null }, divergence });
const text = (v: Divergence | null) => renderToStaticMarkup(<RsiDivergence data={story(v)} shown choose={() => {}} onAlert={() => {}} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

describe("Phân kỳ RSI", () => {
  it("joins the highs on the price and the peaks on the RSI pane, and ends the Confirm level at the break", () => {
    const [price, rsi, confirm] = divergenceOverlay(d, "2026-10-23").segments;
    expect([price.pane, rsi.pane, rsi.points[0]]).toEqual([undefined, 2, { t: "2026-08-31", p: 74.1 }]);
    expect(confirm.points).toEqual([{ t: "2026-09-15", p: 54.2 }, { t: "2026-10-23", p: 54.2 }]);
    expect(divergenceOverlay({ ...d, broken: "2026-10-20" }, "2026-10-23").segments[2].points[1].t).toBe("2026-10-20");
  });
  it("offers an alert only while the level holds, always beside what was measured", () => {
    expect(text(d)).toContain("Đặt cảnh báo");
    expect(text(d)).toContain("chưa phải lý do để bán");
    expect(renderToStaticMarkup(<>{divergenceNotes(story(d), true)}</>)).toContain("sau 351 lần phân kỳ");
    expect([divergenceNotes(story(d), false), divergenceNotes(story(null), true)]).toEqual([null, null]);
    const lost = text({ ...d, broken: "2026-10-20" });
    expect(lost).toContain("lần đầu ngày 20/10/2026");
    expect(lost).not.toContain("Đặt cảnh báo");
    expect(text(null)).toContain("không có phân kỳ");
  });
});
