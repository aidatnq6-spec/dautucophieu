import { describe, expect, it } from "vitest";
import { changeText, type InvestYear } from "./invest-rate";

const y = (over: Partial<InvestYear>): InvestYear => ({ year: 2026, months: 11, missing: [], income: "1", put_in: "1", accumulation: "0", rate: "0.2", change: null, met: null, running: true, ...over });

describe("Gia tốc đầu tư", () => {
  it("says the move in points and whether it reaches one point", () => {
    expect(changeText(y({ change: "0.0455", met: true }))).toBe("tăng 4,55 điểm, đạt mốc tăng ít nhất 1 điểm");
    expect(changeText(y({ change: "-0.0200", met: false }))).toBe("giảm 2,00 điểm, chưa đạt mốc tăng ít nhất 1 điểm");
    expect(changeText(y({ change: "0.0000", met: false }))).toContain("không đổi");
    expect(changeText(y({}))).toBe("chưa có năm liền trước để so");
  });
});
