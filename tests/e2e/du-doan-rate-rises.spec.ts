import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Lãi suất đạt đỉnh và chứng khoán tạo đáy (spec 2026-12-26 dự đoán 2027): the fixture stores no yearly rates, then an answer as the server would give it.
test("past rate rises stand beside the index's bottoms and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/macro#tat-ca");
  const box = page.getByRole("region", { name: "Lãi suất đạt đỉnh và chứng khoán tạo đáy" });
  await expect(box).toContainText("chưa có đợt tăng lãi suất nào");
  await expect(box).toContainText("Lợi suất trái phiếu Chính phủ 10 năm: 4,49%");
  const spell = (start: number, peak: number, when: string | null, open = false) => ({ start, peak, years: peak - start, low: "5.5", high: "6.9", rise: "1.4", open,
    index: { date: "2022-11-15", close: "911.9", high_date: "2022-01-06", fall: "-0.4034", when } });
  await page.route("**/api/internal/macro/rate-rises", (route) => route.fulfill({ json: { from: 2000, to: 2025, spells: [spell(2009, 2011, "after"), spell(2021, 2023, "before"), spell(2024, 2025, null, true)],
    now: { deposit_12m: null, vn10y: null, vn_interbank_1m: { date: "2026-12-24", value: "8.82", since: "2026-10-01", then: "5.97", change: "2.85" } }, refinancing: { value: "4.5", applied: "2023-06-19" } } }));
  await page.reload();
  await expect(box.getByTestId("rr-lead")).toContainText("Trong 2 đợt tăng đã xong");
  await expect(box.getByRole("row", { name: /2024–2025/ })).toContainText("chưa biết");
  await expect(box).toContainText("8,82% (24/12/2026; cao hơn 2,85 điểm % so với 01/10/2026)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
