import { TrendBoard } from "../../../components/trend-board";
import { TrendView } from "../../../components/trend-view";
import { OldLevels } from "../../../components/old-levels";
import { FlatBoard } from "../../../components/flat-board";
import { DivergenceBoard } from "../../../components/divergence-board";
import { WaveBoard } from "../../../components/wave-board";
import { ClearRules } from "../../../components/clear-rules";
import { SixStepsSection } from "../../../components/six-steps";
import { Retests } from "../../../components/retests";
import { WeekRead } from "../../../components/week-read";
import { Seasons } from "../../../components/seasons";
import { BarChannels } from "../../../components/bar-channels";
import { NotesButton, Short } from "../../../components/chart-notes";
import { PageTabs, TabPart } from "../../../components/page-tabs";
import { TREND_TABS } from "../../../lib/trend-tabs";

export default function TrendPage() {
  return (
    <>
      <div className="pagehead"><h1>Xu hướng theo khung thời gian</h1><p className="muted">Mở đầu là các quy tắc đã đo thấy khác ngày thường; bảng giá và biểu đồ ở Tra một mã; thay đổi của tuần, MACD, RSI theo khung và kênh giá ở Tham khảo.</p></div>
      <PageTabs set={TREND_TABS} name="trend-tab" label="Các phần của Xu hướng" keep>
        <TabPart block="rules"><ClearRules /></TabPart>
        <TabPart block="breaks"><OldLevels /></TabPart>
        <TabPart block="flat"><FlatBoard /></TabPart>
        <TabPart block="macd-pairs"><DivergenceBoard /></TabPart>
        <TabPart block="waves"><WaveBoard /></TabPart>
        <TabPart block="retests"><Retests /></TabPart>
        <TabPart block="board"><TrendBoard /></TabPart>
        <TabPart block="steps"><SixStepsSection /></TabPart>
        <TabPart block="week"><WeekRead /></TabPart>
        <TabPart block="frames">
          <Short text="RSI ngày từ 70 không phải lý do để bán; RSI ngày hoặc tuần từ 30 trở xuống không báo giá bật lên rõ; MACD ngày âm thì kém hơn thường" />
          <TrendView />
          <NotesButton testId="frames-notes"><p>Phần để xem thêm. RSI ngày từ 70 không phải lý do để bán: đo 883 lần trên VN100 từ 2016, 20 phiên sau hơn ngày thường 1,9 điểm % so với VN-Index, rõ; tính riêng từ giữa 2021 thì cùng chiều nhưng không còn rõ. RSI ngày hoặc tuần từ 30 trở xuống không cho thấy giá bật lên rõ. RSI tháng hầu như không khác ngày thường sau 20 và 60 phiên, nhưng nhịp giảm từ một đỉnh có RSI tháng từ 80 thường sâu hơn (dòng Nhịp giảm từ đỉnh ở Tra một mã). Khung H4 và H1 chưa đo được: nguồn chỉ giữ khoảng sáu tháng nến giờ, app lưu thêm mỗi phiên từ 29/12/2026. Nến giờ cuối ngày có khi thiếu lệnh khớp đóng cửa, nên RSI H1, H4 có thể lệch nhẹ so với giá đóng cửa chính thức. MACD khung ngày: chỉ lúc MACD âm là đo thấy kém ngày thường. Kênh giá: các quy tắc đã đo hầu như không khác ngày thường rõ.</p></NotesButton>
        </TabPart>
        <TabPart block="channels"><BarChannels /></TabPart>
        <TabPart block="seasons"><Seasons /></TabPart>
      </PageTabs>
    </>
  );
}
