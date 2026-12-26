import { ClosedLoop } from "../../../components/closed-loop";
import { HalfReview } from "../../../components/half-review";
import { InvestRate } from "../../../components/invest-rate";
import { YearEnd } from "../../../components/year-end";
import { YearGoals } from "../../../components/year-goals";
import { YearReview } from "../../../components/year-review";

export default function YearPage() {
  return (
    <>
      <div className="pagehead"><h1>Năm tài chính</h1><p className="muted">Việc cuối năm, tổng kết năm, gia tốc đầu tư, vòng lặp khép kín, rà soát 6 tháng và mục tiêu năm. Số của bạn chỉ ở trên máy
        này và kho cá nhân, không gửi cho AI.</p></div>
      <YearEnd />
      <YearReview />
      <InvestRate />
      <ClosedLoop />
      <HalfReview />
      <YearGoals />
    </>
  );
}
