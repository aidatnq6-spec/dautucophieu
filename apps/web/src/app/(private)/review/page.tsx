import { MonthCheck } from "../../../components/month-check";

export default function ReviewPage() {
  return (
    <>
      <div className="pagehead"><h1>Lượt xem hằng tháng</h1><p className="muted">Mỗi tháng ngồi xuống một lần: các công cụ của My Portfolio gom về một chỗ, chỉ hiện việc cần xem. Số của bạn chỉ ở trên máy này và kho cá nhân, không gửi cho AI.</p></div>
      <MonthCheck />
    </>
  );
}
