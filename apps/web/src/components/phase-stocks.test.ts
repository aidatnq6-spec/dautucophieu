import { describe, expect, it } from "vitest";
import { betaText, nowText, recordText, type PhaseView } from "./phase-stocks";

const phase = (name: string, share: string) => ({ phase: name, gdp: "tăng", cpi: "giảm", share, sectors: [] });
const v = (over: Partial<PhaseView>): PhaseView => ({ status: "ok", now: { phase: "phục hồi", leaning: true, period: "quý III/2026" }, phases: [phase("phục hồi", "0.6000"), phase("đình lạm", "0.4000")],
  unpriced: [], unsorted: [], beta: { defensive: "0.2500", aggressive: "0.7500", missing: ["TEL"] }, ...over });

describe("Cổ phiếu của bạn theo pha kinh tế", () => {
  it("says the phase now and the share in its sectors, a lean kept as a lean", () => {
    expect(nowText(v({}))).toBe("Quý III/2026 đang nghiêng về pha phục hồi: 60,0% cổ phiếu của bạn thuộc ngành bài nêu cho pha này.");
    expect(nowText(v({ now: { phase: "đình lạm", leaning: false, period: "quý IV/2026" } }))).toBe("Quý IV/2026 ở pha đình lạm: 40,0% cổ phiếu của bạn thuộc ngành bài nêu cho pha này.");
    expect(nowText(v({ now: null }))).toContain("Chưa xếp được pha hiện tại");
  });
  it("gives a sector's record in such years, or says there is none", () => {
    expect(recordText({ name: "Ngân hàng", share: "0.6", symbols: ["BNK"], beat: 3, years: 5 })).toBe("hơn thị trường 3/5 năm");
    expect(recordText({ name: "Ngân hàng", share: "0.6", symbols: ["BNK"], beat: 0, years: 0 })).toBe("chưa có năm nào để đối chiếu");
  });
  it("splits by beta and names what has none", () => {
    expect(betaText(v({}).beta)).toBe("Theo beta: 25,0% phòng thủ (dưới 1), 75,0% tấn công (trên 1). Chưa có beta: TEL.");
    expect(betaText({ defensive: null, aggressive: null, missing: ["BNK"] })).toBe("Chưa có beta: BNK.");
  });
});
