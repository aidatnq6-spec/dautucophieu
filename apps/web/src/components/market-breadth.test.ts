import { describe, expect, it } from "vitest";
import { breadthLead, recordText, type Breadth } from "./market-breadth";

const g = (median: number | null) => ({ tickers: 20, median });
const move = (sessions: number, index: number, up: number, down: number) => ({ sessions, index, up, down, groups: { banks: g(0.01), vn30: g(0.02), rest: g(-0.01) } });
const view = (state: Breadth["state"], index: number, up: number, down: number) =>
  ({ state, above_ma50: { above: 73, counted: 410 }, moves: [move(20, index, up, down), move(60, index, up, down)] }) as unknown as Breadth;

describe("Độ rộng thị trường", () => {
  it("names a rise most tickers did not share", () => {
    expect(breadthLead(view("weak_rise", 0.0431, 150, 240))).toBe("VN-Index +4,3% trong 20 phiên nhưng đa số mã giảm: 150 mã tăng, 240 mã giảm.");
  });
  it("only counts when there is no such rise", () => {
    expect(breadthLead(view("no_rise", -0.0488, 111, 287))).toBe("VN-Index −4,8% trong 20 phiên; 111 mã tăng, 287 mã giảm.");
    expect(breadthLead(view("broad_rise", 0.05, 300, 90))).toBe("VN-Index +5,0% trong 20 phiên và đa số mã không giảm: 300 mã tăng, 90 mã giảm.");
  });
  it("sets the past record beside the usual", () => {
    expect(recordText({ counted: 20, up: 9, median: -0.019, median_worst: -0.0494 })).toBe("tăng 9/20 lần, đứng giữa −1,9%, giảm sâu nhất đứng giữa −4,9%");
    expect(recordText({ counted: 0, up: 0, median: null, median_worst: null })).toBe("chưa có lần nào đủ 60 phiên");
  });
});
