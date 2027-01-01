import { expect, test } from "@playwright/test";
import { signIn, wrongColors } from "./helpers";

// Synthetic fixture data only: FPT has statements (P/E 12 every year, cash dividends), VCB has none.
test.beforeEach(async ({ context }) => signIn(context));

async function openPage(page: import("@playwright/test").Page) {
  await page.goto("/fair-value");
  // The board values every watched ticker at once; with the suite running in parallel it sometimes took over the default 5 s.
  await expect(page.getByText("Đang tải…")).toHaveCount(0, { timeout: 15_000 });
}

test("each watched ticker gets a fair-value range and a verdict, with the methods behind it", async ({ page }) => {
  await openPage(page);
  const table = page.getByRole("table", { name: "Định giá tham khảo" });
  const fpt = table.getByRole("row", { name: /FPT/ });
  await expect(fpt).toContainText("Đắt");
  await expect(table.getByRole("row", { name: /VCB/ })).toContainText("Chưa có báo cáo tài chính");
  await fpt.getByRole("button", { name: "Chi tiết FPT" }).click();
  const detail = page.getByRole("region", { name: "Phương án định giá FPT" });
  await expect(detail).toContainText("P/E lịch sử");
  await expect(detail).toContainText("12.000");
  await expect(detail).toContainText("Cần ít nhất 3 mã cùng ngành có số liệu");
  await expect(page.getByText(/không phải khuyến nghị/)).toBeVisible();
  await expect(page.getByText(/Lợi suất yêu cầu 13,0%/)).toBeVisible();
});

test("each ticker row shows its own P/E and P/B beside their five-year medians, as the index rows do", async ({ page }) => {
  await openPage(page);
  const table = page.getByRole("table", { name: "Định giá tham khảo" });
  const fpt = table.getByRole("row", { name: /FPT/ });
  await expect(fpt.getByRole("cell").nth(5)).toHaveText("15,00 · trung vị 5 năm 12,00");
  await expect(fpt.getByRole("cell").nth(6)).toHaveText("1,50 · trung vị 5 năm 1,20");
  await expect(fpt).toContainText("Công nghệ Thông tin");  // the sector now sits under the ticker
  await expect(table.getByRole("row", { name: /VCB/ }).getByRole("cell").nth(5)).toHaveText("—");
  await expect(page.getByText(/tự tính theo cuối tháng.*\(28\/09\/2026\)/)).toBeVisible();
});

test("the detail of a ticker charts its monthly P/E and P/B against their own history", async ({ page }) => {
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết FPT" }).click();
  const pe = page.getByRole("figure", { name: "P/E lịch sử FPT" });
  await expect(pe).toBeVisible();
  await expect(pe).toContainText("Trung vị");
  await expect(pe).toContainText("Hiện tại");
  await expect(page.getByRole("figure", { name: "P/B lịch sử FPT" })).toBeVisible();
  await pe.getByText("Bảng số liệu").click();
  await expect(pe.getByRole("table")).toContainText("12/2025");
});

test("under the charts, the weekly P/B and P/E sit on percentile bands over 3 years, 5 years and the whole series", async ({ page }) => {
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết FPT" }).click();
  const bands = page.getByRole("region", { name: "Dải phân vị FPT" });
  await expect(bands).toContainText("P/B hôm nay");
  await expect(bands.getByRole("figure", { name: "Dải phân vị P/B FPT" })).toBeVisible();
  const table = bands.getByRole("table");
  await expect(table.getByRole("row", { name: /5 năm/ })).toContainText(/P\d+/);
  await expect(table.getByRole("row", { name: /3 năm/ })).toContainText("cần ít nhất 52");  // the synthetic series is monthly before 2026
  await expect(bands).toContainText("khung đang ≤ P20");
  await bands.getByRole("button", { name: "P/E" }).click();
  await expect(bands.getByRole("button", { name: "P/E" })).toHaveAttribute("aria-pressed", "true");
  await expect(bands.getByRole("figure", { name: "Dải phân vị P/E FPT" })).toBeVisible();
});

test("a typed price gives its P/B and P/E, its rank in each window and the earlier episodes, counted", async ({ page }) => {
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết FPT" }).click();
  const bands = page.getByRole("region", { name: "Dải phân vị FPT" });
  await bands.getByRole("button", { name: "Tự gõ giá" }).click();
  await bands.getByLabel("Giá giả định (đồng)").fill("10000");
  const result = bands.getByRole("region", { name: "Kết quả giá giả định" });
  await expect(result).toContainText("P/B · P/E tại 10.000");
  await expect(result).toContainText("1,00 · 10,00");  // equity 10 tỷ and 2025 profit 1 tỷ over 1 triệu shares
  await expect(result).toContainText(/Có lãi \d+\/\d+ đợt/);
  await expect(result).toContainText("Toàn bộ P");
  await expect(bands.getByTestId("pb-assumed")).toHaveCount(1);
  await result.getByText(/Các đợt trước/).click();
  await expect(result.getByRole("table")).toContainText("Vào vùng");
  await bands.getByRole("button", { name: "−10%" }).click();
  await expect(result).toContainText("So giá hiện tại");
  await bands.getByRole("button", { name: "Tắt" }).click();
  await expect(result).toHaveCount(0);
  await expect(bands.getByTestId("pb-assumed")).toHaveCount(0);
});

test("past price milestones list today and the earlier troughs, with the owner's threshold and no forecast", async ({ page }) => {
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết FPT" }).click();
  const section = page.getByRole("region", { name: "Mốc giá quá khứ FPT" });
  const table = section.getByRole("table");
  await expect(table).toContainText("Giá hiện tại");
  await expect(table).toContainText("Đáy nhịp");
  await expect(table).toContainText("Giá tại P/B thấp nhất");
  await expect(section).toContainText("đi ngược 15%");
  await expect(section).toContainText("không dự phóng bao lâu nữa giá về");
  await section.getByRole("button", { name: "20%" }).click();
  await expect(section.getByRole("button", { name: "20%" })).toHaveAttribute("aria-pressed", "true");
  await expect(section).toContainText("đi ngược 20%");
});

test("no horizontal scroll with the P/E chart open at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết FPT" }).click();
  await expect(page.getByRole("figure", { name: "P/E lịch sử FPT" })).toBeVisible();
  await expect(page.getByRole("figure", { name: "Dải phân vị P/B FPT" })).toBeVisible();
  await page.getByRole("button", { name: "−10%" }).click();
  await expect(page.getByRole("region", { name: "Kết quả giá giả định" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Mốc giá quá khứ FPT" }).getByRole("table")).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("no horizontal scroll on the valuation page at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await openPage(page);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  const scrollers = await page.evaluate(() => [...document.querySelectorAll("main *")]
    .filter((el) => el.scrollWidth > el.clientWidth + 1 && ["auto", "scroll"].includes(getComputedStyle(el).overflowX)).length);
  expect(scrollers).toBe(0);
});

for (const width of [720, 1024, 1051, 1280, 1440]) {
  test(`the valuation tables stay inside their frame at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await openPage(page);
    await expect(page.getByRole("table", { name: "Định giá tham khảo" })).toBeVisible();
    const beyond = await page.evaluate(() => Math.max(...[...document.querySelectorAll("main .fv-table")].flatMap((table) => {
      const frame = table.closest(".surface") as HTMLElement;
      const edge = frame.getBoundingClientRect().right - parseFloat(getComputedStyle(frame).paddingRight);
      return [...table.querySelectorAll("td, th, button")].map((el) => el.getBoundingClientRect().right - edge);
    })));
    expect(beyond).toBeLessThanOrEqual(1);
  });
}

test("VNINDEX and VN30 are valued from their P/E and P/B against a five-year median", async ({ page }) => {
  await openPage(page);
  const table = page.getByRole("table", { name: "Định giá chỉ số" });
  const vn30 = table.getByRole("row", { name: /VN30/ });
  await expect(vn30).toContainText("1.800,00");
  await expect(vn30).toContainText("2.025,00");
  await expect(vn30).toContainText("−11,1%");
  await expect(vn30).toContainText("Hợp lý");
  await expect(vn30).toContainText("trung vị 5 năm 15,00");
  await expect(table.getByRole("row", { name: /VN-Index/ })).toContainText("Chưa có số liệu");
  await expect(page.getByText(/lợi nhuận bốn quý gần nhất/)).toBeVisible();
});

test("the detail of an index charts its monthly P/E and P/B over all the stored history", async ({ page }) => {
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết VN30" }).click();
  const pe = page.getByRole("figure", { name: "P/E lịch sử VN30" });
  await expect(pe).toBeVisible();
  await expect(pe).toContainText("Hiện tại 12,0x");
  await expect(pe).toContainText("Trung vị 15,0x");
  await expect(page.getByRole("figure", { name: "P/B lịch sử VN30" })).toBeVisible();
  await expect(page.getByText(/toàn bộ số liệu theo ngày/)).toBeVisible();
  await pe.getByText("Bảng số liệu").click();
  await expect(pe.getByRole("table")).not.toContainText("Năm tài chính");
});

test("each ticker shows its F-Score, a new-quarter mark, and the criteria and warning signs behind it", async ({ page }) => {
  await openPage(page);
  const table = page.getByRole("table", { name: "Định giá tham khảo" });
  const fpt = table.getByRole("row", { name: /FPT/ }).first();
  await expect(fpt).toContainText("9/9");
  await expect(fpt).toContainText("mạnh");
  await expect(fpt).toContainText("Quý mới");
  const vcb = table.getByRole("row", { name: /VCB/ });
  await expect(vcb).toContainText("7/7");  // a bank: health score from sector ratios, with a level like the others
  await expect(vcb).toContainText("mạnh");
  await expect(vcb).toContainText("sức khỏe ngành");
  await fpt.getByRole("button", { name: "Chi tiết FPT" }).click();
  const q = page.getByRole("region", { name: "Chất lượng báo cáo FPT" });
  await expect(q).toContainText("F-Score năm 2025: 9/9 tiêu chí đánh giá được");
  await expect(q).toContainText("ROA 9,0% (lợi nhuận 9 tỷ / tài sản đầu kỳ 100 tỷ)");
  await expect(q).toContainText("Lãi nhưng dòng tiền kinh doanh âm");
  await expect(q).toContainText("không kết luận gian lận");
  // Thu gọn dấu hiệu tắt (13/12/2026): a sign that is off waits behind its step's "N dấu hiệu tắt", a rule behind its own button
  const motive = q.locator(".quality-steps > li").first();
  await expect(motive.getByText("Lỗ nhiều năm liền")).toBeHidden();
  await motive.getByText(/^\d+ dấu hiệu tắt$/).click();
  await expect(motive.getByText("Lỗ nhiều năm liền")).toBeVisible();
  const rule = q.locator(".sign-rule").filter({ visible: true }).first();  // a sign on screen with a rule (many carry one only when on)
  await expect(rule.getByText("Quy tắc", { exact: true })).toBeVisible();
  await rule.getByText("Quy tắc", { exact: true }).click();
  await expect(rule.locator(".caption")).toBeVisible();
});

test("a bank is scored on sector ratios, latest quarter against the same quarter a year before", async ({ page }) => {
  await openPage(page);
  await page.getByRole("button", { name: "Chi tiết VCB" }).click();
  const q = page.getByRole("region", { name: "Chất lượng báo cáo VCB" });
  await expect(q).toContainText("Điểm sức khỏe ngân hàng Q3/2026 so với Q3/2025: 7/7 tiêu chí đánh giá được");
  await expect(q).toContainText("Nợ xấu 0,71% so với 1,03% cùng kỳ");
  await expect(q).toContainText("quy đổi mốc Piotroski theo số tiêu chí");
});

test("the ticker table can be narrowed by symbol and by sector, and the filters cleared", async ({ page }) => {
  await openPage(page);
  const table = page.getByRole("table", { name: "Định giá tham khảo" });
  const status = page.getByText(/^Đang hiện \d+\/\d+ mã/);
  await expect(status).toContainText("Đang hiện 3/3 mã");
  await page.getByLabel("Tìm mã").fill("fp");
  await expect(table.getByRole("row", { name: /FPT/ }).first()).toBeVisible();
  await expect(table.getByRole("row", { name: /VCB/ })).toHaveCount(0);
  await expect(status).toContainText("Đang hiện 1/3 mã");
  await page.getByRole("button", { name: "Bỏ lọc" }).click();
  await page.getByRole("combobox", { name: "Ngành" }).selectOption("Ngân hàng");
  await expect(table.getByRole("row", { name: /VCB/ })).toBeVisible();
  await expect(table.getByRole("row", { name: /FPT/ })).toHaveCount(0);
  await page.getByLabel("Tìm mã").fill("ZZZ");
  await expect(page.getByText("Không có mã nào khớp bộ lọc.")).toBeVisible();
});

test("the ticker table can keep only tickers under their own five-year P/E or P/B median, with the other filters", async ({ page }) => {
  await openPage(page);
  const table = page.getByRole("table", { name: "Định giá tham khảo" });
  const status = page.getByText(/^Đang hiện \d+\/\d+ mã/);
  const history = page.getByRole("combobox", { name: "So với lịch sử" });
  await history.selectOption({ label: "P/E dưới trung vị 5 năm" });  // FPT: P/E 15 against 12; the others have no series
  await expect(table.getByRole("row", { name: /FPT/ })).toHaveCount(0);
  await expect(status).toContainText("Đang hiện 0/3 mã");
  await expect(page.getByText("Không có mã nào khớp bộ lọc.")).toBeVisible();
  await page.getByRole("button", { name: "Bỏ lọc" }).click();
  await expect(history).toHaveValue("all");
  await expect(status).toContainText("Đang hiện 3/3 mã");
});

test("the security market line says why it cannot be drawn on a short index history (CGBA buổi 6, 19/12/2026)", async ({ page }) => {
  await openPage(page);
  // The fixture holds about three months of VN-Index closes, short of the 250 sessions the line needs: a reason, no chart.
  await expect(page.getByRole("region", { name: "Đường SML" })).toBeVisible();
  await expect(page.getByTestId("sml-summary")).toHaveText("Chưa vẽ được: Chưa đủ 250 phiên VN-Index.");
});

test("each ticker of the SML chart is green over the line or red under it, and the ring that catches the mouse stays unseen (01/01/2027)", async ({ page }) => {
  const row = (symbol: string, beta: string, loi_suat: string, ky_vong: string, alpha: string) => ({ symbol, beta, loai: "phong_thu", loi_suat, ky_vong, alpha, tren_duong: !alpha.startsWith("-"), ly_do: null, held: false, nganh: null });
  await page.route("**/api/internal/fairvalue/sml", (route) => route.fulfill({ json: { phien: 250, rf: { value: "0.0448", date: "2026-12-31" }, rm: "-0.0866", tu_ngay: "2025-12-26", den_ngay: "2026-12-31",
    rows: [row("AAA", "0.50", "0.1500", "-0.0200", "0.1700"), row("BBB", "0.90", "-0.4000", "-0.0700", "-0.3300")], ly_do: null, luu_y: "" } }));
  await openPage(page);
  const chart = page.getByRole("region", { name: "Đường SML" }).getByRole("img");
  await expect(chart).toBeVisible();
  await expect(chart.locator("circle")).toHaveCount(5);  // VN-Index, then each ticker and its ring
  expect(await wrongColors(chart)).toEqual([]);
  for (const [symbol, color] of [["AAA", "var(--good)"], ["BBB", "var(--bad)"]]) {
    await expect(chart.locator("circle", { hasText: symbol })).toHaveAttribute("fill", color);
    await chart.locator("circle", { hasText: symbol }).locator("xpath=following-sibling::*[1]").hover();
    await expect(chart.getByTestId("sml-tip")).toContainText(symbol);
    expect(await wrongColors(chart)).toEqual([]);  // the box under the pointer too: its Alpha line is green or red
    await expect(chart.getByTestId("sml-tip").getByText(/^Alpha/)).toHaveCSS("fill", await chart.locator("circle", { hasText: symbol }).evaluate((c) => getComputedStyle(c).fill));
  }
});
