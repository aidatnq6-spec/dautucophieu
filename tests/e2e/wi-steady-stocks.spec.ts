import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Cổ phiếu bền bỉ 3 năm (spec 2026-12-26 WI buổi 4): the server's own criteria, the figures of two synthetic tickers put into its answer.
test("the watched tickers are narrowed by three years against VN-Index and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.route("**/api/internal/screener", async (route) => {
    const real = await (await route.fetch()).json();
    const row = (symbol: string, beat: number, group: string) => ({ ...real.rows[0], symbol, values: { ...real.rows[0].values, beat3y: group, fall3y: "mid" }, steady: { beat, windows: 25, fall: "0.3120", from: "2023-11", to: "2026-11" } });
    const none = { ...real.rows[0], symbol: "CCC", values: { ...real.rows[0].values, beat3y: null, fall3y: null }, missing: { ...real.rows[0].missing, beat3y: "Chưa đủ 3 năm giá (có từ 28/04/2024)" }, steady: null };
    await route.fulfill({ json: { ...real, rows: [none, row("BBB", 4, "few"), row("AAA", 21, "most")] } });
  });
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/watchlist");
  const box = page.getByRole("region", { name: "Bộ lọc tín hiệu" });
  await box.getByText("Chọn tiêu chí và lưu bộ lọc").click();
  await box.getByLabel("Rẻ").uncheck();
  const rows = box.getByRole("table", { name: "Kết quả bộ lọc" }).locator("tbody tr");
  await expect(rows).toHaveText([/AAA.*21\/25/, /BBB.*4\/25/, /CCC.*—/]);  // the steadiest first, whatever order the server sent
  await box.locator("fieldset", { hasText: "Hơn VN-Index trong 3 năm" }).getByLabel("Từ 18 kỳ").check();
  await box.locator("fieldset", { hasText: "Lần giảm sâu nhất 3 năm" }).getByLabel("30–50%").check();
  await expect(box.getByTestId("screen-count")).toContainText("1 mã khớp · 1 mã thiếu dữ liệu");
  const table = box.getByRole("table", { name: "Kết quả bộ lọc" });
  await expect(table).toContainText("Từ 18 kỳ (21/25)");
  await expect(table).toContainText("30–50% (giảm 31,2%)");
  await box.getByText("Mã thiếu dữ liệu (1)").click();
  await expect(box).toContainText("Chưa đủ 3 năm giá (có từ 28/04/2024)");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
