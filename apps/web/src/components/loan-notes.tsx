/** Cho vay theo thuyết minh (29/12/2026; docs/superpowers/specs/2026-12-29-cho-vay-thuyet-minh-design.md): the loans a company still splits out
 * in its own note from 2026, taken only when the note adds up to its balance sheet; a missing figure says why, never zero. */

type Reason = "mau_cu" | "khong_dong" | "dong_gach" | "khong_thay" | "ben_lien_quan" | "khong_khop";
export type LoanCell = { so: string; sau_du_phong: boolean; gach: boolean; trang: number; dong: { nhan: string; so: string }[] } | { ly_do: Reason };
export type LoanSide = { dau: LoanCell; cuoi: LoanCell; thay_doi: string | null };
type Period = { ky: string; ngay: string | null; tieu_de: string; nguon: string | null; soat_xet: boolean; thay_ban_soat_xet: boolean; ngan: LoanSide; dai: LoanSide };
export type LoanNotesView = { thieu: boolean; ky: Period[] };
type Term = "ngan" | "dai";

const CODE = { ngan: "123", dai: "265" };
const amount = (so: string) => `${(Number(so) / 1e9).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} tỷ`;
const day = (d: string | null) => (d ? d.split("-").reverse().join("/") : "chưa rõ ngày");

export function cellText(cell: LoanCell, term: Term): string {
  if ("so" in cell) return cell.gach ? "công ty ghi “-”" : `${amount(cell.so)}${cell.sau_du_phong ? " (sau dự phòng)" : ""}`;
  return {
    mau_cu: "báo cáo còn theo mẫu cũ, có dòng cho vay riêng: xem cột Cho vay ở bảng dưới",
    khong_dong: `thiếu: không đọc được dòng ${CODE[term]} (đầu tư nắm giữ đến ngày đáo hạn) trên bảng cân đối, hoặc công ty không có dòng này`,
    dong_gach: `bảng cân đối ghi “-” ở dòng ${CODE[term]} (đầu tư nắm giữ đến ngày đáo hạn)`,
    khong_thay: "thiếu: không thấy dòng cho vay trong thuyết minh (không có nghĩa là không cho vay)",
    ben_lien_quan: "thiếu: chỉ thấy phần cho bên liên quan vay, không có tổng",
    khong_khop: "thiếu: các dòng đọc được không cộng khớp bảng cân đối",
  }[cell.ly_do];
}

export function changeText(side: LoanSide): string {
  if (side.thay_doi === null) return "—";
  const change = Number(side.thay_doi), before = "so" in side.dau ? Number(side.dau.so) : 0;
  const sign = change > 0 ? "+" : "";
  return `${sign}${amount(side.thay_doi)}${before > 0 ? ` (${sign}${Math.round((change / before) * 100).toLocaleString("vi-VN")}%)` : ""}`;
}

/** The loan lines added up, when there are several. */
function parts(side: LoanSide): string | null {
  const cell = side.cuoi;
  return "so" in cell && cell.dong.length > 1 ? `Cuối kỳ gồm: ${cell.dong.map((d) => `${d.nhan} ${amount(d.so)}`).join("; ")}.` : null;
}

const pageOf = (side: LoanSide) => ("so" in side.cuoi ? side.cuoi.trang : "so" in side.dau ? side.dau.trang : null);

export function LoanNotes({ symbol, view }: { symbol: string; view: LoanNotesView }) {
  return (
    <div data-testid="loan-notes">
      <h3>Cho vay theo thuyết minh</h3>
      {view.thieu && <p className="muted">Chưa có báo cáo tài chính từ 2026 trong kho để đọc khoản cho vay.</p>}
      {!view.thieu && <div className="tablewrap"><table className="fv-table" aria-label={`Cho vay theo thuyết minh ${symbol}`}>
        <thead><tr><th>Kỳ</th><th>Phần</th><th className="num">Đầu năm</th><th className="num">Cuối kỳ</th><th className="num">Thay đổi</th></tr></thead>
        <tbody>{view.ky.flatMap((k) => (["ngan", "dai"] as const).map((term) => {
          const side = k[term], page = pageOf(side), lines = parts(side);
          return (
            <tr key={`${k.ky}-${term}`}>
              <td data-label="Kỳ">{term === "ngan" ? <>{k.ky}<br /><span className="caption">{k.nguon ? <a href={k.nguon} target="_blank" rel="noreferrer">{k.tieu_de}</a> : k.tieu_de}, {day(k.ngay)}
                {k.thay_ban_soat_xet && "; bản soát xét không đọc được nên lấy bản tự lập"}</span></> : k.ky}</td>
              <td data-label="Phần">{term === "ngan" ? "Ngắn hạn" : "Dài hạn"}{page !== null && <span className="caption"> (trang {page})</span>}
                {lines && <><br /><span className="caption">{lines}</span></>}</td>
              <td className="num" data-label="Đầu năm">{cellText(side.dau, term)}</td>
              <td className="num" data-label="Cuối kỳ">{cellText(side.cuoi, term)}</td>
              <td className="num" data-label="Thay đổi">{changeText(side)}</td>
            </tr>);
        }))}</tbody>
      </table></div>}
      <p className="caption">Từ 2026 khoản cho vay chỉ còn trong thuyết minh Đầu tư nắm giữ đến ngày đáo hạn của công ty. Máy đọc báo cáo đã lưu (thường là bản quét) và chỉ
        nhận số khi các dòng cộng đúng ra bảng cân đối; đối chiếu bản gốc trước khi dùng. Chỉ so đầu năm với cuối kỳ trong cùng một thuyết minh: nhiều công ty nay
        tính cả lãi phải thu, nên không nối được với số VNDirect trước 2026. Kỳ gọi theo năm tài chính của công ty.</p>
    </div>
  );
}
