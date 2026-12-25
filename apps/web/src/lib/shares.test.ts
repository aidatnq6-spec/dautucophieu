import { expect, it } from "vitest";
import { sharesCaption, sharesNote } from "./shares";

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
