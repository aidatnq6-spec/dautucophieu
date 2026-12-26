import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

// Capital needed for a monthly income at an assumed rate, income today, and time to the goal with monthly contributions.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

test("a monthly income goal shows the capital needed and the estimate, in today's money", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" });
  await expect(box.getByLabel("Dòng tiền mong muốn mỗi tháng (đ)")).toBeEnabled();
  await box.getByLabel("Dòng tiền mong muốn mỗi tháng (đ)").fill("");
  await box.getByLabel("Dòng tiền mong muốn mỗi tháng (đ)").pressSequentially("10000000");
  await box.getByLabel("Tỷ suất dòng tiền giả định (%/năm)").fill("6");
  await box.getByRole("button", { name: "Tính mục tiêu" }).click();
  await expect(box.getByTestId("pi-required")).toHaveText("2.000.000.000 đ");  // 10 tr × 12 / 6%
  await expect(box.getByTestId("pi-when")).toHaveText(/Đã đạt|khoảng \d+ năm|khoảng \d+ tháng|Chưa đạt trong 50 năm/);
  await expect(box).toContainText("trừ lạm phát khỏi tỷ suất");  // the real-return line (22/11/2026)
  await expect(box).toContainText("Thử mốc tự do bằng lịch sử: chưa tính được, chưa có CPI bình quân năm");  // the fixture has no such file: said, not guessed
});

test("no horizontal scroll on the profile page at 375px with the goal", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/profile?tab=dong-tien");
  await expect(page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("income today is counted layer by layer: deposits, bonds at their coupon, last year's cash dividends", async ({ page }) => {
  await seedOwner(page);
  const { call } = await import("./helpers");
  expect((await call(page, "POST", "macro/deposit_12m/observations", { date: "2026-04-30", value: "5,6" })).ok()).toBe(true);
  const current = await (await call(page, "GET", "equity-budget")).json();
  await call(page, "PUT", "equity-budget", { layers: { deposit: "600000000", bond: "120000000", gold: "50000000", crypto: "0" }, reserve: "0",
    expected_version: current.version, request_id: `pi-eb-${Date.now()}` });
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" });
  await expect(box.getByLabel("Lãi suất trái phiếu (%/năm)")).toBeEnabled();
  await box.getByLabel("Lãi suất trái phiếu (%/năm)").fill("7");
  await box.getByRole("button", { name: "Tính mục tiêu" }).click();
  const lines = box.getByRole("list", { name: "Dòng tiền hiện tại theo lớp" });
  await expect(lines).toContainText("Trái phiếu (7%/năm): 700.000 đ/tháng");
  await expect(lines).toContainText(/Tiền gửi \([\d,]+%\/năm\): [\d.]+ đ\/tháng/);
  await expect(lines).toContainText(/Cổ tức tiền mặt 12 tháng: [\d.]+ đ\/tháng/);
  await expect(lines).toContainText("Vàng, tiền mặt, tiền số: không tạo dòng tiền");
  await expect(box).toContainText(/~[\d.]+ đ\/tháng · đạt \d{1,3}(,\d)?% mục tiêu/);  // e.g. "đạt 22% mục tiêu", never "0,22%"
  // The path of today's capital plus the monthly contribution, at three rates the owner sets: an illustration, labelled so.
  const path = box.getByRole("region", { name: "Đường tăng trưởng tài sản" });
  await expect(path.getByRole("img")).toBeVisible();
  await expect(path).toContainText("giả định");
  await expect(path.getByLabel("Lợi suất cơ sở (%/năm)")).toHaveValue("6");
  await expect(path).not.toContainText("sức mua hôm nay");
  await path.getByLabel("Lạm phát giả định (%/năm)").fill("3");
  await expect(path).toContainText("Cơ sở theo sức mua hôm nay");
  await path.getByText("Xem số liệu theo năm").click();
  await path.getByLabel("Số năm").fill("5");
  await expect(path.getByRole("table", { name: "Tăng trưởng tài sản theo năm" }).locator("tbody tr")).toHaveCount(6);  // today and five year ends
  await path.getByLabel("Lợi suất thấp (%/năm)").fill("abc");
  await expect(path.getByRole("alert")).toContainText("Lợi suất phải là số");
  await path.getByLabel("Lợi suất thấp (%/năm)").fill("4");
  await page.setViewportSize({ width: 375, height: 900 });
  await expect(path.getByRole("img")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("a stock yield entered by hand replaces last year's dividends", async ({ page }) => {
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" });
  await expect(box.getByLabel("Lợi suất cổ phiếu (%/năm)")).toBeEnabled();
  await box.getByLabel("Lợi suất cổ phiếu (%/năm)").fill("12");
  await box.getByRole("button", { name: "Tính mục tiêu" }).click();
  const lines = box.getByRole("list", { name: "Dòng tiền hiện tại theo lớp" });
  await expect(lines).toContainText(/Cổ phiếu \(12%\/năm, bạn nhập\): [\d.]+ đ\/tháng/);
  await expect(lines).not.toContainText("Cổ tức tiền mặt 12 tháng");
  await box.getByLabel("Lợi suất cổ phiếu (%/năm)").fill("");
  await box.getByRole("button", { name: "Tính mục tiêu" }).click();
  await expect(lines).toContainText("Cổ tức tiền mặt 12 tháng");
});

test("the two higher levels of spending are kept with the goal", async ({ page }) => {
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" });
  await expect(box.getByLabel("Mức tự do: chi tiêu mỗi tháng (đ)")).toBeEnabled();
  await box.getByLabel("Dòng tiền mong muốn mỗi tháng (đ)").fill("10000000");
  await box.getByLabel("Tỷ suất dòng tiền giả định (%/năm)").fill("6");
  await box.getByLabel("Mức tự do: chi tiêu mỗi tháng (đ)").fill("30000000");
  await box.getByRole("button", { name: "Tính mục tiêu" }).click();
  await expect(box.getByTestId("pi-required")).toBeVisible();
  await page.reload();
  await expect(box.getByLabel("Mức tự do: chi tiêu mỗi tháng (đ)")).toHaveValue("30.000.000");
});


test("the growth chart keeps its text at reading size, tells when the goal is reached, and shows a year under the pointer", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" });
  await expect(box.getByLabel("Dòng tiền mong muốn mỗi tháng (đ)")).toBeEnabled();
  await box.getByLabel("Dòng tiền mong muốn mỗi tháng (đ)").fill("10000000");
  await box.getByLabel("Tỷ suất dòng tiền giả định (%/năm)").fill("6");
  await box.getByRole("button", { name: "Tính mục tiêu" }).click();
  const path = box.getByRole("region", { name: "Đường tăng trưởng tài sản" });
  for (const width of [1440, 375]) {
    await page.setViewportSize({ width, height: 900 });
    const chart = path.getByRole("img");
    await expect(chart).toBeVisible();
    await expect.poll(() => chart.evaluate((el) => Math.abs(el.getBoundingClientRect().width - Number(el.getAttribute("viewBox")!.split(" ")[2])))).toBeLessThan(2);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(path.getByTestId("gp-card-1")).toContainText(/vốn cần có/i);
  const chart = path.getByRole("img");
  await chart.hover();  // scrolls to it: the page is long
  await expect(path.getByTestId("gp-tip")).toContainText("Cơ sở");
  await page.mouse.move(0, 0);
  await expect(path.getByTestId("gp-tip")).toHaveCount(0);
});


test("the three levels follow a new spending figure without a reload", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/profile?tab=dong-tien");
  const levels = page.getByRole("region", { name: "Ba mức tự do tài chính" });
  await expect(levels).toBeVisible();
  const health = page.getByRole("region", { name: "Sức khỏe tài chính" });
  await health.getByLabel("Thu nhập hằng tháng (đ)").fill("20000000");
  await health.getByLabel("Chi tiêu hằng tháng (đ)").fill("7654321");
  await health.getByLabel("Năm sinh").fill("1985");
  await health.getByRole("button", { name: "Kiểm tra" }).click();
  await expect(levels).toContainText("7.654.321 đ");
});

test("saving the asset book keeps what is being typed in the sections that recompute", async ({ page }) => {
  await seedOwner(page);
  // answered here: the suite shares one store and other specs need it to have no Sổ tài sản
  await page.route("**/api/internal/deposit-book", async (route) => {
    if (route.request().method() !== "PUT") return route.continue();
    await route.fulfill({ json: await (await call(page, "GET", "deposit-book")).json() });
  });
  await page.goto("/profile?tab=tai-san");
  const tabs = page.getByRole("tablist", { name: "Các phần của hồ sơ" });
  const tower = page.getByRole("region", { name: "Tháp tài sản" });
  const goal = page.getByRole("region", { name: "Mục tiêu dòng tiền thụ động" });
  await expect(tower.getByLabel("Vàng (đ)")).toBeEnabled();
  await tower.getByLabel("Vàng (đ)").fill("123456");
  await tabs.getByRole("tab", { name: "Dòng tiền & mục tiêu" }).click();
  await expect(goal.getByLabel("Mức độc lập: chi tiêu mỗi tháng (đ)")).toBeEnabled();
  await goal.getByLabel("Mức độc lập: chi tiêu mỗi tháng (đ)").fill("654321");
  await tabs.getByRole("tab", { name: "Tài sản" }).click();
  const saved = page.waitForResponse((r) => r.url().endsWith("/deposit-book") && r.request().method() === "PUT");
  await page.getByLabel("Cộng thêm tiền mặt trong tài khoản chứng khoán tính từ sổ giao dịch").click();
  await saved;
  await page.waitForTimeout(800);
  await expect(tower.getByLabel("Vàng (đ)")).toHaveValue("123.456");
  await tabs.getByRole("tab", { name: "Dòng tiền & mục tiêu" }).click();
  await expect(goal.getByLabel("Mức độc lập: chi tiêu mỗi tháng (đ)")).toHaveValue("654.321");
});
