import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Kiểm tra cách đếm của bạn (spec 2026-12-28-song-elliott-design.md, bước 3).
const LEAD = 9;
const TURNS = [100, 120, 105, 150, 118, 160];  // the fourth wave falls into the first: one rule broken

test("the owner picks the points of a count, sees which rule breaks, takes one back, and finds it kept", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1440, height: 1000 });
  const levels = TURNS.flatMap((p, k) => (k === 0 ? [p] : Array.from({ length: 10 }, (_, i) => TURNS[k - 1] + ((p - TURNS[k - 1]) * (i + 1)) / 10)));
  await page.route("**/api/internal/trend/chart/FPT/1D", async (route) => {
    const real = await (await route.fetch()).json();
    // the real days, which the other lines of the chart share; the nine before the count stay level
    const bars = real.bars.map((b: { t: string }, i: number) => { const p = i < LEAD ? 110 : levels[i - LEAD]; return { t: b.t, o: String(p), h: String(p + 0.5), l: String(p - 0.5), c: String(p), v: 1000 + i }; });
    await route.fulfill({ json: { ...real, bars } });
  });
  const open = async () => {
    await page.goto("/trend#tra-ma");
    await page.getByRole("region", { name: "Bảng giá và biểu đồ" }).getByRole("table", { name: "Bảng giá" }).getByRole("row", { name: /FPT/ }).click();
    await expect(page.getByTestId("tb-chart-caption")).toContainText("60 nến");
    await expect(page.getByTestId("tb-canvas")).toHaveAttribute("data-ready", "1D");
  };
  await open();
  const box = page.getByRole("group", { name: "Biểu đồ FPT" }), canvas = box.getByTestId("tb-canvas"), count = box.getByRole("group", { name: "Cách đếm của bạn" });
  await expect(count).toHaveCount(0);
  await box.getByRole("button", { name: "Đếm sóng" }).click();
  await expect(count).toContainText("Bấm vào điểm 0");
  // 60 candles and 3 empty places over the width of the price pane; its right scale takes the rest
  const pane = (await canvas.locator("table tr").first().locator("td").nth(1).boundingBox())!;
  const press = async (i: number, side: "top" | "bottom") => { await page.mouse.click(pane.x + (pane.width * (i + LEAD + 0.5)) / 63, pane.y + pane.height * (side === "top" ? 0.03 : 0.95)); };
  for (const [k, i] of [0, 10, 20, 30, 40].entries()) {
    await press(i, k % 2 ? "top" : "bottom");
    await expect(count.getByRole("status")).toContainText(`Bấm vào điểm ${k + 1}`);
  }
  const found = count.getByRole("list", { name: "Kết quả kiểm tra" });
  await expect(found).toContainText("Phạm: Sóng 4 về 117,50");
  await expect(count).toContainText(/0: 99,50 \([\d/]+\) · 1: 120,50 \([\d/]+\) · 2: 104,50/);
  await expect(count).toContainText("phạm 1 nguyên tắc");
  await press(20, "top");
  await expect(count.getByRole("alert")).toContainText("Điểm 5 phải nằm sau điểm 4");
  await press(50, "top");
  await expect(found).toContainText("Sóng 3 không ngắn nhất");
  await expect(box.getByRole("button", { name: "Con trỏ" })).toHaveAttribute("aria-pressed", "true");  // six points: the chart scrolls again
  await expect(box.getByRole("list", { name: "Hình vẽ" })).toHaveCount(0);  // no drawing was saved
  if (process.env.SHOT_COUNT) await box.screenshot({ path: process.env.SHOT_COUNT });
  await count.getByRole("button", { name: "Bỏ điểm cuối" }).click();
  await expect(count).toContainText("Sóng 3 không được ngắn nhất: cần đủ điểm 5");
  await open();
  await expect(count).toContainText("phạm 1 nguyên tắc");  // kept on this browser
  await page.setViewportSize({ width: 375, height: 900 });
  if (process.env.SHOT_COUNT) await count.screenshot({ path: process.env.SHOT_COUNT.replace(".png", "-phone.png") });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByRole("radio", { name: "Tuần" }).click();
  await expect(box.getByRole("button", { name: "Đếm sóng" })).toHaveCount(0);  // the daily chart only
  await expect(count).toHaveCount(0);
  await box.getByRole("radio", { name: "Ngày" }).click();
  await count.getByRole("button", { name: "Xóa cách đếm" }).click();
  await expect(count).toHaveCount(0);
});
