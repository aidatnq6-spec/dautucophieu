import { expect, it } from "vitest";
import { sharesCaption, sharesNote, sharesProof } from "./shares";

it("says where today's share count comes from (18/12/2026)", () => {
  expect(sharesNote("doi_chieu")).toBe("số lưu hành HOSE và VNDirect cùng ghi");
  expect(sharesNote("van_ban")).toBe("số lưu hành có văn bản công bố xác nhận");
  expect(sharesCaption("van_ban", "2025")).toBe("Số cổ phiếu là số lưu hành có văn bản công bố xác nhận (HOSE và VNDirect chưa cùng ghi số này).");
  expect(sharesNote("niem_yet")).toBe("số lưu hành đã lưu");
  expect(sharesNote("eps")).toBe("ước tính từ lợi nhuận / EPS");
  expect(sharesNote(undefined)).toBe("ước tính từ lợi nhuận / EPS");
  expect(sharesCaption("doi_chieu", "2025")).toBe("Số cổ phiếu là số lưu hành HOSE và VNDirect cùng ghi.");
  expect(sharesCaption("niem_yet", "2025")).toBe("Số cổ phiếu là số lưu hành đã lưu (doanh nghiệp không công bố EPS).");
  expect(sharesCaption("eps", "2025")).toBe("Số cổ phiếu ước tính từ lợi nhuận / EPS năm 2025 và các đợt phát hành sau đó (HOSE và VNDirect "
    + "chưa cùng ghi một số lưu hành). Cách này thường lệch khoảng 5%, có mã trên 10%.");
  expect(sharesCaption(null, null)).toBe("Số cổ phiếu ước tính từ lợi nhuận / EPS năm — và các đợt phát hành sau đó (HOSE và VNDirect "
    + "chưa cùng ghi một số lưu hành). Cách này thường lệch khoảng 5%, có mã trên 10%.");
});


it("names the document that confirms HOSE's count, with a link only to HOSE's site (25/12/2026)", () => {
  const doc = { ngay: "2026-12-18", tieu_de: "SHB: Báo cáo kết quả", url: "https://www.hsx.vn/vi/tin/7", cach: "ghi_dung_so", nguon: "HOSE" };
  expect(sharesProof(doc)).toEqual({ text: "18/12/2026 — SHB: Báo cáo kết quả", how: "văn bản ghi đúng số lưu hành sau đợt phát hành; VNDirect chưa cập nhật", href: doc.url });
  expect(sharesProof({ ...doc, cach: "cong_so_phan_phoi" })!.how).toBe("số trước đó cộng số cổ phiếu đã phân phối bằng đúng số này; VNDirect chưa cập nhật");
  expect(sharesProof({ ...doc, cach: "bang_thay_doi" })!.how).toBe("bảng thay đổi trong văn bản ghi đúng số sau thay đổi; VNDirect chưa cập nhật");
  expect(sharesProof({ ...doc, url: "javascript:alert(1)" })!.href).toBeNull();
  expect(sharesProof({ ...doc, nguon: "VNDirect" })!.how).toContain("HOSE chưa cập nhật");
  expect(sharesProof(null)).toBeNull();
});

it("says which free issue VNDirect's count already holds while HOSE lags (25/12/2026)", () => {
  expect(sharesNote("dot_phat_hanh")).toBe("số lưu hành VNDirect, gồm đợt cổ phiếu mới");
  expect(sharesProof(null, { ngay: "2026-12-23", ty_le: "0.1" })).toEqual({
    text: "đợt cổ phiếu thưởng hoặc cổ tức cổ phiếu 10%, ngày không hưởng quyền 23/12/2026", how: "số VNDirect bằng số HOSE nhân tỷ lệ này; HOSE chưa cập nhật", href: null });
});
