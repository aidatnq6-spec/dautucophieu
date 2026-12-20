import { formatDecimal } from "../lib/format";

/** Nợ công (spec 2026-12-20): the Ministry's yearly figures as published, the room under the ceiling, the World Bank's external part. */
type Source = { ten: string; link: string };
type Status = "thuc_hien" | "dieu_chinh" | "so_bo" | "uoc_tinh";
type Year = { nam: number; trang_thai: Status; nguon: Source; no_cong: string[]; chinh_phu: string[] | null; bao_lanh: string[] | null; dia_phuong: string[] | null;
  nuoc_ngoai: string[] | null; cach_tran: string[] | null; vuot_canh_bao: boolean | null; ly_do_tran: string | null };
type Limit = { tu: number; den: number; no_cong: string; canh_bao: string; nguon: Source };
export type PublicDebt = { nam: Year[]; tran: Limit[]; nhac: string | null; luu_y: string;
  nuoc_ngoai_khu_vuc_cong: { nam: { nam: number; ty_usd: string; gdp: string | null }[]; cap_nhat: string | null; loi: boolean; nguon: string | null; ly_do: string | null; luu_y: string } };

const STATUS: Record<Status, string> = { thuc_hien: "thực hiện", dieu_chinh: "thực hiện, đã điều chỉnh", so_bo: "sơ bộ", uoc_tinh: "ước tính" };
const one = (v: string) => formatDecimal(v, 1);

export function rangeText(v: string[] | null): string {
  return v ? `${v.map(one).join("–")}%` : "—";
}

/** The distance to the ceiling; a figure over it is said in words. */
export function roomText(v: string[]): string {
  return v.length === 1 && v[0].startsWith("-") ? `vượt trần ${one(v[0].slice(1))} điểm` : `${v.map(one).join("–")} điểm`;
}

export function limitText(x: Limit): string {
  return `${x.tu}–${x.den}: trần ${x.no_cong}% GDP, cảnh báo từ ${x.canh_bao}%`;
}

const Link = ({ s }: { s: Source }) => <a href={s.link} target="_blank" rel="noreferrer">{s.ten}</a>;

export function PublicDebtPart({ d }: { d: PublicDebt }) {
  const ext = d.nuoc_ngoai_khu_vuc_cong;
  const sources = [...new Map(d.nam.map((y) => [y.nguon.ten, y.nguon])).values()];
  return <div data-testid="no-cong">
    <h3>Nợ công</h3>
    {d.nhac && <p><span className="pill warn">Số đã cũ</span> {d.nhac}.</p>}
    <div className="tablewrap"><table className="fv-table" aria-label="Nợ công so với GDP theo năm">
      <thead><tr><th scope="col">Năm</th><th scope="col" className="num">Nợ công/GDP</th><th scope="col" className="num">Cách trần</th><th scope="col" className="num">Chính phủ</th>
        <th scope="col" className="num">Được bảo lãnh</th><th scope="col" className="num">Địa phương</th><th scope="col" className="num">Nước ngoài của quốc gia</th><th scope="col">Loại số</th></tr></thead>
      <tbody>{[...d.nam].reverse().map((y) => <tr key={y.nam}><th scope="row">{y.nam}</th>
        <td className="num">{y.vuot_canh_bao ? <span className="pill warn">{rangeText(y.no_cong)}</span> : rangeText(y.no_cong)}</td>
        <td className="num">{y.cach_tran ? roomText(y.cach_tran) : <span className="muted" title={y.ly_do_tran ?? undefined}>chưa có trần</span>}</td>
        {[y.chinh_phu, y.bao_lanh, y.dia_phuong, y.nuoc_ngoai].map((v, i) => <td key={i} className="num">{rangeText(v)}</td>)}
        <td>{STATUS[y.trang_thai]}</td></tr>)}</tbody>
    </table></div>
    <ul className="bm-list" aria-label="Trần nợ công theo giai đoạn">{d.tran.map((x) => <li key={x.tu}>{limitText(x)} (<Link s={x.nguon} />)</li>)}</ul>
    <p className="caption">Nguồn: {sources.map((s, i) => <span key={s.ten}>{i > 0 && "; "}<Link s={s} /></span>)}. {d.luu_y}</p>
    <h3>Nợ nước ngoài của khu vực công</h3>
    {ext.ly_do ? <p className="muted">{ext.ly_do}.</p> : <>
      <div className="tablewrap"><table className="fv-table" aria-label="Nợ nước ngoài của khu vực công theo năm">
        <thead><tr><th scope="col">Năm</th><th scope="col" className="num">Tỷ USD</th><th scope="col" className="num">% GDP</th></tr></thead>
        <tbody>{[...ext.nam].reverse().map((y) => <tr key={y.nam}><th scope="row">{y.nam}</th><td className="num">{one(y.ty_usd)}</td>
          <td className="num">{y.gdp === null ? <span className="muted">thiếu GDP</span> : `${one(y.gdp)}%`}</td></tr>)}</tbody>
      </table></div>
      <p className="caption">{ext.loi && "Lần đọc gần nhất bị lỗi, đây là số đã lưu. "}{ext.nguon && <><a href={ext.nguon} target="_blank" rel="noreferrer">World Bank</a>
        {ext.cap_nhat && `, cập nhật ${ext.cap_nhat.slice(8, 10)}/${ext.cap_nhat.slice(5, 7)}/${ext.cap_nhat.slice(0, 4)}`}. </>}{ext.luu_y}</p></>}
  </div>;
}
