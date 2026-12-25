import { expect, it } from "vitest";
import { sharesCaption, sharesNote, sharesProof } from "./shares";

it("says where today's share count comes from (18/12/2026)", () => {
  expect(sharesNote("doi_chieu")).toBe("số lưu hành HOSE và VNDirect cùng ghi");
  expect(sharesNote("van_ban")).toBe("số lưu hành HOSE ghi, có văn bản công bố xác nhận");
  expect(sharesCaption("van_ban", "2025")).toBe("Số cổ phiếu là số lưu hành HOSE ghi, có văn bản công bố xác nhận (VNDirect chưa cập nhật).");
  expect(sharesNote("niem_yet")).toBe("số lưu hành đã lưu");
  expect(sharesNote("eps")).toBe("ước tính từ lợi nhuận / EPS");
  expect(sharesNote(undefined)).toBe("ước tính từ lợi nhuận / EPS");
  expect(sharesCaption("doi_chieu", "2025")).toBe("Số cổ phiếu là số lưu hành HOSE và VNDirect cùng ghi.");
  expect(sharesCaption("niem_yet", "2025")).toBe("Số cổ phiếu là số lưu hành đã lưu (doanh nghiệp không công bố EPS).");
  expect(sharesCaption("eps", "2025")).toBe("Số cổ phiếu ước tính từ lợi nhuận / EPS năm 2025 và các đợt phát hành sau đó (HOSE và VNDirect "
    + "chưa cùng ghi một số lưu hành); có thể lệch vài phần trăm.");
  expect(sharesCaption(null, null)).toBe("Số cổ phiếu ước tính từ lợi nhuận / EPS năm — và các đợt phát hành sau đó (HOSE và VNDirect "
    + "chưa cùng ghi một số lưu hành); có thể lệch vài phần trăm.");
});


it("names the document that confirms HOSE's count, with a link only to HOSE's site (25/12/2026)", () => {
  const doc = { ngay: "2026-12-18", tieu_de: "SHB: Báo cáo kết quả", url: "https://www.hsx.vn/vi/tin/7", cach: "ghi_dung_so" };
  expect(sharesProof(doc)).toEqual({ text: "18/12/2026 — SHB: Báo cáo kết quả", how: "văn bản ghi đúng số lưu hành sau đợt phát hành", href: doc.url });
  expect(sharesProof({ ...doc, cach: "cong_so_phan_phoi" })!.how).toBe("số trước đó cộng số cổ phiếu đã phân phối bằng đúng số HOSE");
  expect(sharesProof({ ...doc, cach: "bang_thay_doi" })!.how).toBe("bảng thay đổi trong văn bản ghi đúng số sau thay đổi");
  expect(sharesProof({ ...doc, url: "javascript:alert(1)" })!.href).toBeNull();
  expect(sharesProof(null)).toBeNull();
});
