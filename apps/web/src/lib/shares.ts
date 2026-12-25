// Where today's share count comes from (owner, 18/12/2026): the listed count HOSE and VNDirect agree on; the count of the source a
// published document confirms while the other lags; VNDirect's when it already holds a free issue HOSE has not listed (25/12/2026); the stored listed count of a company without EPS; otherwise latest annual
// profit ÷ EPS and the issues after it.
export type SharesBasis = "doi_chieu" | "van_ban" | "dot_phat_hanh" | "niem_yet" | "eps";

export function sharesNote(basis: SharesBasis | null | undefined): string {
  if (basis === "van_ban") return "số lưu hành có văn bản công bố xác nhận";
  if (basis === "dot_phat_hanh") return "số lưu hành VNDirect, gồm đợt cổ phiếu mới";
  return basis === "doi_chieu" ? "số lưu hành HOSE và VNDirect cùng ghi" : basis === "niem_yet" ? "số lưu hành đã lưu" : "ước tính từ lợi nhuận / EPS";
}

export function sharesCaption(basis: SharesBasis | null | undefined, year: string | null): string {
  if (basis === "doi_chieu") return "Số cổ phiếu là số lưu hành HOSE và VNDirect cùng ghi.";
  if (basis === "van_ban") return "Số cổ phiếu là số lưu hành có văn bản công bố xác nhận (HOSE và VNDirect chưa cùng ghi số này).";
  if (basis === "dot_phat_hanh") return "Số cổ phiếu là số lưu hành VNDirect, đã gồm đợt cổ phiếu thưởng hoặc cổ tức cổ phiếu vừa qua ngày không hưởng quyền; HOSE chưa cập nhật.";
  if (basis === "niem_yet") return "Số cổ phiếu là số lưu hành đã lưu (doanh nghiệp không công bố EPS).";
  return `Số cổ phiếu ước tính từ lợi nhuận / EPS năm ${year ?? "—"} và các đợt phát hành sau đó (HOSE và VNDirect chưa cùng ghi một số lưu hành). Cách này thường lệch khoảng 5%, có mã trên 10%.`;
}


/** The HOSE document that confirms the count (25/12/2026). */
export type SharesDocument = { ngay: string; tieu_de: string; url: string | null; cach: string; nguon?: string };
/** The free issues VNDirect's count holds and HOSE's does not yet: the latest ex-date and the ratio of all of them. */
export type SharesIssue = { ngay: string; ty_le: string };

const HOW: Record<string, string> = {
  ghi_dung_so: "văn bản ghi đúng số lưu hành sau đợt phát hành",
  bang_thay_doi: "bảng thay đổi trong văn bản ghi đúng số sau thay đổi",
  cong_so_phan_phoi: "số trước đó cộng số cổ phiếu đã phân phối bằng đúng số này",
};

const dmy = (iso: string) => iso.split("-").reverse().join("/");

/** What the count rests on, how it confirms it, and a link when it goes to HOSE's own site. */
export function sharesProof(doc: SharesDocument | null | undefined, issue?: SharesIssue | null): { text: string; how: string; href: string | null } | null {
  if (doc) {
    const late = `${doc.nguon === "VNDirect" ? "HOSE" : "VNDirect"} chưa cập nhật`;
    return { text: `${dmy(doc.ngay)} — ${doc.tieu_de}`, how: [HOW[doc.cach], late].filter(Boolean).join("; "),
      href: /^https:\/\/(www\.)?hsx\.vn\//.test(doc.url ?? "") ? doc.url : null };
  }
  if (!issue) return null;
  const pct = String(Math.round(Number(issue.ty_le) * 10000) / 100).replace(".", ",");
  return { text: `đợt cổ phiếu thưởng hoặc cổ tức cổ phiếu ${pct}%, ngày không hưởng quyền ${dmy(issue.ngay)}`,
    how: "số VNDirect bằng số HOSE nhân tỷ lệ này; HOSE chưa cập nhật", href: null };
}
