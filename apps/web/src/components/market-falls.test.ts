import { describe, expect, it } from "vitest";
import { fallsLead, floorText, type Falls } from "./market-falls";

const now = { date: "2026-12-31", index: -0.1805, tickers: 407, median: -0.3033, from30: 0.5061, from50: 0.1843, from70: 0.0172 };
const floor = { last: { date: "2026-12-31", floor: 26, counted: 711 }, most: { date: "2026-12-28", floor: 34, counted: 412 }, years: [{ year: "2026", sessions: 3 }, { year: "2025", sessions: 6 }] };
const falls: Falls = { now, lows: [], waiting: 305, floor };

describe("Mức rơi của cả sàn", () => {
  it("sets the middle ticker beside VN-Index", () => {
    expect(fallsLead(falls)).toBe("VN-Index thấp hơn đỉnh 1 năm 18,1%, còn mã đứng giữa thấp hơn đỉnh của chính nó 30,3%: 51% số mã đã giảm từ 30%, 18% đã giảm từ 50%.");
  });
  it("counts the tickers near the floor", () => {
    expect(floorText(floor)).toBe("Phiên 31/12/2026: 26/711 mã giảm sát sàn. Nhiều nhất trong 60 phiên: 34/412 mã, phiên 28/12/2026. Năm 2026 có 3 phiên từ 10% số mã giảm sát sàn.");
    expect(floorText({ ...floor, most: floor.last })).toBe("Phiên 31/12/2026: 26/711 mã giảm sát sàn, nhiều nhất trong 60 phiên. Năm 2026 có 3 phiên từ 10% số mã giảm sát sàn.");
  });
});
