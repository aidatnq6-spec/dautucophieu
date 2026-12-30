import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// A buy is checked before it is saved: concentration and the asset pyramid after it, and a three-month run-up. It never blocks.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

test("a large buy shows the check with numbers and the question, and can still be saved", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("20000");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");  // 1 tỷ
  const check = form.getByRole("region", { name: "Kiểm tra trước khi mua" });
  await expect(check).toContainText(/FPT sẽ chiếm [\d,]+% (vốn dành cho cổ phiếu|vốn có thể đầu tư) \(ngưỡng 25%\)/);
  await expect(check).toContainText("Đây là quyết định đầu tư theo kế hoạch, hay mua vì sợ lỡ cơ hội?");
  const context = check.getByRole("group", { name: "Hai câu hỏi trước khi mua" });
  await expect(context).toContainText("1. Thị trường chung đang ở đâu?");
  await expect(context).toContainText("2. Giá đã đủ chiết khấu chưa?");
  await expect(form.getByRole("button", { name: "Ghi vào sổ" })).toBeEnabled();
});

test("the check is only for buys", async ({ page }) => {
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("sell");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("1");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  await expect(form.getByRole("region", { name: "Kiểm tra trước khi mua" })).toHaveCount(0);
});

test("a stop level is told with the money lost there, and the one kept becomes a condition of the thesis", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await seedOwner(page);
  await page.route("**/api/internal/buy-check/**", (route) => route.fulfill({ json: { symbol: "FPT", amount: "50000000", basis: null, momentum: null, burst: "none", flags: [{ kind: "narrow_room" }, { kind: "near_low" }],
    room: { on: "2026-12-25", close: "100.00", above: { level: "111.00", on: "2026-11-10", away: "0.1100", money: "5500000" }, below: { level: "98.00", on: "2026-12-04", away: "-0.0200", money: "1000000" },
      room: "0.1327", wave: "129.00", low60: { level: "95.50", on: "2026-11-20", away: "0.0471" }, narrow: true, near_low: true }, held: { quantity: 1000, average_cost: "80000" },
    top: { on: "2026-10-20", price: 125, known_on: "2026-11-05", known_price: 112, low: 98, low_on: "2026-12-04", fell: -0.125, ago: 36, bar: "2026-12-25", close: 100, away: -0.2, rsi: 74, group: "70" },
    stop: { status: "ok", on: "2026-12-25", close: "100.00", candle: { level: "96.00", on: "2026-12-25", away: "-0.0400", loss: "2000000" }, candle_reason: null,
      passed: { level: "97.50", on: "2026-11-24", away: "-0.0250", loss: "1250000", broke: "2026-12-23" },
      old_low: { level: "85.50", on: "2026-12-04", away: "-0.1450", loss: "7250000" } } } }));
  await page.route("**/api/internal/trend/hinge/FPT", (route) => route.fulfill({ json: { symbol: "FPT", index: false, reason: null, bar: "2026-12-21", close: 100,
    hinge: { state: "inside", from: "2026-11-16", high: 106, low: 96, range: 0.1042, weeks: 5, out: null } } }));
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("500");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("100000");
  await expect(form.getByRole("group", { name: "Nhịp giảm từ đỉnh" })).toContainText("60% số đỉnh giảm thêm từ 20% trong 250 phiên");
  await expect(form.getByRole("region", { name: "Kiểm tra trước khi mua" })).not.toHaveClass(/warn/);  // a narrow room and a near low are signs, not warnings
  const room = form.getByRole("group", { name: "Dư địa giá" });
  await expect(room).toBeHidden();
  await form.getByText(/^Xem thêm: dư địa giá/).click();
  await expect(room).toContainText("Khoảng giữa hai mức: 13,3%");
  await expect(form.getByRole("region", { name: "Kiểm tra trước khi mua" })).toContainText("FPT có dư địa hẹp: từ đáy cũ 98,00 đến đỉnh cũ 111,00 chỉ 13,3%");
  await expect(room.getByRole("group", { name: "Nguy cơ thủng đáy" })).toContainText("Đáy 60 phiên là 95,50 (20/11/2026), giá đang cao hơn 4,7%");
  await expect(form.getByRole("group", { name: "Nến bản lề tuần" })).toContainText("FPT đã 5 tuần nằm trong vùng 96,00 đến 106,00");
  const stop = form.getByRole("group", { name: "Điểm dừng lỗ" });
  await expect(stop).toContainText("Đáy cũ 04/12/2026: 85,50, thấp hơn 14,5%, lỗ khoảng 7.250.000");
  await expect(stop).toContainText(/Đỉnh cũ 24\/11\/2026: 97,50, thấp hơn 2,5%, lỗ khoảng 1\.250\.000.*; đóng cửa vượt ngày 23\/12\/2026\./);
  await stop.getByText("Vừa vượt đỉnh: dừng lỗ dưới đỉnh cũ hay đáy cũ").click();
  await expect(stop).toContainText("Đã đo 972 lần mua đúng phiên đóng cửa vượt đỉnh cũ");
  await stop.getByText("Giá đã thủng mức mà nới mức xa thêm thì sao").click();
  await expect(stop).toContainText("38% số lần giá về lại giá mua trước khi chạm mức mới");
  if (process.env.SHOT_STOP) await stop.screenshot({ path: process.env.SHOT_STOP });
  const size = form.getByRole("group", { name: "Khối lượng theo mức chịu lỗ" });  // 500 shares at 100.000
  await expect(size).toContainText("mỗi cổ phiếu lỗ 14.500 đ, cả lệnh lỗ khoảng 7.250.000 đ");
  await size.getByLabel("Chấp nhận mất tối đa cho một lệnh (đ)").fill("5.000.000");
  await expect(size.getByRole("alert")).toContainText("tối đa 300 cổ phiếu (tròn lô 100). Lệnh đang nhập 500 cổ phiếu vượt mức chịu lỗ 2.250.000 đ");
  await expect(size.getByRole("group", { name: "Tỷ lệ lời/lỗ" })).toContainText("Biên độ sóng trước 129,00: lời 29,0%, lỗ 14,5%, tỷ lệ 2,0:1. Muốn hòa vốn (chưa tính phí, thuế) cần thắng ít nhất 34% số lần.");
  await size.getByText("Chia lệnh thành hai phần").click();
  const split = size.getByRole("group", { name: "Chia lệnh hai phần" });
  await split.getByLabel("Giá phần 2 (nghìn đồng)").fill("105");
  await expect(split).toContainText("Phần 1 tối đa 100 cổ phiếu ở 100,00, phần 2 tối đa 100 cổ phiếu ở 105,00 (tròn lô 100); giá vốn trung bình 102,50.");
  await expect(split).toContainText("Lệnh đang nhập 500 cổ phiếu nhiều hơn phần 1.");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  const own = size.getByRole("group", { name: "Tỷ lệ lời/lỗ" });
  await own.getByLabel("Mốc chốt lời của bạn (nghìn đồng)").fill("130");
  await expect(own).toContainText("Tự nhập 130,00: lời 30,0%, lỗ 14,5%, tỷ lệ 2,1:1.");
  await expect(own).toContainText("Đã đo ở khoảng cách gần nhất (lời 30%, lỗ 15%), mua ở phiên bất kỳ: 28% số lần tới mốc lời trước");
  if (process.env.SHOT_SIZE) await size.screenshot({ path: process.env.SHOT_SIZE });
  await size.getByLabel("Dừng lỗ ở").selectOption("candle");
  await expect(size).toContainText("tối đa 1.200 cổ phiếu (tròn lô 100). Lệnh đang nhập 500 cổ phiếu nằm trong mức này");
  await expect(size.getByRole("group", { name: "Rủi ro khi mua thêm" })).toContainText("đang nắm 1.000 cổ phiếu thì lời 16.000.000 đ so với giá vốn; sau khi mua thêm 500 thì lời 14.000.000 đ");
  await size.getByLabel("Dừng lỗ ở").selectOption("own");
  await size.getByLabel("Mức dừng lỗ (nghìn đồng)").fill("120");
  await expect(size).toContainText("không cao hơn mức dừng lỗ 120,00");
  await stop.getByRole("button", { name: "Giữ mức 85,50 cho luận điểm" }).click();
  await expect(stop).toContainText("Đã giữ cho luận điểm");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);

  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Luận điểm đầu tư" });
  await box.getByTestId("thesis-missing-FPT").getByRole("button", { name: "Đặt luận điểm" }).click();
  const thesis = box.getByRole("form", { name: "Luận điểm FPT" });
  await thesis.getByRole("button", { name: "Thêm điểm dừng lỗ đã giữ: giá đóng cửa dưới 85,50" }).click();
  await expect(thesis.getByRole("combobox")).toHaveCount(1);
  await expect(thesis.getByRole("combobox")).toHaveValue("close_below");
  await expect(thesis.getByLabel("mức giá (nghìn đồng)")).toHaveValue("85,50");
  await expect(thesis.getByRole("button", { name: "Thêm điểm dừng lỗ đã giữ" })).toHaveCount(0);
});

test("the stop and targets chosen are saved with the buy and followed in the journal", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await seedOwner(page);
  await page.route("**/api/internal/buy-check/**", (route) => route.fulfill({ json: { symbol: "FPT", amount: "1", basis: null, momentum: null, burst: "none", flags: [], held: null,
    room: { on: "2026-12-25", close: "50.00", above: { level: "56.00", on: "2026-11-10", away: "0.1200", money: "1" }, below: null, room: null, wave: "62.00", narrow: false, near_low: false },
    stop: { status: "ok", on: "2026-12-25", close: "50.00", candle: null, candle_reason: "at_low", passed: null, old_low: { level: "46.00", on: "2026-12-04", away: "-0.0800", loss: "1" } } } }));
  const why = `Mua theo kế hoạch ${Date.now()}`;
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("10");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  await form.getByLabel("Mốc chốt lời của bạn (nghìn đồng)").fill("55");
  await form.getByRole("button", { name: "Lưu mức này làm kế hoạch của lệnh" }).click();
  await form.getByLabel("Số lượng").fill("11");  // the check is made again; the plan stays
  const plan = form.getByRole("group", { name: "Kế hoạch lưu cùng lệnh" });
  await expect(plan).toContainText("Dừng lỗ 46,00 (đáy cũ)");
  await expect(plan).toContainText("Biên độ sóng trước 62,00: lời 24,0%, lỗ 8,0%, tỷ lệ 3,0:1");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("45000");
  await form.getByRole("button", { name: "Ghi vào sổ" }).click();
  await expect(form).toContainText("Mức dừng lỗ của kế hoạch không thấp hơn giá thực hiện");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  await form.getByLabel("Lý do ra quyết định").fill(why);
  await form.getByRole("button", { name: "Ghi vào sổ" }).click();
  await expect(form).toBeHidden();

  await page.goto("/journal");
  const kept = page.getByRole("article").filter({ hasText: why }).getByRole("group", { name: "Kế hoạch lúc mua" });
  await expect(kept).toContainText("giá 50.000 đ, dừng lỗ 46,00 (đáy cũ), thấp hơn 8,0%");
  await expect(kept).toContainText("Đỉnh cũ 56,00: lời 12,0%, lỗ 8,0%, tỷ lệ 1,5:1");
  await expect(kept).toContainText("Tự nhập 55,00: lời 10,0%, lỗ 8,0%, tỷ lệ 1,3:1");
  await expect(kept).toContainText("Từ đó tới nay");
  await expect(page.getByRole("region", { name: "Tỷ lệ thắng của các kế hoạch" })).toContainText(/Đỉnh cũ: mới có \d kế hoạch .* cần ít nhất 5 để tính tỷ lệ/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("a burst session is told with its half and base and what waiting did in the past, and fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/buy-check/**", (route) => route.fulfill({ json: { symbol: "FPT", amount: "50000", basis: null, momentum: null, burst: "seen",
    flags: [{ kind: "burst", on: "2026-12-18", sessions_ago: 5, change: "0.0650", volume_ratio: "2.3", close: "107000", half: "103500", base: "100000", last: "102000", last_on: "2026-12-25", place: "lower" },
      { kind: "far_week", on: "2026-12-25", close: "120.00", average: "102.00", away: "0.1765" }] } }));
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("1");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  const check = form.getByRole("region", { name: "Kiểm tra trước khi mua" });
  await expect(check).not.toHaveClass(/warn/);
  await expect(check.getByText("nửa nến 103.500, chân nến 100.000")).toBeHidden();
  await check.getByText("Xem thêm: dư địa giá, sáu bước, phiên bùng nổ, xa MA10 tuần").click();
  await expect(check.getByText("nửa nến 103.500, chân nến 100.000")).toBeVisible();
  await expect(check).toContainText("Đã đo 1.235 phiên như vậy");
  await expect(check).toContainText("Đã đo 928 lần như vậy");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the four signs come first, a rule they already say is only counted, and the steps under Xem thêm do not repeat them", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/buy-check/**", (route) => route.fulfill({ json: { symbol: "FPT", amount: "50000", basis: null, momentum: null, burst: "none", flags: [{ kind: "near_low" }] } }));
  await page.route("**/api/internal/trend/steps/FPT", (route) => route.fulfill({ json: { symbol: "FPT", steps: { on: "2026-12-25", close: 100, above: null, below: { level: 98, on: "2026-10-01", away: -0.02 }, room: null,
    week: "down", week_on: "2026-12-21", dow: "down", macd_week: "neg_down", signs: { week_down: true, under_ma50: false, near_low: true, narrow: false }, count: 2, unknown: 0, flat: null } } }));
  await page.route("**/api/internal/trend/hinge/FPT", (route) => route.fulfill({ json: { symbol: "FPT", index: false, reason: null, bar: "2026-12-21", close: 100, hinge: null } }));
  const rule = (id: string, text: string, way = "worse") => ({ id, text, lesson: "Bài 05", way, as_told: true, state: true, gaps: { "20": -0.01 }, matched: 3, common: false });
  await page.route("**/api/internal/trend/clear-rules/FPT", (route) => route.fulfill({ json: { reason: null, symbol: "FPT", of: 59, candles: true, thin: false,
    rules: { low_near: rule("low_near", "Giá trong 3% trên đáy cũ"), death: rule("death", "MA50 cắt xuống MA200"), high_loud: rule("high_loud", "Vượt đỉnh khối lượng lớn", "better") },
    matches: ["low_near", "death", "high_loud"].map((id) => ({ id, ago: 0, on: "2026-12-25" })) } }));
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("1");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  const check = form.getByRole("region", { name: "Kiểm tra trước khi mua" }), signs = check.getByRole("group", { name: "Dấu hiệu đã đo" });
  await expect(signs).toContainText("2/4 dấu hiệu xấu: tuần xác nhận giảm, giá trong 3% trên đáy cũ.");
  await expect(signs).toContainText("2 quy tắc xấu riêng của mã, trong đó 1 quy tắc trùng với dấu hiệu nêu trên:");
  await expect(signs).toContainText("MA50 cắt xuống MA200");
  await expect(signs).not.toContainText("Giá trong 3% trên đáy cũ");
  await expect(signs.getByText("Vượt đỉnh khối lượng lớn")).toBeHidden();
  await expect(signs.getByRole("group", { name: "Nến bản lề tuần" })).toHaveCount(0);
  await check.getByText("Xem thêm: dư địa giá, sáu bước").click();
  const steps = check.getByRole("group", { name: "Sáu bước của FPT" });
  await expect(steps).toContainText("Hỗ trợ gần nhất 98,00");
  await expect(steps).not.toContainText("dấu hiệu xấu:");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
