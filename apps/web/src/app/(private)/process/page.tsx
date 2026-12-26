import { PortfolioProcess } from "../../../components/portfolio-process";

export default function ProcessPage() {
  return (
    <>
      <div className="pagehead"><h1>Quy trình danh mục</h1><p className="muted">Tám bước quản lý danh mục, chiến lược bạn đã chọn và nguồn gốc lợi nhuận từng năm. Số của bạn chỉ ở trên máy
        này và kho cá nhân, không gửi cho AI.</p></div>
      <PortfolioProcess />
    </>
  );
}
