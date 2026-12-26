import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Cổ phiếu của bạn theo pha kinh tế (spec 2026-12-26 WI buổi 3): reads the synthetic owner's holdings, then a full answer as the server would give it.
test("the stocks held are placed by phase and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/profile?tab=ke-hoach");
  const box = page.getByRole("region", { name: "Cổ phiếu của bạn theo pha kinh tế" });
  await expect(box).toContainText(/Chưa xếp được pha hiện tại|thuộc ngành bài nêu cho pha này/);
  await page.route("**/api/internal/phase-stocks", (route) => route.fulfill({ json: { status: "ok", now: { phase: "phục hồi", leaning: true, period: "quý III/2026" },
    phases: [{ phase: "phục hồi", gdp: "tăng", cpi: "giảm", share: "0.6000", sectors: [{ name: "Ngân hàng", share: "0.6000", symbols: ["AAA", "BBB"], beat: 3, years: 5 }] },
      { phase: "tăng nóng", gdp: "tăng", cpi: "tăng", share: "0.0000", sectors: [] }], unpriced: ["CCC"], unsorted: [], beta: { defensive: "0.2500", aggressive: "0.7500", missing: [] } } }));
  await page.reload();
  await expect(box.getByTestId("ps-now")).toContainText("60,0% cổ phiếu của bạn");
  await expect(box.getByRole("row", { name: /Phục hồi/ })).toContainText("hơn thị trường 3/5 năm");
  await expect(box).toContainText("Chưa có giá nên chưa tính: CCC.");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
