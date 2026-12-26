import { MacroChain } from "../../../components/macro-chain";
import { IndicatorGroups } from "../../../components/indicator-groups";
import { MacroSignals } from "../../../components/macro-signals";
import { RiskBook } from "../../../components/risk-book";
import { UsChain } from "../../../components/us-chain";
import { SjcGap } from "../../../components/sjc-gap";
import { AsiaMarkets } from "../../../components/asia-markets";
import { UsMarkets } from "../../../components/us-markets";
import { MacroView } from "../../../components/macro-view";
import { MacroCalendar, RateSpread } from "../../../components/macro-extras";
import { MacroLiquidity } from "../../../components/macro-liquidity";
import { Sensitivity } from "../../../components/sensitivity";
import { RateCycle } from "../../../components/rate-cycle";
import { RateRises } from "../../../components/rate-rises";
import { FiscalPolicy } from "../../../components/fiscal-policy";
import { RateCorridor } from "../../../components/rate-corridor";
import { FxPressure } from "../../../components/fx-pressure";
import { MonetaryTransmission } from "../../../components/monetary-transmission";
import { FedPath } from "../../../components/fed-path";
import { MarketPhase } from "../../../components/market-phase";
import { MacroSummary } from "../../../components/macro-summary";
import { MacroShocks } from "../../../components/macro-shocks";
import { InvestmentClock } from "../../../components/investment-clock";
import { MacroImpact } from "../../../components/macro-impact";
import { VnGdp } from "../../../components/vn-gdp";
import { CpiBasket } from "../../../components/cpi-basket";
import { CustomsTrade } from "../../../components/customs-trade";
import { UsCalendar } from "../../../components/us-calendar";
import { hanoiDate } from "../../../lib/format";

export default function MacroPage() {
  return (
    <>
      <div className="pagehead"><h1>Chỉ báo vĩ mô đang tốt hay xấu?</h1><p className="muted">Leading indicator: giá trị hiện tại, xu hướng so với kỳ trước và đánh giá theo quy tắc của bạn.</p></div>
      <MacroSummary />
      <MacroSignals />
      <RiskBook />
      <IndicatorGroups />
      <MacroChain />
      <UsChain />
      <SjcGap />
      <UsMarkets />
      <AsiaMarkets />
      <Sensitivity />
      <RateCycle />
      <RateRises />
      <MonetaryTransmission />
      <RateCorridor />
      <FxPressure />
      <FiscalPolicy />
      <MarketPhase />
      <FedPath />
      <VnGdp />
      <MacroShocks />
      <InvestmentClock />
      <MacroImpact />
      <CustomsTrade />
      <CpiBasket />
      <RateSpread />
      <MacroLiquidity />
      <UsCalendar today={hanoiDate()} />
      <MacroCalendar />
      <MacroView />
    </>
  );
}
