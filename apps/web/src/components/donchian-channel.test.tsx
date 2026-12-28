import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type Channel20, DonchianChannel, type DonchianView, donchianOverlay, outText, sizeText } from "./donchian-channel";

const line = (p: number) => [{ t: "2026-12-14", p }, { t: "2026-12-21", p }];
const channel: Channel20 = { upper: 60, middle: 55, lower: 50, width: 0.2, narrower: 0.12, size: "narrow", out: null, out_size: null, lines: { upper: line(60), middle: line(55), lower: line(50) } };
const view: DonchianView = { symbol: "FPT", index: false, reason: null, bar: "2026-12-21", close: 58, channel };
const text = (data: DonchianView) => renderToStaticMarkup(<DonchianChannel donchian={{ on: true, choose: () => {}, data, failed: false }} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

describe("Kênh Donchian 20 tuần", () => {
  it("draws three lines, the middle one dashed", () => {
    expect(donchianOverlay(view)!.segments.map((s) => [s.key, s.style])).toEqual([["dc-upper", 0], ["dc-middle", 2], ["dc-lower", 0]]);
    expect(donchianOverlay({ ...view, channel: null })).toBeNull();
  });
  it("says how wide the channel is, or that two years are not there yet", () => {
    expect(sizeText(channel)).toBe("Kênh đang hẹp: 12% số tuần trong 2 năm trước có kênh hẹp hơn.");
    expect(sizeText({ ...channel, narrower: null, size: null })).toContain("Chưa đủ 2 năm");
  });
  it("says when the newest week closed past the channel before it", () => {
    expect(outText(channel)).toBeNull();
    expect(outText({ ...channel, out: "up", out_size: "narrow" })).toBe("Tuần gần nhất đóng cửa trên cạnh trên của 20 tuần trước đó, lúc ấy kênh hẹp.");
    expect(outText({ ...channel, out: "down", out_size: "wide" })).toBe("Tuần gần nhất đóng cửa dưới cạnh dưới của 20 tuần trước đó.");
  });
  it("warns that the middle line is no support, and tells no stock record for an index", () => {
    expect(text(view)).toContain("Đường giữa không phải chỗ đỡ");
    expect(text({ ...view, index: true })).not.toContain("chỗ đỡ");
    expect(text({ ...view, channel: null })).toContain("Chưa đủ 20 tuần");
  });
});
