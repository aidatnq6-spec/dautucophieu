import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Synthetic fixture data only: FPT has a 21-session history, VCB has no stored price.
test.beforeEach(async ({ context }) => signIn(context));

async function openWatchlist(page: import("@playwright/test").Page) {
  await page.goto("/watchlist");
  await expect(page.getByText("Đang tải…")).toHaveCount(0);
}

test("the watchlist shows prices and changes without recommendations", async ({ page }) => {
  await openWatchlist(page);
  const table = page.getByRole("table", { name: "Danh sách theo dõi" });
  const fpt = table.getByRole("row", { name: /FPT/ });
  await expect(fpt).toContainText("57.000");
  await expect(fpt).toContainText("+3,64%");
  await expect(fpt).toContainText("+14,00%");
  await expect(table.getByRole("row", { name: /VCB/ })).toContainText("Chưa có giá");
  await expect(page.getByText(/không phải khuyến nghị mua bán/)).toBeVisible();  // the price list's own notice (Dòng tiền has its own)
});

test("filters by index group", async ({ page }) => {
  await openWatchlist(page);
  const table = page.getByRole("table", { name: "Danh sách theo dõi" });
  await page.getByRole("radio", { name: "VN30" }).check();
  await expect(table.getByRole("row", { name: /FPT/ })).toBeVisible();
  await expect(table.getByRole("row", { name: /VCB/ })).toHaveCount(0);
});

test("the held filter sits beside the index group: VN30 and held, or VN30 and not held", async ({ page }) => {
  await seedOwner(page);
  await openWatchlist(page);
  const box = page.getByRole("region", { name: "Giá các mã theo dõi" });
  const table = box.getByRole("table", { name: "Danh sách theo dõi" });
  await box.getByRole("radio", { name: "VN30" }).check();
  const held = box.getByRole("group", { name: "Lọc theo mã đang nắm" });
  await held.getByRole("button", { name: "Đang nắm" }).click();
  await expect(table.getByRole("row", { name: /FPT/ })).toBeVisible();
  await held.getByRole("button", { name: "Chưa nắm" }).click();
  await expect(table.getByRole("row", { name: /FPT/ })).toHaveCount(0);
});

test("each index group shows its own date, and VN100 is flagged after VN30 changed", async ({ page }) => {
  await openWatchlist(page);
  await expect(page.getByTestId("groups-caption")).toContainText("VN100: danh sách lưu ngày 20/10/2026 (chưa đọc được thông báo của HOSE");
  await expect(page.getByTestId("vn100-review")).toContainText("VN30 đổi thành phần ngày 25/10/2026");
});

for (const width of [375, 1440]) {
  test(`no horizontal page scroll on the watchlist at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await openWatchlist(page);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
  });
}

test("the quadrant places each watched ticker or says why it is not drawn", async ({ page }) => {
  await openWatchlist(page);
  const box = page.getByRole("region", { name: "Bong bóng góc phần tư" });
  await expect(box.getByText("Đang tải…")).toHaveCount(0);
  await expect(box).toContainText("không khuyên mua hay bán");
  await expect(box.getByTestId("quadrant-missing")).toContainText("VCB");  // no price history stored for it
});

test("the quadrant's held filter narrows both the plot and the list", async ({ page }) => {
  await seedOwner(page);
  await openWatchlist(page);
  const box = page.getByRole("region", { name: "Bong bóng góc phần tư" });
  await expect(box.getByText("Đang tải…")).toHaveCount(0);
  const held = box.getByRole("group", { name: "Lọc theo mã đang nắm" });
  for (const [mode, isHeld] of [["Đang nắm", true], ["Chưa nắm", false]] as const) {
    await held.getByRole("button", { name: mode }).click();
    await expect(held.getByRole("button", { name: mode })).toHaveAttribute("aria-pressed", "true");
    for (const cell of await box.locator('tbody td[data-label="Đang nắm"]').all()) {
      if (isHeld) await expect(cell).not.toHaveText("—"); else await expect(cell).toHaveText("—");
    }
  }
});

for (const width of [375, 1440]) {
  test(`the list of tickers comes first and the filter stays folded until asked at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await openWatchlist(page);
    await expect(page.locator("main h2").first()).toHaveText("Danh sách theo dõi");
    await expect(page.getByRole("table", { name: "Danh sách theo dõi" }).getByRole("row", { name: /FPT/ })).toBeInViewport();  // without scrolling
    const box = page.getByRole("region", { name: "Bộ lọc tín hiệu" });
    await expect(box.getByTestId("screen-in-use")).toHaveText("Đang lọc: Định giá: Rẻ");
    await expect(box.getByTestId("screen-count")).toBeVisible();  // the answer shows, its thirty boxes do not
    await expect(box.getByLabel("Rẻ")).toBeHidden();
    await box.getByText("Chọn tiêu chí và lưu bộ lọc").click();
    await box.getByLabel("Rẻ").uncheck();
    await expect(box.getByTestId("screen-in-use")).toContainText("chưa chọn tiêu chí nào");
  });
}

test("on a phone each ticker takes two short lines", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await openWatchlist(page);
  const row = await page.getByRole("table", { name: "Danh sách theo dõi" }).getByRole("row", { name: /FPT/ }).boundingBox();
  expect(row!.height).toBeLessThan(80);
});
