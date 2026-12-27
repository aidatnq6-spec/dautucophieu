import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Lợi nhuận từ công ty liên kết (spec 2026-12-26 lợi nhuận liên kết): the fixture's own answer, then a full one as the server would give it.
test("the split of profit from associates is shown by span and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/earnings#nganh");
  const box = page.getByRole("region", { name: "Lợi nhuận từ công ty liên kết" });
  await expect(box.getByRole("radio", { name: "Quý gần nhất", exact: true })).toHaveAttribute("aria-checked", "true");
  await expect(box).toContainText(/Chưa có mã nào đủ số|chỉ tăng lợi nhuận nhờ/);
  await page.route("**/api/internal/market/associate-split/**", (route) => route.fulfill({ json: { none: ["HPG"], no_line: ["VCB"], missing: [], rows: [
    { symbol: "FPT", sector: null, quarter: "2026-Q3", reading: "only_associates", now: { parent: "9000000000000", associates: "2000000000000" }, base: { parent: "8000000000000", associates: "500000000000" },
      change: { parent: "1326000000000", associates: "2013000000000", own: "-1980000000000", minority: "1293000000000" }, growth: "0.1480", part_of_rise: null, part_of_profit: "0.2325",
      scope: [{ kind: "phuong_phap", date: "2026-01-01", text: "Câu của công ty." }] }] } }));
  await box.getByRole("radio", { name: "4 quý gần nhất" }).click();
  await expect(box.getByTestId("as-lead")).toContainText("1 mã chỉ tăng lợi nhuận nhờ công ty liên kết: FPT");
  await expect(box.getByTestId("as-FPT")).toContainText("−1.980");
  await expect(box.getByTestId("as-FPT")).toContainText("Đổi phạm vi hợp nhất");
  await expect(box).toContainText("ngân hàng, chứng khoán: VCB");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
