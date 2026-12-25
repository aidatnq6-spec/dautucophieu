// Where today's share count comes from (owner, 18/12/2026): the listed count HOSE and VNDirect agree on; HOSE's count when a published
// document confirms it while VNDirect lags (25/12/2026); the stored listed count of a company without EPS; otherwise latest annual
// profit ÷ EPS and the issues after it.
export type SharesBasis = "doi_chieu" | "van_ban" | "niem_yet" | "eps";

export function sharesNote(basis: SharesBasis | null | undefined): string {
  if (basis === "van_ban") return "số lưu hành HOSE ghi, có văn bản công bố xác nhận";
  return basis === "doi_chieu" ? "số lưu hành HOSE và VNDirect cùng ghi" : basis === "niem_yet" ? "số lưu hành đã lưu" : "ước tính từ lợi nhuận / EPS";
}

export function sharesCaption(basis: SharesBasis | null | undefined, year: string | null): string {
  if (basis === "doi_chieu") return "Số cổ phiếu là số lưu hành HOSE và VNDirect cùng ghi.";
  if (basis === "van_ban") return "Số cổ phiếu là số lưu hành HOSE ghi, có văn bản công bố xác nhận (VNDirect chưa cập nhật).";
  if (basis === "niem_yet") return "Số cổ phiếu là số lưu hành đã lưu (doanh nghiệp không công bố EPS).";
  return `Số cổ phiếu ước tính từ lợi nhuận / EPS năm ${year ?? "—"} và các đợt phát hành sau đó (HOSE và VNDirect chưa cùng ghi một số lưu hành); có thể lệch vài phần trăm.`;
}


/** The HOSE document that confirms the count (25/12/2026). */
export type SharesDocument = { ngay: string; tieu_de: string; url: string | null; cach: string };

const HOW: Record<string, string> = {
  ghi_dung_so: "văn bản ghi đúng số lưu hành sau đợt phát hành",
  bang_thay_doi: "bảng thay đổi trong văn bản ghi đúng số sau thay đổi",
  cong_so_phan_phoi: "số trước đó cộng số cổ phiếu đã phân phối bằng đúng số HOSE",
};

/** Date and title, how it confirms the count, and a link when it goes to HOSE's own site. */
export function sharesProof(doc: SharesDocument | null | undefined): { text: string; how: string; href: string | null } | null {
  if (!doc) return null;
  const [y, m, d] = doc.ngay.split("-");
  return { text: `${d}/${m}/${y} — ${doc.tieu_de}`, how: HOW[doc.cach] ?? "", href: /^https:\/\/(www\.)?hsx\.vn\//.test(doc.url ?? "") ? doc.url : null };
}
