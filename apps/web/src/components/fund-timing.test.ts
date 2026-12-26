import { describe, expect, it } from "vitest";
import { timingText, type TimingRow } from "./fund-timing";

const r = (over: Partial<TimingRow>): TimingRow => ({ code: "DCDS", first: "2026-01-05", buys: 2, later: 0, cost: "4000000", value: "3750000", gain: "-250000", ratio: "-0.0625", nav: "100", nav_on: "2026-11-13", stale: false,
  paid_first: "80.00", average: "106.67", fund: "0.2500", own: "-0.1000", gap: "-0.3500", status: "ok", ...over });

describe("Bạn lãi bao nhiêu so với chính quỹ bạn mua", () => {
  it("names the trap, and which way the timing went", () => {
    expect(timingText(r({ status: "trap" }))).toBe("quỹ tăng nhưng bạn đang lỗ: phần lớn tiền vào lúc NAV cao, kém quỹ 35,0 điểm %");
    expect(timingText(r({ gap: "0.0420" }))).toBe("hơn quỹ 4,2 điểm %: phần tiền mua sau vào lúc NAV thấp");
    expect(timingText(r({ gap: "-0.0420" }))).toBe("kém quỹ 4,2 điểm %: phần tiền mua sau vào lúc NAV cao");
    expect(timingText(r({ gap: "0.0004" }))).toBe("đi ngang với quỹ");
  });
  it("says why there is nothing to compare", () => {
    expect(timingText(r({ status: "one_day" }))).toContain("một ngày");
    expect(timingText(r({ status: "too_new" }))).toContain("chưa có NAV sau");
    expect(timingText(r({ status: "no_nav" }))).toContain("chưa có NAV của quỹ");
  });
});
