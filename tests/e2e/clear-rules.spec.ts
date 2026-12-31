import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Mã theo dõi theo các quy tắc có kết quả rõ (spec 2026-12-27).
test("each ticker shows its own clear rules, the shared ones only counted, and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1280, height: 900 });
  const rule = (id: string, text: string, over: object) => ({ id, text, lesson: "Bài 03", way: "worse", as_told: true, state: true, gaps: { "20": -0.009 }, matched: 2, common: false, ...over });
  const rules = { ma: rule("ma", "Giá dưới MA50 thì giảm tiếp", { common: true }), hinge: rule("hinge", "Còn trong nến bản lề tuần", { gaps: { "60": -0.033 }, faded_from: "2021-07-01" }),
    chase: rule("chase", "Mua đuổi ngay phiên bùng nổ", { way: "better", as_told: false, state: false, gaps: { "20": 0.014 } }), ...Object.fromEntries([1, 2, 3, 4, 5].map((n) => [`w${n}`, rule(`w${n}`, `Quy tắc xấu số ${n}`, {})])) };
  const at = (id: string, ago = 0) => ({ id, ago, on: "2026-12-22" });
  let asked = 0;  // the first time the board is still being worked out and the proxy gives up: the page asks again by itself (31/12/2026)
  await page.route("**/api/internal/trend/clear-rules", (route) => asked++ === 0 ? route.fulfill({ status: 502, json: { code: "bridge_unavailable", message: "Dịch vụ nội bộ chưa sẵn sàng." } }) : route.fulfill({ json: { date: "2026-12-25", month: "2026-12", rules, compared: ["Nhóm giao dịch vừa vượt đỉnh"], short: [], no_candles: ["TCX"], missing: [], held: ["FPT"], changes: { since: "2026-12-24", came: { hinge: ["FPT", "HPG"] }, gone: { ma: ["HPG"] } },
    rows: [{ symbol: "VCB", close: 60, thin: false, matches: [1, 2, 3, 4, 5].map((n) => at(`w${n}`)) }, { symbol: "FPT", close: 100, thin: false, matches: [at("ma"), at("hinge"), at("chase", 3)] }, { symbol: "HPG", close: 20, thin: true, matches: [at("ma")] }] } }));
  await page.goto("/trend");
  const box = page.getByRole("region", { name: "Mã theo dõi theo các quy tắc có kết quả rõ" });
  await expect(box.getByTestId("cr-common")).toContainText("Giá dưới MA50 thì giảm tiếp: 2 trong 3 mã");
  await expect(box.getByTestId("cr-common").locator("ul")).toBeHidden();
  await box.getByTestId("cr-common").locator("summary").click();
  await expect(box.getByTestId("cr-common").locator("ul")).toBeVisible();
  const notes = box.getByTestId("notes");
  await expect(notes.locator("p").first()).toBeHidden();  // closed at first (spec 2026-12-28-gom-chu-bieu-do-design.md)
  await notes.locator("summary").click();
  await expect(notes.locator("p").first()).toBeVisible();
  await expect(notes).toContainText("chỉ còn 3 trong 21");
  await expect(notes).toContainText("Mã có từ 5 quy tắc xấu riêng đứng đầu bảng");
  const fpt = box.getByRole("row", { name: /FPT/ });
  // One line per ticker (spec 2026-12-27, Rút gọn): the rules open on a tap, all at once with the button; a ticker with 5 bad ones of its own starts open.
  const text = (name: string) => box.getByRole("row", { name }).getByText(/sau \d+ phiên/).first();
  await expect(fpt.locator("summary")).toHaveText("1 xấu · 1 tốt");
  await expect(text("FPT")).toBeHidden();
  await expect(box.getByRole("row", { name: /VCB/ }).locator("summary")).toHaveText("5 xấu");
  await expect(text("VCB")).toBeVisible();
  await expect(box.getByRole("row", { name: /HPG/ })).toContainText("không có");
  await box.getByRole("button", { name: "Mở tất cả" }).click();
  await expect(text("FPT")).toBeVisible();
  await box.getByRole("button", { name: "Thu gọn" }).click();
  await expect(text("FPT")).toBeHidden();
  await expect(text("VCB")).toBeVisible();
  await fpt.locator("summary").click();
  await expect(text("FPT")).toBeVisible();
  await expect(fpt).toContainText("−3,3% sau 60 phiên; không còn rõ từ 7/2021; đang có");
  await expect(fpt.getByText("không còn rõ từ 7/2021")).toHaveCount(1);
  await expect(notes).toContainText("1 trong 8 quy tắc ghi “không còn rõ từ 7/2021”");
  await expect(fpt).toContainText("+1,4% sau 20 phiên; kết quả trái với bài; 3 phiên trước (22/12/2026)");
  await expect(fpt).not.toContainText("MA50");
  await expect(box.getByRole("row", { name: /HPG/ })).toContainText("giao dịch dưới 10 tỷ đồng một phiên");
  await expect(box).toContainText("chỉ xét quy tắc theo giá đóng cửa: TCX");
  const changes = box.getByRole("group", { name: "Thay đổi quy tắc từ phiên trước" });
  await expect(changes).toContainText("so với phiên 24/12/2026");
  await expect(changes.getByText("Thêm (xấu) Còn trong nến bản lề tuần")).toBeVisible();
  await expect(changes.getByText("Hết (xấu)")).toBeHidden();  // a rule of the whole market, folded
  await changes.getByText("1 thay đổi của quy tắc chung cả thị trường").click();
  await expect(changes.getByText("Hết (xấu)")).toBeVisible();
  await expect(changes).toContainText("Hết (xấu) Giá dưới MA50 thì giảm tiếp: HPG");
  if (process.env.SHOT_TAB) { await page.setViewportSize({ width: 1440, height: 1800 }); await page.reload(); await page.waitForTimeout(3000); await page.screenshot({ path: process.env.SHOT_TAB, fullPage: true }); await page.setViewportSize({ width: 1280, height: 900 }); }
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(changes).not.toContainText("HPG");
  await expect(box.getByRole("table")).not.toContainText("HPG");
  // Narrow screen: one line per ticker, the rest on a tap (spec 2026-12-28-mot-dong-moi-ma-design.md).
  await page.setViewportSize({ width: 375, height: 900 });
  await expect(box.getByRole("table")).toHaveCount(0);
  const line = box.getByRole("listitem").filter({ hasText: "chung" }).filter({ hasText: "FPT" });
  await expect(line.locator("summary")).toHaveText("1 xấu · 1 tốt · chung 1 trong 1");
  await expect(line.getByText(/sau 60 phiên/)).toBeHidden();
  await line.locator("summary").click();
  await expect(line.getByText(/sau 60 phiên/)).toBeVisible();
  await box.getByRole("button", { name: "Tất cả", exact: true }).click();
  await expect(box.getByRole("listitem").filter({ hasText: "VCB" }).getByText(/sau 20 phiên/).first()).toBeVisible();  // 5 bad ones: open at first
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
