import { expect, test, type Page } from "@playwright/test";
import { signIn } from "./helpers";

// Vĩ mô in tabs (spec 2026-12-27-tab-danh-muc-vi-mo). Synthetic data only.
test.beforeEach(async ({ context }) => signIn(context));

const tab = (page: Page, name: string) => page.getByRole("tablist", { name: "Các phần của Vĩ mô" }).getByRole("tab", { name, exact: true });
const title = (page: Page, name: string) => page.getByRole("heading", { level: 2, name, exact: true });
const TITLES: Record<string, string[]> = {
  "Lãi suất & tiền tệ": ["Mốc chu kỳ lãi suất", "Thanh khoản hệ thống (thị trường mở)"],
  "Tỷ giá & vàng": ["Tỷ giá trung tâm và biên độ", "Chi phí hoán đổi ngoại tệ", "Cán cân ngoại tệ hằng tháng", "Giá vàng theo ngày"],
  "Kinh tế Việt Nam": ["Tăng trưởng GDP Việt Nam"],
  "Thế giới": ["Chiến sự Trung Đông", "Chứng khoán Mỹ", "Chứng khoán châu Á"],
  "Chu kỳ & tác động": ["Đồng hồ đầu tư", "Chuỗi tác động vĩ mô"],
  "Lịch & nhật ký": ["Lịch và nhật ký vĩ mô"],
};

test("the page opens on Tổng quan with the table of indicators, and each tab shows only its own blocks", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (r) => { if (r.url().includes("/api/internal/macro")) asked.push(new URL(r.url()).pathname); });
  await page.goto("/macro");
  await expect(title(page, "Chỉ số vĩ mô")).toBeVisible();
  await expect(title(page, "Sổ rủi ro")).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(asked.filter((p) => p.endsWith("/macro/liquidity") || p.endsWith("/macro/spread"))).toEqual([]);  // other tabs ask nothing until opened
  let before = "Chỉ số vĩ mô";
  for (const [name, titles] of Object.entries(TITLES)) {
    await tab(page, name).click();
    for (const t of titles) await expect(title(page, t)).toBeVisible();
    await expect(title(page, before)).toBeHidden();
    before = titles[0];
  }
});

test("links to Sổ rủi ro and to the calendar open their tabs", async ({ page }) => {
  await page.goto("/macro#lich-vi-mo");
  await expect(tab(page, "Lịch & nhật ký")).toHaveAttribute("aria-selected", "true");
  await expect(title(page, "Lịch và nhật ký vĩ mô")).toBeInViewport();
  await tab(page, "Tổng quan").click();
  await page.getByTestId("tom-tat-hanh_lang").getByRole("link").click();  // a block of a tab not opened yet
  await expect(tab(page, "Lãi suất & tiền tệ")).toHaveAttribute("aria-selected", "true");
  await expect(title(page, "Hành lang lãi suất điều hành")).toBeInViewport();
  await page.goto("/macro#so-rui-ro");
  await expect(tab(page, "Tổng quan")).toHaveAttribute("aria-selected", "true");
  await expect(title(page, "Sổ rủi ro")).toBeInViewport();
});
