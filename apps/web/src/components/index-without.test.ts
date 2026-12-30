import { describe, expect, it } from "vitest";
import { points, withoutLead, type WithoutView } from "./index-without";

const g = (change: string) => ({ tickers: 400, change, median: change, up: 80, down: 320 });
const view = (all: string, without: string) => ({ all: g(all), without: g(without), vin: [{}, {}, {}, {}] }) as unknown as WithoutView;

describe("VN-Index without Vingroup", () => {
  it("says how far the four tickers moved the market", () => {
    expect(withoutLead(view("-0.0578", "-0.1566"))).toBe("Cả sàn −5,8%; bỏ nhóm Vingroup thì −15,7%. Riêng 4 mã Vingroup kéo cả sàn lên 9,9 điểm %.");
    expect(withoutLead(view("-0.10", "-0.05"))).toContain("kéo cả sàn xuống 5,0 điểm %");
    expect(withoutLead(view("0.10", "0.1001"))).toContain("gần như không làm thay đổi");
  });
  it("writes a contribution in percentage points", () => {
    expect(points("0.0679")).toBe("+6,8");
    expect(points("-0.0104")).toBe("−1,0");
    expect(points("0.0001")).toBe("0,0");
    expect([points("0.0095"), points("-0.0095")]).toEqual(["+1,0", "−1,0"]);  // a float times 100 falls just under the half
  });
});
