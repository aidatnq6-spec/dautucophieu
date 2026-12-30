import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Mua một lần, mua đều hay mua thêm khi giảm sâu (spec 2026-12-26 WI buổi 4): the fixture's index is short, then a full answer as the server would give it.
test("three ways of buying VN-Index are compared and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/history#cach-mua");
  const box = page.getByRole("region", { name: "Mua một lần, mua đều hay mua thêm khi giảm sâu" });
  await box.getByRole("radio", { name: "10 năm" }).click();
  await expect(box).toContainText(/chưa đủ cho kỳ 10 năm|thiếu tháng|đủ lãi tiền gửi/);
  const way = (id: string, median: string, worst: string) => ({ way: id, median, worst, worst_from: "2007-10", best: "2.0000", best_from: "2004-01", lost: 3, lowest: worst, won: 5 });
  await page.route("**/api/internal/history-stats/buying/**", (route) => {
    const [years, drop, rate] = new URL(route.request().url()).pathname.split("/").slice(-3);
    return route.fulfill({ json: { years: Number(years), drop: Number(drop), from: "2000-07", to: "2026-11", reason: null, missing: null, periods: 246, separate: 5, with_dip: 206, first: "2001-06", last: "2021-11",
      left_out: rate === "years" ? 35 : 0, rate: rate === "years" ? null : rate, rates: rate === "years" ? { from: 2000, to: 2025, low: "4.89", high: "13.59" } : null, today_rate: "5.63", ways: [way("lump", "0.5966", "-0.6353"), way("monthly", "0.4139", "-0.2784"), way("dip", "0.4324", "-0.3230")] } });
  });
  await box.getByRole("radio", { name: "3 năm" }).click();
  await box.getByRole("radio", { name: "Giảm 30%" }).click();
  await expect(box.getByTestId("bw-lead")).toContainText("Mua một lần có mức lãi giữa cao nhất (+59,7% sau 3 năm)");
  await expect(box.getByRole("row", { name: /gấp đôi khi giảm 30%/ })).toContainText("3/246");
  await expect(box).toContainText("Nguồn chưa có đủ lãi cho 35 kỳ");
  await box.getByLabel("Lãi của tiền chưa mua (%/năm)").fill("9,5");
  await box.getByRole("button", { name: "Tính lại" }).click();
  await expect(box).toContainText("9,5%/năm (bạn nhập)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
