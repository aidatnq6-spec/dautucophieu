import { describe, expect, it } from "vitest";
import { missingText, pagesText, TOPIC, pageList, readingText } from "./indirect-notes";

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

describe("Cảnh báo chữ số OCR và trang hỏng (20/12/2026)", () => {
  it("joins pages in a row", () => {
    expect(pageList([3, 4, 5, 9])).toBe("3–5, 9");
    expect(pageList([7])).toBe("7");
  });
  it("says the figures come from a scan and which pages to read in the original", () => {
    expect(readingText({ ban_quet: "tất cả", trang_chua_doc: [1], trang_kho_doc: [3, 4] }))
      .toBe("Chữ và số đọc từ bản quét nên có thể sai: đối chiếu với PDF gốc. Chưa đọc được trang 1. Khó đọc trang 3–4.");
    expect(readingText({ ban_quet: "một phần", trang_chua_doc: [], trang_kho_doc: [] })).toBe("Một phần chữ và số đọc từ bản quét nên có thể sai: đối chiếu với PDF gốc.");
    expect(readingText({ ban_quet: "không", trang_chua_doc: [], trang_kho_doc: [] })).toBeNull();
  });
});
