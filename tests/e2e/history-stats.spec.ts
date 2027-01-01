import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Thống kê lịch sử on the fixture's stored VN-Index closes: the page and its horizon switch.
test.beforeEach(async ({ context }) => signIn(context));

test("Thống kê lịch sử shows the P/E groups and the lights' check, and the horizon can be changed", async ({ page }) => {
  await page.goto("/history#tat-ca");
  await expect(page.getByRole("heading", { level: 1, name: "Thống kê lịch sử" })).toBeVisible();
  await expect(page.getByRole("table", { name: "VN-Index sau đó theo nhóm P/E" })).toBeVisible();
  await expect(page.getByTestId("light-history-oil")).toContainText("Giá dầu WTI");
  await expect(page.getByTestId("history-summary")).toContainText("không phải dự báo hay khuyến nghị");
  await expect(page.getByTestId("history-summary")).toContainText("không dùng AI");
  await expect(page.getByRole("table", { name: "VN-Index sau cú sốc", exact: true })).toContainText("VN-Index giảm từ 3% trong một phiên");
  await expect(page.getByRole("table", { name: "VN-Index sau đó theo nhóm P/E" })).toContainText("Giảm sâu nhất trong kỳ: tệ nhất");
  await expect(page.getByRole("table", { name: "VN-Index sau cú sốc chồng cú sốc" })).toContainText("khi đang dưới trung bình 200 phiên");
  await page.getByRole("radio", { name: "500 phiên" }).click();
  await expect(page.getByRole("table", { name: "VN-Index sau đó theo nhóm P/E" })).toContainText(/không đủ dữ liệu cho kỳ này|chưa có mẫu/);  // the fixture's history is short for 500 sessions
  await page.getByRole("radio", { name: "60 phiên" }).click();
  await expect(page.getByRole("radio", { name: "60 phiên" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("region", { name: "Số phiên nhìn tới" })).toContainText("VN-Index 60 phiên sau");
  await expect(page.getByRole("navigation", { name: "Điều hướng chính" }).getByRole("link", { name: "Thống kê lịch sử" })).toBeVisible();
});

test("two conditions can be chosen and the four combinations are shown with today's conditions", async ({ page }) => {
  await page.goto("/history#vi-mo");
  const box = page.getByRole("region", { name: "Trạng thái vĩ mô hai điều kiện" });
  await expect(box.getByRole("table", { name: "Vĩ mô hôm nay" })).toContainText("Lạm phát (CPI) tăng so với 3 tháng trước");
  await box.getByLabel("Điều kiện B").selectOption("oil_up");
  const table = box.getByRole("table", { name: "VN-Index sau đó theo hai điều kiện" });
  await expect(table.getByRole("row")).toHaveCount(6);  // header, four combinations, every day
  await expect(box).toContainText("B: Giá dầu tăng trong 3 tháng");
  await box.getByRole("radio", { name: "2%" }).click();
  await expect(box.getByRole("table", { name: "Vĩ mô hôm nay" })).toContainText("Tỷ giá USD/VND tăng hơn 2% trong 3 tháng");
});

test("the page opens on Mua lúc này, one tab at a time, and a block asks for its numbers only once its tab is open", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (r) => { const m = /history-stats\/([a-z-]+)/.exec(r.url()); if (m) asked.push(m[1]); });
  await page.goto("/history");
  const tabs = page.getByRole("tablist", { name: "Các phần của Thống kê lịch sử" });
  await expect(tabs.getByRole("tab")).toHaveText(["Mua lúc này", "Vĩ mô & cú sốc", "Chu kỳ VN-Index", "Cách mua", "Kiểm chứng quy tắc", "Tất cả"]);
  await expect(tabs.getByRole("tab", { name: "Mua lúc này" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("region", { name: "Mua ở mức P/E này thì sau đó ra sao" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Rẻ như 2022, nhưng khác gì" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Sau một cú sốc thì sao" })).toHaveCount(0);
  expect(asked.filter((a) => !["cheap", "year-low", "deep-stocks"].includes(a))).toEqual([]);

  const horizon = page.getByRole("region", { name: "Số phiên nhìn tới" });
  await horizon.getByRole("radio", { name: "60 phiên" }).click();
  await tabs.getByRole("tab", { name: "Vĩ mô & cú sốc" }).click();
  await expect(page).toHaveURL(/\/history#vi-mo$/);
  await expect(horizon.getByRole("radio", { name: "60 phiên" })).toHaveAttribute("aria-checked", "true");  // one choice for both tabs
  for (const name of ["Sau một cú sốc thì sao", "Trạng thái vĩ mô hai điều kiện", "Kiểm tra ngưỡng đèn bằng lịch sử"]) await expect(page.getByRole("region", { name })).toBeVisible();

  await tabs.getByRole("tab", { name: "Chu kỳ VN-Index" }).click();
  await expect(horizon).toBeHidden();  // nothing here looks a chosen number of sessions ahead
  await expect(page.getByTestId("history-summary")).toBeVisible();
  for (const name of ["Chu kỳ VN-Index bằng ngày thật", "Các lần MA50 cắt MA200 của VN-Index", "Độ trễ khi xác nhận đỉnh, đáy VN-Index", "Các đợt Stochastic tháng cao của VN-Index"]) await expect(page.getByRole("region", { name })).toBeVisible();
  expect(asked).not.toContain("rules");
  await page.goBack();
  await expect(tabs.getByRole("tab", { name: "Vĩ mô & cú sốc" })).toHaveAttribute("aria-selected", "true");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
