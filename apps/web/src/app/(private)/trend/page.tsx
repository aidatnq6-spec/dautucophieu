import { TrendBoard } from "../../../components/trend-board";
import { TrendView } from "../../../components/trend-view";
import { OldLevels } from "../../../components/old-levels";
import { FlatBoard } from "../../../components/flat-board";
import { ClearRules } from "../../../components/clear-rules";
import { SixStepsSection } from "../../../components/six-steps";
import { Retests } from "../../../components/retests";
import { BarChannels } from "../../../components/bar-channels";
import { PageTabs, TabPart } from "../../../components/page-tabs";
import { TREND_TABS } from "../../../lib/trend-tabs";

export default function TrendPage() {
  return (
    <>
      <div className="pagehead"><h1>Xu hướng theo khung thời gian</h1><p className="muted">Mở đầu là các quy tắc đã đo thấy khác ngày thường; bảng giá và biểu đồ ở Tra một mã; MACD, RSI theo khung và kênh giá ở Tham khảo.</p></div>
      <PageTabs set={TREND_TABS} name="trend-tab" label="Các phần của Xu hướng" keep>
        <TabPart block="rules"><ClearRules /></TabPart>
        <TabPart block="breaks"><OldLevels /></TabPart>
        <TabPart block="flat"><FlatBoard /></TabPart>
        <TabPart block="retests"><Retests /></TabPart>
        <TabPart block="board"><TrendBoard /></TabPart>
        <TabPart block="steps"><SixStepsSection /></TabPart>
        <TabPart block="frames">
          <p className="notice">Phần để xem thêm. RSI chưa được đo. MACD khung ngày: chỉ lúc MACD âm là đo thấy kém ngày thường. Kênh giá: các quy tắc đã đo hầu như không khác ngày thường rõ.</p>
          <TrendView />
        </TabPart>
        <TabPart block="channels"><BarChannels /></TabPart>
      </PageTabs>
    </>
  );
}
