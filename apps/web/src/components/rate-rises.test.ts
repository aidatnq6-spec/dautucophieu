import { describe, expect, it } from "vitest";
import { risesLead, type Spell } from "./rate-rises";

const spell = (start: number, peak: number, when: "before" | "same" | "after" | null, open = false): Spell => ({ start, peak, years: peak - start, low: "5", high: "7", rise: "2", open,
  index: { date: "2012-01-06", close: "336", high_date: "2010-05-06", fall: "-0.38", when } });

describe("rate rises", () => {
  it("counts the finished rises only", () => {
    expect(risesLead([spell(2009, 2011, "after"), spell(2015, 2019, "after"), spell(2021, 2023, "before"), spell(2024, 2025, null, true)]))
      .toBe("Trong 3 đợt tăng đã xong, đợt dài nhất kéo 4 năm (cuối 2015 đến cuối 2019). Đáy của VN-Index 1 lần đến trước, 2 lần đến sau năm lãi suất cao nhất.");
    expect(risesLead([spell(2024, 2025, null, true)])).toBeNull();
    expect(risesLead([{ ...spell(2009, 2011, "after"), index: null }])).toBe("Trong 1 đợt tăng đã xong, đợt dài nhất kéo 2 năm (cuối 2009 đến cuối 2011).");
  });
});
