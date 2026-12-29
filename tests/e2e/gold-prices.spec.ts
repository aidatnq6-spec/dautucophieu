import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Giá vàng theo ngày with synthetic prices.
test.beforeEach(async ({ context }) => signIn(context));

test("one kind's days are drawn, the window can be changed, and the table compares the kinds", async ({ page }) => {
  const ring = "Ngọc Thịnh: Vàng 9999 (nhẫn tròn)";
  await page.route("**/api/internal/macro/gold-prices", (route) => route.fulfill({ json: {
    rows: [{ kind: ring, shop: "Ngọc Thịnh", buy: "11680000", sell: "11800000", spread: "120000", spread_ratio: "0.0103", as_of: "2026-12-29T15:56:00+07:00", before: { date: "2026-12-28", buy: "0" } },
      { kind: "Vàng 999.9 phi SJC", shop: "Phú Quý", buy: "11600000", sell: null, spread: null, spread_ratio: null, as_of: "2026-12-29T15:32:00+07:00", before: null }],
    series: [{ kind: "Vàng miếng SJC (CafeF)", days: [["2025-02-08", "8680000", "9030000"], ["2026-12-20", "13000000", "13400000"], ["2026-12-29", "13040000", "13440000"]] },
      { kind: ring, days: [["2026-12-28", "11680000", null], ["2026-12-29", "11680000", "11800000"]] }] } }));
  await page.goto("/macro#ty-gia");
  const box = page.getByRole("region", { name: "Giá vàng theo ngày" });
  await expect(box.getByRole("img")).toHaveAccessibleName("Giá mua vào và bán ra từ 20/12/2026 đến 29/12/2026");
  await box.getByRole("radio", { name: "Tất cả" }).click();
  await expect(box.getByRole("img")).toHaveAccessibleName("Giá mua vào và bán ra từ 08/02/2025 đến 29/12/2026");
  await box.getByLabel("Loại vàng").selectOption(ring);
  await expect(box).toContainText("Ngày chưa lưu giá bán ra thì chỉ có đường mua vào");
  const row = box.getByRole("row").filter({ hasText: ring });
  await expect(row).toContainText("120.000 đ (1,0%)");
  await expect(row).toContainText("không đổi so với 28/12/2026");
  await expect(box.getByRole("row").filter({ hasText: "phi SJC" })).toContainText("không bán ra");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test("the wait to break even says when the evidence is thin", async ({ page }) => {
  await page.route("**/api/internal/macro/gold-prices", (route) => route.fulfill({ json: { rows: [],
    series: [{ kind: "Vàng miếng SJC (CafeF)", days: [["2025-02-08", "8680000", "9030000"], ["2026-12-29", "13040000", "13440000"]] }],
    break_even: [{ days: 30, bought: 200, recovered: 98, apart: 22, median: "-0.0031" }, { days: 365, bought: 100, recovered: 74, apart: 1, median: "0.1626" }] } }));
  await page.goto("/macro#ty-gia");
  const table = page.getByRole("table", { name: "Giữ vàng bao lâu thì hòa vốn" });
  await expect(table.getByRole("row").nth(1)).toContainText("49%");
  await expect(table.getByRole("row").nth(2)).toContainText("1 (rất ít)");
});
