import { TrendBoard } from "../../../components/trend-board";
import { TrendView } from "../../../components/trend-view";
import { OldLevels } from "../../../components/old-levels";
import { FlatBoard } from "../../../components/flat-board";
import { ClearRules } from "../../../components/clear-rules";
import { SixStepsSection } from "../../../components/six-steps";
import { Retests } from "../../../components/retests";
import { BarChannels } from "../../../components/bar-channels";

export default function TrendPage() {
  return (
    <>
      <div className="pagehead"><h1>Xu hướng theo khung thời gian</h1><p className="muted">Bảng giá trong phiên và biểu đồ nến; MACD và RSI theo tháng, tuần, ngày, 4 giờ và 1 giờ, lập sau 15:30 mỗi phiên.</p></div>
      <TrendBoard />
      <SixStepsSection />
      <ClearRules />
      <FlatBoard />
      <OldLevels />
      <Retests />
      <TrendView />
      <BarChannels />
    </>
  );
}
