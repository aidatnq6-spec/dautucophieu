import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Synthetic watchlist and stored data only.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

test("criteria narrow the watched tickers, missing data is counted apart, and a screen is saved and deleted", async ({ page }) => {
  await page.goto("/watchlist");
  const box = page.getByRole("region", { name: "Bộ lọc tín hiệu" });
  const count = box.getByTestId("screen-count");
  await expect(count).toContainText("mã khớp");
  await box.getByText("Chọn tiêu chí và lưu bộ lọc").click();
  await box.getByLabel("Rẻ").uncheck();  // no criterion: every watched ticker
  await expect(count).not.toContainText(/^0 mã khớp/);
  await box.locator("fieldset", { hasText: "Khối ngoại 20 phiên" }).getByLabel("Mua ròng").check();
  await expect(count).toContainText("0 mã khớp");
  await expect(count).toContainText("mã thiếu dữ liệu");
  await box.getByText(/Mã thiếu dữ liệu \(/).click();
  await expect(box).toContainText("Chưa đủ 20 phiên khối ngoại");
  await expect(box.locator("fieldset", { hasText: "Vốn hóa" }).getByLabel("Từ 1.500 tỷ", { exact: true })).toBeVisible();
  await expect(box.locator("fieldset", { hasText: "Thanh khoản trung bình 15 phiên" }).getByLabel("Từ 100.000 cp", { exact: true })).toBeVisible();
  const save = box.getByRole("form", { name: "Lưu bộ lọc" });
  await save.getByLabel("Tên bộ lọc").fill("Ngoại mua");
  await save.getByLabel(/Nhắn Telegram/).check();
  await save.getByRole("button", { name: "Lưu bộ lọc" }).click();
  await expect(box.getByRole("group", { name: "Bộ lọc đã lưu" })).toContainText("Ngoại mua · nhắn");
  page.once("dialog", (d) => void d.accept());
  await save.getByRole("button", { name: "Xóa" }).click();
  await expect(box.getByRole("group", { name: "Bộ lọc đã lưu" })).toHaveCount(0);
});

test("the screener has no horizontal page scroll at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/watchlist");
  await expect(page.getByRole("region", { name: "Bộ lọc tín hiệu" })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("Ma trận tín hiệu sets every watched ticker against the groups of signals and adds up no score", async ({ page }) => {
  await page.goto("/watchlist");
  const box = page.getByRole("region", { name: "Ma trận tín hiệu" });
  const table = box.getByRole("table", { name: "Ma trận tín hiệu các mã theo dõi" });
  await expect(table.getByRole("row", { name: /FPT/ })).toBeVisible();
  await expect(table.getByRole("row", { name: /ACB/ })).toContainText("Ngân hàng");
  await expect(box).toContainText("Không cộng thành điểm");
  await box.getByLabel("Ngành").selectOption("Ngân hàng");
  await expect(table.getByRole("row", { name: /FPT/ })).toHaveCount(0);
  await expect(table.getByRole("row", { name: /VCB/ })).toBeVisible();
  await box.getByLabel("Cả 3 nhóm").check();
  await expect(box.getByRole("status")).toContainText("/3 mã");
});

test("Ma trận tín hiệu narrows to the held tickers or the others", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/watchlist");
  const box = page.getByRole("region", { name: "Ma trận tín hiệu" });
  const table = box.getByRole("table", { name: "Ma trận tín hiệu các mã theo dõi" });
  await expect(table.getByRole("row", { name: /FPT/ })).toBeVisible();
  const held = box.getByRole("group", { name: "Lọc theo mã đang nắm" });
  await held.getByRole("button", { name: "Chưa nắm" }).click();
  await expect(table.getByRole("row", { name: /FPT/ })).toHaveCount(0);
  await held.getByRole("button", { name: "Đang nắm" }).click();
  await expect(table.getByRole("row", { name: /FPT/ })).toBeVisible();
});
