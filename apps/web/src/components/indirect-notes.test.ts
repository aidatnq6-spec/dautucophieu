import { describe, expect, it } from "vitest";
import { missingText, pagesText, TOPIC } from "./indirect-notes";

describe("indirect notes", () => {
  it("names each topic as the lesson does", () => {
    expect(TOPIC.commitments).toBe("Cam kết, nợ tiềm tàng và ngoại bảng");
    expect(TOPIC.related).toBe("Giao dịch với bên liên quan");
  });
  it("says the pages a note runs over", () => {
    expect(pagesText([12])).toBe("trang 12");
    expect(pagesText([12, 13, 14])).toBe("trang 12–14");
  });
  it("says a statement has no such note, which a quarterly one often leaves out", () => {
    expect(missingText(["commitments"])).toBe("Không thấy mục Cam kết, nợ tiềm tàng và ngoại bảng trong báo cáo này (báo cáo quý thường lược mục này).");
    expect(missingText([])).toBeNull();
  });
});
