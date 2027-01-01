import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// VN-Index ở đáy 1 năm và Dư nợ cho vay của công ty chứng khoán (specs 2027-01-01).
test("the past year lows stand beside usual days, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  const told = (counted: number, up: number, median: number | null) => ({ counted, up, median });
  await page.route("**/api/internal/history-stats/year-low", (route) => route.fulfill({ json: { reason: null, from: "2000-07-28", date: "2026-12-31", close: 1579.95, low: { date: "2026-12-28", close: 1556.94 },
    above_low: 0.0148, off_high: -0.1805, open: "2026-12-24", finished: 12, deeper: 8, recent: told(5, 4, 0.0796),
    table: [{ sessions: 60, low: told(12, 7, 0.0213), usual: told(307, 172, 0.0133), falling: told(339, 188, 0.0147) }],
    rows: [{ date: "2026-12-24", close: 1571.11, off_high: -0.1851, further: -0.009, further_after: 2, finished: false, after60: null, after250: null },
      { date: "2019-01-03", close: 878.22, off_high: -0.2708, further: 0, further_after: 0, finished: true, after60: 0.1238, after250: 0.099 }] } }));
  await page.goto("/history#mua-luc-nay");
  const box = page.getByRole("region", { name: "VN-Index ở đáy 1 năm: các lần trước ra sao" });
  await expect(box.getByTestId("yl-now")).toContainText("cao hơn đáy 1 năm 1,5%");
  await expect(box.getByTestId("yl-record")).toContainText("8/12 lần trước");
  await expect(box.getByRole("table").first()).toContainText("7/12 lần tăng");
  await box.getByText("Từng lần VN-Index về đáy 1 năm (2)").click();
  await expect(box.getByRole("table", { name: "Từng lần VN-Index về đáy 1 năm" })).toContainText("chưa đủ 250 phiên");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the securities firms' loans stand beside their own money, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  const row = (quarter: string, loans: string, ratio: string | null, change: string | null) => ({ quarter, firms: 45, loans, ratio, change, vnindex: "-0.0491" });
  await page.route("**/api/internal/market/margin-loans", (route) => route.fulfill({ json: { reason: null, read_on: "2027-01-20", conflicts: 0, record: true, peak: { quarter: "2021-12-31", ratio: "1.3034" },
    falls: [{ top: "2026-05-18", low: "2026-12-28", fall: "-0.1920", over: false, known: { quarter: "2026-03-31", ratio: "0.9664" } },
      { top: "2023-09-06", low: "2023-10-31", fall: "-0.1740", over: true, known: { quarter: "2023-06-30", ratio: "0.6141" } }],
    waiting: { quarter: "2026-12-31", firms: 12 }, rows: [row("2026-09-30", "353900000000000", "0.9455", "0.0078"), row("2026-06-30", "351200000000000", "0.9440", null)] } }));
  await page.goto("/market");
  const box = page.getByRole("region", { name: "Dư nợ cho vay của công ty chứng khoán" });
  await expect(box.getByTestId("ml-lead")).toContainText("353,9 nghìn tỷ đồng, cao nhất từ năm 2021");
  await expect(box.getByTestId("ml-waiting")).toHaveText("Quý 4/2026: mới có 12 công ty, chưa tính.");
  await expect(box.getByRole("table", { name: "Dư nợ cho vay theo quý" })).toContainText("3/2026");
  await expect(box.getByTestId("ml-falls")).toContainText("2 đợt VN-Index giảm từ 15%, bắt đầu khi tỷ lệ đã biết ở mức 0,61 đến 0,97 lần");
  await box.getByText("Từng đợt VN-Index giảm từ 15% (2)").click();
  await expect(box.getByRole("table", { name: "Từng đợt VN-Index giảm từ 15%" })).toContainText("thấp nhất đến nay");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
