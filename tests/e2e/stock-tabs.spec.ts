import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// A ticker's page in tabs (spec 2026-12-22-tab-trang-ma). Synthetic fixture: FPT, VCB, ACB are watched; VNM is not.
test.beforeEach(async ({ context }) => signIn(context));

const tabs = (page: import("@playwright/test").Page) => page.getByRole("tablist", { name: /Các phần của trang/ });
const tab = (page: import("@playwright/test").Page, name: string) => tabs(page).getByRole("tab", { name, exact: true });

test("the page opens on Tổng quan and shows only its blocks", async ({ page }) => {
  await page.goto("/research/FPT");
  await expect(page.getByRole("region", { name: "Thông tin nhanh" })).toBeVisible();
  await expect(tab(page, "Tổng quan")).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("region", { name: "Định giá tham khảo" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Bảng số tài chính" })).toBeHidden();
  await expect(page.getByRole("region", { name: "Sự kiện" })).toBeHidden();
  await expect(page.getByRole("tabpanel")).toHaveAttribute("aria-labelledby", "stock-tab-tong-quan");
});

test("a tab changes the address and its blocks, and Back returns to the tab before", async ({ page }) => {
  await page.goto("/research/FPT");
  await tab(page, "Tài chính").click();
  await expect(page).toHaveURL(/\/research\/FPT#tai-chinh$/);
  await expect(page.getByRole("region", { name: "Bảng số tài chính" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Định giá tham khảo" })).toBeHidden();
  await tab(page, "Cổ đông & sự kiện").click();
  await expect(page.getByRole("region", { name: "Sự kiện" })).toBeVisible();
  await page.goBack();
  await expect(tab(page, "Tài chính")).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("region", { name: "Bảng số tài chính" })).toBeVisible();
});

test("a link to a block opens the tab that holds it", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 700 });
  await page.goto("/research/FPT#so-sanh-cung-nganh");
  await expect(tab(page, "Ngành")).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("region", { name: "So sánh cùng ngành" })).toBeInViewport();
});

test("an unknown hash opens Tổng quan", async ({ page }) => {
  await page.goto("/research/FPT#khong-co");
  await expect(tab(page, "Tổng quan")).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("region", { name: "Định giá tham khảo" })).toBeVisible();
  await page.goto("/research/FPT#%E1");  // malformed, not a crash
  await expect(tab(page, "Tổng quan")).toHaveAttribute("aria-selected", "true");
});

test("arrow keys, Home and End move between tabs", async ({ page }) => {
  await page.goto("/research/FPT");
  await tab(page, "Tổng quan").focus();
  await page.keyboard.press("ArrowRight");
  await expect(tab(page, "Tài chính")).toHaveAttribute("aria-selected", "true");
  await expect(tab(page, "Tài chính")).toBeFocused();
  await page.keyboard.press("End");
  await expect(tab(page, "Tất cả")).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("Home");
  await expect(tab(page, "Tổng quan")).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("ArrowLeft");
  await expect(tab(page, "Tất cả")).toHaveAttribute("aria-selected", "true");
});

test("Tất cả shows every block in the page's order", async ({ page }) => {
  await page.goto("/research/FPT#tat-ca");
  for (const name of ["Định giá tham khảo", "Bảng số tài chính", "So sánh cùng ngành", "Sự kiện"]) await expect(page.getByRole("region", { name })).toBeVisible();
  await expect(page.getByRole("heading", { level: 2, name: "Giả định định giá và nguồn" })).toBeVisible();
});

test("tabs without a block are left out of the bar", async ({ page }) => {
  await page.goto("/research/VNM");
  await expect(tab(page, "Tổng quan")).toBeVisible();
  await expect(tab(page, "Tài liệu & AI")).toBeVisible();
  await expect(tab(page, "Tài chính")).toHaveCount(0);
  await expect(tab(page, "Thuyết minh & rủi ro")).toHaveCount(0);
});

test("the tab bar scrolls inside itself on a phone, the page does not scroll sideways", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/research/FPT");
  await expect(tab(page, "Tổng quan")).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("a block of another tab asks for nothing until its tab opens, and loads again when reopened", async ({ page }) => {
  const peers: string[] = [];
  page.on("request", (r) => { if (r.url().includes("/api/internal/fairvalue/peers/FPT")) peers.push(r.url()); });
  await page.goto("/research/FPT");
  await expect(page.getByRole("region", { name: "Định giá tham khảo" })).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(peers).toEqual([]);
  await tab(page, "Ngành").click();
  await expect(page.getByRole("region", { name: "So sánh cùng ngành" })).toBeVisible();
  await expect.poll(() => peers.length).toBeGreaterThan(0);
  const first = peers.length;  // next dev runs effects twice, so one opening can ask twice
  await tab(page, "Tổng quan").click();
  await tab(page, "Ngành").click();
  await expect.poll(() => peers.length).toBeGreaterThan(first);
});

test("Tổng quan sums up Chất lượng báo cáo and its link opens the full list", async ({ page }) => {
  await page.goto("/research/FPT");
  const line = page.getByTestId("quality-summary");
  await expect(line).toContainText("F-Score năm");
  await expect(page.getByRole("region", { name: "Chất lượng báo cáo FPT" })).toHaveCount(0);
  await line.getByRole("link", { name: "Xem ở tab Thuyết minh & rủi ro" }).click();
  await expect(tab(page, "Thuyết minh & rủi ro")).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("region", { name: "Chất lượng báo cáo FPT" })).toBeVisible();
});

test("CAPM and the multiples charts sit on the Định giá tab", async ({ page }) => {
  await page.goto("/research/FPT");
  await expect(page.getByRole("region", { name: "Định giá tham khảo" })).toBeVisible();
  await expect(page.getByRole("figure", { name: "P/E lịch sử FPT" })).toHaveCount(0);
  await tab(page, "Định giá").click();
  const capital = page.getByRole("region", { name: "Chi phí vốn và bội số" });
  await expect(capital.getByRole("figure", { name: "P/E lịch sử FPT" })).toBeVisible();
  await expect(capital.getByRole("group", { name: "CAPM FPT" })).toBeVisible();
});

test("a link to a source on Tài liệu & AI opens that tab", async ({ page }) => {
  await page.goto("/research/FPT#tat-ca");
  const first = page.getByRole("heading", { level: 2, name: "Nguồn và bằng chứng" }).locator("xpath=following-sibling::*//li[@id]").first();
  const id = await first.getAttribute("id");
  test.skip(!id, "the fixture has no source for FPT");
  await page.goto("/watchlist");  // a fresh visit: from Tất cả a link to a block keeps Tất cả open
  await page.goto(`/research/FPT#${id}`);
  await expect(tab(page, "Tài liệu & AI")).toHaveAttribute("aria-selected", "true");
});

test("the year view of Bảng số tài chính draws the DuPont tree, ROE at the top", async ({ page }) => {
  // The fixture's years have no total assets, so no DuPont line: the five lines of the last two years are put into the answer here.
  const lines: Record<string, [string, string]> = { dupont_roe: ["0.1500", "0.1200"], dupont_roa: ["0.0800", "0.0800"], equity_multiplier: ["1.88", "1.50"],
    dupont_margin: ["0.1000", "0.1250"], asset_turnover: ["0.80", "0.64"] };
  await page.route("**/api/internal/fairvalue/statements/FPT", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    for (const row of body.years.rows) {
      if (row.key in lines) row.values = row.values.map((v: string | null, i: number, all: unknown[]) => (i >= all.length - 2 ? lines[row.key][i - all.length + 2] : v));
    }
    await route.fulfill({ response, json: body });
  });
  await page.goto("/research/FPT#tai-chinh");
  const box = page.getByRole("region", { name: "Bảng số tài chính" });
  await box.getByRole("radio", { name: "Năm" }).click();
  const tree = box.getByRole("figure", { name: "Cây DuPont 2025" });
  await expect(tree).toBeVisible();
  await expect(tree.getByTestId("dt-dupont_roe")).toContainText("12,0%");
  await expect(tree.getByTestId("dt-dupont_roe")).toContainText("2024: 15,0% ▼ giảm");
  await expect(tree.getByTestId("dt-dupont_margin")).toContainText("2024: 10,0% ▲ tăng");
  await box.getByRole("radio", { name: "Quý" }).click();
  await expect(tree).toHaveCount(0);
});

test("the year view draws the cash cycle: tồn kho and thu tiền above zero, trả người bán below, the CCC dot", async ({ page }) => {
  // Bài Chỉ số hoạt động HPG (22/12/2026): the fixture's years have no inventory, so the four day lines of the last two years are put in here.
  const lines: Record<string, [string | null, string]> = { dio: [null, "115.0"], dso: [null, "10.9"], dpo: [null, "58.2"], ccc: [null, "67.7"] };
  await page.route("**/api/internal/fairvalue/statements/FPT", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    for (const row of body.years.rows) {
      if (row.key in lines) row.values = row.values.map((v: string | null, i: number, all: unknown[]) => (i >= all.length - 2 ? lines[row.key][i - all.length + 2] : v));
    }
    await route.fulfill({ response, json: body });
  });
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/research/FPT#tai-chinh");
  const box = page.getByRole("region", { name: "Bảng số tài chính" });
  await box.getByRole("radio", { name: "Năm" }).click();
  const chart = box.getByRole("figure", { name: /^Chu kỳ tiền/ });
  await expect(chart).toBeVisible();
  await expect(chart.getByRole("img")).toHaveAttribute("aria-label", /tồn kho 115 ngày, thu tiền 10,9 ngày, trả người bán 58,2 ngày, chu kỳ 67,7 ngày/);
  await expect(chart).toContainText("Để trống");  // the year before has no days
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)).toBe(false);
  await box.getByRole("radio", { name: "Quý" }).click();
  await expect(chart).toHaveCount(0);
});
