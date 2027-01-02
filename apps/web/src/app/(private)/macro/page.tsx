import { MacroChain } from "../../../components/macro-chain";
import { IndicatorGroups } from "../../../components/indicator-groups";
import { MacroSignals } from "../../../components/macro-signals";
import { RiskBook } from "../../../components/risk-book";
import { UsChain } from "../../../components/us-chain";
import { GoldPrices } from "../../../components/gold-prices";
import { SjcGap } from "../../../components/sjc-gap";
import { AsiaMarkets } from "../../../components/asia-markets";
import { UsMarkets } from "../../../components/us-markets";
import { MacroView } from "../../../components/macro-view";
import { MacroCalendar, RateSpread } from "../../../components/macro-extras";
import { CentralRate, FxBalance, SystemLiquidity } from "../../../components/macro-liquidity";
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
import { WarBoard } from "../../../components/war-board";
import { MacroShocks } from "../../../components/macro-shocks";
import { InvestmentClock } from "../../../components/investment-clock";
import { MacroImpact } from "../../../components/macro-impact";
import { VnGdp } from "../../../components/vn-gdp";
import { CpiBasket } from "../../../components/cpi-basket";
import { CustomsTrade } from "../../../components/customs-trade";
import { UsCalendar } from "../../../components/us-calendar";
import { PageTabs, TabPart } from "../../../components/page-tabs";
import { hanoiDate } from "../../../lib/format";
import { MACRO_TABS } from "../../../lib/macro-tabs";

export default function MacroPage() {
  return (
    <>
      <div className="pagehead"><h1>Chỉ báo vĩ mô đang tốt hay xấu?</h1><p className="muted">Leading indicator: giá trị hiện tại, xu hướng so với kỳ trước và đánh giá theo quy tắc của bạn.</p></div>
      <PageTabs set={MACRO_TABS} name="macro-tab" label="Các phần của Vĩ mô" keep>
        <TabPart block="summary"><MacroSummary /></TabPart>
        <TabPart block="signals"><MacroSignals /></TabPart>
        <TabPart block="risk-book"><RiskBook /></TabPart>
        <TabPart block="indicator-groups"><IndicatorGroups /></TabPart>
        <TabPart block="chain"><MacroChain /></TabPart>
        <TabPart block="war"><WarBoard /></TabPart>
        <TabPart block="us-chain"><UsChain /></TabPart>
        <TabPart block="gold-prices"><GoldPrices /></TabPart>
        <TabPart block="sjc-gap"><SjcGap /></TabPart>
        <TabPart block="us-markets"><UsMarkets /></TabPart>
        <TabPart block="asia"><AsiaMarkets /></TabPart>
        <TabPart block="sensitivity"><Sensitivity /></TabPart>
        <TabPart block="rate-cycle"><RateCycle /></TabPart>
        <TabPart block="rate-rises"><RateRises /></TabPart>
        <TabPart block="transmission"><MonetaryTransmission /></TabPart>
        <TabPart block="corridor"><RateCorridor /></TabPart>
        <TabPart block="fx-pressure"><FxPressure /></TabPart>
        <TabPart block="fiscal"><FiscalPolicy /></TabPart>
        <TabPart block="phase"><MarketPhase /></TabPart>
        <TabPart block="fed-path"><FedPath /></TabPart>
        <TabPart block="gdp"><VnGdp /></TabPart>
        <TabPart block="shocks"><MacroShocks /></TabPart>
        <TabPart block="clock"><InvestmentClock /></TabPart>
        <TabPart block="impact"><MacroImpact /></TabPart>
        <TabPart block="customs"><CustomsTrade /></TabPart>
        <TabPart block="cpi"><CpiBasket /></TabPart>
        <TabPart block="rate-spread"><RateSpread /></TabPart>
        <TabPart block="central-rate"><CentralRate /></TabPart>
        <TabPart block="omo"><SystemLiquidity /></TabPart>
        <TabPart block="fx-balance"><FxBalance /></TabPart>
        <TabPart block="us-calendar"><UsCalendar today={hanoiDate()} /></TabPart>
        <TabPart block="calendar"><MacroCalendar /></TabPart>
        <TabPart block="indicators"><MacroView /></TabPart>
      </PageTabs>
    </>
  );
}
