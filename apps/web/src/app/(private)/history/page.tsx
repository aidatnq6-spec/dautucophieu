import { BuyingWays } from "../../../components/buying-ways";
import { CheapMoments } from "../../../components/cheap-moments";
import { HistoryStatsView } from "../../../components/history-stats";
import { IndexCrosses } from "../../../components/index-crosses";
import { IndexDelay } from "../../../components/index-delay";
import { IndexStretch } from "../../../components/index-stretch";
import { IndexCycles } from "../../../components/index-cycles";
import { RuleChecks } from "../../../components/rule-checks";

export default function HistoryPage() {
  return (
    <>
      <div className="pagehead"><h1>Thống kê lịch sử</h1><p className="muted">Trong quá khứ, khi thị trường ở trạng thái như hôm nay, VN-Index sau đó thường ra sao,
        và mỗi con số dựa trên bao nhiêu bằng chứng.</p></div>
      <HistoryStatsView />
      <CheapMoments />
      <IndexCycles />
      <IndexCrosses />
      <IndexDelay />
      <IndexStretch />
      <BuyingWays />
      <RuleChecks />
    </>
  );
}
