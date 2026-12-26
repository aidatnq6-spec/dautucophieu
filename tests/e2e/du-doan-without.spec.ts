import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// VN-Index khi bỏ nhóm Vingroup (spec 2026-12-26 dự đoán 2027): the fixture stores no long prices, then a full answer as the server would give it.
test("the market without Vingroup is shown by period and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/market");
  const box = page.getByRole("region", { name: "VN-Index khi bỏ nhóm Vingroup" });
  await expect(box.getByRole("radio", { name: "Từ đầu năm nay" })).toHaveAttribute("aria-checked", "true");
  await expect(box).toContainText(/Kho giá chưa có mã nào|Cả sàn/);
  const g = (change: string, extra = {}) => ({ tickers: 400, change, median: "-0.1557", up: 82, down: 322, ...extra });
  const m = (symbol: string, pts: string) => ({ symbol, change: pts, weight: "0.1570", points: pts });
  await page.route("**/api/internal/market/without-vingroup/**", (route) => route.fulfill({ json: { reason: null, start: "2026-09-30", end: "2026-12-18", vnindex: "-0.0708", not_read: 0, older_shares: 2, left_out: 7,
    all: g("-0.0674"), without: g("-0.1009"), vin: [m("VIC", "0.0138")], groups: [g("-0.0673", { group: "top30" }), g("-0.0588", { group: "rest" })], pulled_up: [m("VIC", "0.0138")], pulled_down: [m("VCB", "-0.0111")] } }));
  await box.getByRole("radio", { name: "Từ đầu quý này" }).click();
  await expect(box.getByTestId("iw-lead")).toContainText("bỏ nhóm Vingroup thì −10,0%");
  await expect(box).toContainText("VN-Index thật −7,0%");
  await box.getByText("Mã kéo lên và kéo xuống nhiều nhất").click();
  await expect(box.getByRole("table", { name: "Kéo xuống nhiều nhất" })).toContainText("−1,1");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
