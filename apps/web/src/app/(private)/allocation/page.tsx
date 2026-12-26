import { AllocationPlan } from "../../../components/allocation-plan";
import { IndexZones } from "../../../components/index-zones";

export default function AllocationPage() {
  return (
    <>
      <div className="pagehead"><h1>Kịch bản phân bổ</h1><p className="muted">Cả danh mục có thể lời, lỗ bao nhiêu, thị trường đang ở tình huống nào so với mức giải ngân bạn tự đặt, và phiếu xem lại mỗi quý. Số của bạn chỉ
        ở trên máy này và kho cá nhân, không gửi cho AI.</p></div>
      <IndexZones />
      <AllocationPlan />
    </>
  );
}
