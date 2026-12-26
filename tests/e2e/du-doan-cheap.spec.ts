import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Rẻ như 2022, nhưng khác gì? (spec 2026-12-26 dự đoán 2027): the fixture's own answer loads, then a full one as the server would give it.
test("today stands beside the earlier deep falls and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/history");
  const box = page.getByRole("region", { name: "Rẻ như 2022, nhưng khác gì" });
  await expect(box.getByRole("table", { name: "Hôm nay và các lần giảm sâu trước" })).toContainText("Hôm nay");
  const c = (change: string) => ({ change, tickers: 385, up: 242 });
  const row = (now: boolean, date: string, before: string, after: string | null, ex: string) => ({ now, date, close: "911.9", high_date: "2022-01-06", fall: "-0.4034", pe: "9.52", pb: "1.47",
    month_pe: { month: date.slice(0, 7), all: "10.23", ex_vin: ex }, quarter: "2022-Q3", before: { all: c(before), ex_vin: c(before) }, after: after && { all: c(after), ex_vin: c(after) } });
  await page.route("**/api/internal/history-stats/cheap", (route) => route.fulfill({ json: { reason: null, rows: [row(false, "2022-11-15", "0.1805", "-0.1463", "9.63"), row(true, "2026-12-25", "0.4741", null, "8.54")],
    under: { year: 2022, compared: 388, under: 97, then: "2022-Q3", now: "2026-Q3", rows: [{ symbol: "FPT", price: "12.45", date: "2026-12-21", low: "12.98", gap: "-0.0407", profit_then: "1397591093000",
      profit_now: "1697380497000", profit_change: "0.2145" }] } } }));
  await page.reload();
  await expect(box.getByTestId("cm-lead")).toContainText("1 trong 1 lần ấy lợi nhuận 4 quý kế tiếp giảm");
  await expect(box.getByTestId("cm-exvin")).toContainText("8,54, thấp hơn cả 1 lần trước");
  await box.getByText("97/388 mã có giá thấp hơn mức thấp nhất năm 2022").click();
  await expect(box.getByRole("row", { name: /FPT/ })).toContainText("+21,4%");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
