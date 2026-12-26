import { describe, expect, it } from "vitest";
import { cheapLead, exVinText, type Moment } from "./cheap-moments";

const c = (change: string) => ({ change, tickers: 300, up: 200 });
const row = (now: boolean, before: string, after: string | null, ex: string | null): Moment => ({ now, date: "2022-11-15", close: "911.9", high_date: "2022-01-06", fall: "-0.4", pe: "9.5", pb: "1.5",
  month_pe: { month: "2022-11", all: "10", ex_vin: ex }, quarter: "2022-Q3", before: { all: c(before), ex_vin: c(before) }, after: after ? { all: c(after), ex_vin: c(after) } : null });

describe("cheap moments", () => {
  it("counts how often growing profits turned down", () => {
    expect(cheapLead([row(false, "0.33", "0.13", "13"), row(false, "0.18", "-0.15", "9.6"), row(true, "0.474", null, "8.5")]))
      .toBe("Lợi nhuận 4 quý đã công bố đang tăng 47,4%. Ở 2/2 lần giảm sâu trước, lợi nhuận đã công bố lúc đó cũng đang tăng, và 1 trong 2 lần ấy lợi nhuận 4 quý kế tiếp giảm.");
    expect(cheapLead([row(false, "-0.1", "0.1", "9"), row(true, "-0.05", null, "8")])).toContain("đang giảm 5,0%");
    expect(cheapLead([row(true, "0.1", null, "8")])).toBeNull();
  });
  it("places the P/E without Vingroup among the earlier lows", () => {
    const past = [row(false, "0.1", "0.1", "13"), row(false, "0.1", "0.1", "9")];
    expect(exVinText([...past, row(true, "0.1", null, "8.54")])).toBe("Bỏ nhóm Vingroup, P/E là 8,54, thấp hơn cả 2 lần trước.");
    expect(exVinText([...past, row(true, "0.1", null, "10")])).toContain("thấp hơn 1 trong 2 lần trước");
    expect(exVinText([...past, row(true, "0.1", null, null)])).toBeNull();
  });
});
