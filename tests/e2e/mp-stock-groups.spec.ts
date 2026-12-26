import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Sáu nhóm cổ phiếu (My Portfolio buổi 3): the synthetic owner's own answer, then a full one as the server would give it.
test("the watched companies are placed in their kinds and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/watchlist");
  const box = page.getByRole("region", { name: "Sáu nhóm cổ phiếu" });
  await expect(box.getByRole("row", { name: /Hết đà tăng trưởng/ })).toBeVisible();
  await expect(box.getByRole("row", { name: /Cơ hội phục hồi/ })).toBeVisible();
  const ids = ["profit_growth", "sales_growth", "efficiency", "cyclical", "defensive", "mature", "recovery"];
  await page.route("**/api/internal/stock-groups", (route) => route.fulfill({ json: {
    rows: ids.map((id) => ({ id, stocks: id === "cyclical" ? [{ symbol: "AAA", held: true, year: 2025, why: "lợi nhuận giảm 60% năm 2022" }] : [] })),
    none: ["BBB"], unread: ["CCC"], partial: ["DDD"], held: { groups: { ...Object.fromEntries(ids.map((id) => [id, "0.0000"])), cyclical: "1.0000" }, none: "0.0000", unread: [], unpriced: [] } } }));
  await page.reload();
  await expect(box.getByTestId("sg-lean")).toContainText("chu kỳ và ngân hàng: 100,0%");
  await box.getByText("1 mã: AAA").click();
  await expect(box).toContainText("lợi nhuận giảm 60% năm 2022");
  await expect(box).toContainText("Chưa có báo cáo năm trong kho: CCC.");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
