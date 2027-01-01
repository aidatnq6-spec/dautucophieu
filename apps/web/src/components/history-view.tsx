"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { HISTORY_TABS, HORIZON_TABS } from "../lib/history-tabs";
import { BuyingWays } from "./buying-ways";
import { CheapMoments } from "./cheap-moments";
import { DeepStocks } from "./deep-stocks";
import { HorizonPicker, LightsView, PeView, ShocksView, StatesView, type HistoryStats } from "./history-stats";
import { IndexCrosses } from "./index-crosses";
import { IndexCycles } from "./index-cycles";
import { IndexDelay } from "./index-delay";
import { IndexStretch } from "./index-stretch";
import { PageTabs, TabPart, TabShared } from "./page-tabs";
import { RuleChecks } from "./rule-checks";
import { YearLow } from "./year-low";

/** Thống kê lịch sử: today's reading above the tabs, then VN-Index some sessions later by P/E, shocks and macro states, its cycles, ways of buying and the rule checks. */
export function HistoryView() {
  const [h, setH] = useState(250);
  const [loaded, setData] = useState<HistoryStats | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<HistoryStats>(`history-stats/${h}`).then((d) => { if (live) { setData(d); setError(null); } }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [h]);
  const data = loaded && loaded.h === h ? loaded : null;  // a figure of another horizon is never shown under this one
  return (
    <>
      {data?.summary && <section className="surface" aria-label="Hôm nay so với lịch sử"><p className="hs-summary" data-testid="history-summary">{data.summary}
        <span className="caption"> (câu viết theo mẫu từ chính các số trên trang, không dùng AI)</span></p></section>}
      {error && <p className="errors" role="alert">{error}</p>}
      {!data && !error && <p className="muted fx-loading" role="status">Đang tính…</p>}
      <PageTabs set={HISTORY_TABS} name="history-tab" label="Các phần của Thống kê lịch sử" keep>
        <TabShared tabs={HORIZON_TABS}><HorizonPicker h={h} setH={setH} data={data} /></TabShared>
        <TabPart block="pe">{data && <PeView data={data} h={h} />}</TabPart>
        <TabPart block="shocks">{data?.shocks && <ShocksView shocks={data.shocks} h={h} />}</TabPart>
        <TabPart block="states"><StatesView h={h} /></TabPart>
        <TabPart block="lights">{data && <LightsView data={data} />}</TabPart>
        <TabPart block="cheap"><CheapMoments /></TabPart>
        <TabPart block="yearlow"><YearLow /></TabPart>
        <TabPart block="deepstocks"><DeepStocks /></TabPart>
        <TabPart block="cycles"><IndexCycles /></TabPart>
        <TabPart block="crosses"><IndexCrosses /></TabPart>
        <TabPart block="delay"><IndexDelay /></TabPart>
        <TabPart block="stretch"><IndexStretch /></TabPart>
        <TabPart block="buying"><BuyingWays /></TabPart>
        <TabPart block="rules"><RuleChecks /></TabPart>
      </PageTabs>
    </>
  );
}
