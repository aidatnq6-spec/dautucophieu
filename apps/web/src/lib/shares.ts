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
