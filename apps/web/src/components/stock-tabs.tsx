"use client";
import type { ReactNode } from "react";
import { STOCK_TABS, type Block } from "../lib/stock-tabs";
import { PageTabs, TabPart as Part } from "./page-tabs";

/** One block of a ticker's page, in the tab lib/stock-tabs gives it. */
export function TabPart(props: { block: Block; eager?: boolean; children: ReactNode }) {
  return <Part {...props} />;
}

/** The tab bar and the panel of a ticker's page. */
export function StockTabs({ symbol, children }: { symbol: string; children: ReactNode }) {
  return <PageTabs set={STOCK_TABS} name="stock-tab" label={`Các phần của trang ${symbol}`} empty="cho mã này">{children}</PageTabs>;
}
