import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn, wrongColors } from "./helpers";

// The colours of the charts that share a style with Đường SML (01/01/2027: Giá vàng theo ngày painted over all four); that one is in fair-value.spec.ts.
test.beforeEach(async ({ context }) => signIn(context));

test("the two charts of Dòng tiền keep the colour of each line and dot", async ({ page }) => {
  await seedOwner(page);
  const budget = await (await call(page, "GET", "equity-budget")).json();
  if (!budget.budget?.pyramid) expect((await call(page, "PUT", "equity-budget", { layers: { deposit: "600000000", bond: "0", gold: "50000000", crypto: "0" }, reserve: "0",
    expected_version: budget.version, request_id: `cc-eb-${Date.now()}` })).ok()).toBe(true);  // the growth chart starts from today's capital
  const goal = await (await call(page, "GET", "passive-income")).json();
  if (!goal.goal) expect((await call(page, "PUT", "passive-income", { target: "10000000", rate: "6", expected_version: goal.version, request_id: `cc-pi-${Date.now()}` })).ok()).toBe(true);
  const row = (month: string, plan: string, actual: string | null, state: string) => ({ month, plan, actual, taken_on: null, gap: actual && "1000000", ratio: actual && "0.0100", state });
  await page.route("**/api/internal/wealth-plan", (route) => route.fulfill({ json: { version: 1, earlier: [], capital: "100000000", ahead: [{ month: "2027-01", plan: "115000000" }],
    plan: { monthly: "5000000", raise_yearly: "0", rate: "7", capital: "100000000", saved_on: "2026-10-31" },
    rows: [row("2026-10", "100000000", "100000000", "start"), row("2026-11", "105000000", "106000000", "closed"), row("2026-12", "110000000", "111000000", "closed")] } }));
  await page.goto("/profile?tab=dong-tien");
  const plan = page.getByRole("region", { name: "Kế hoạch và thực tế" }).getByRole("img");
  await expect(plan.locator("circle")).toHaveCount(3);
  expect.soft(await wrongColors(plan)).toEqual([]);
  const growth = page.getByRole("region", { name: "Đường tăng trưởng tài sản" });
  await growth.getByRole("img").hover();  // the dots come with the year under the pointer
  await expect(growth.getByTestId("gp-tip")).toBeVisible();
  await expect(growth.getByRole("img").locator("circle").first()).toBeVisible();
  expect(await wrongColors(growth.getByRole("img"))).toEqual([]);
});

test("the WACC curve of a ticker keeps the colour of its best level", async ({ page }) => {
  const level = (ty_le_no: string, wacc: string) => ({ ty_le_no, beta: "1.00", ke: "0.1200", he_so: null, hang: "A", kd: "0.0700", thue: "0.2", wacc });
  await page.route("**/api/internal/fairvalue/capm/FPT", async (route) => {
    const real = await route.fetch();
    await route.fulfill({ response: real, json: { ...await real.json(), cau_truc_toi_uu: { quy: "2026-Q3", ebit_4_quy: "1", no_vay: "1", von_hoa: "1", ngay_bang: null, moc_kd: null, phang: false,
      ty_le_no_hien_tai: "0.0500", wacc_hien_tai: "0.1150", ty_le_no_toi_uu: "0.20", wacc_toi_thieu: "0.1000", chenh_wacc: "0.0150", nhanh: "trai",
      duong: [level("0.00", "0.1200"), level("0.20", "0.1000"), level("0.90", "0.3000")], do_nhay: [], ly_do: null, luu_y: "" } } });
  });
  await page.goto("/research/FPT#tat-ca");
  const chart = page.getByTestId("ocs-chart");
  await expect(chart.locator("circle")).toHaveCount(3);
  expect(await chart.locator("circle").evaluateAll((all) => all.map((c) => c.getAttribute("fill")))).toEqual(["var(--brand)", "var(--good)", "none"]);
  expect(await wrongColors(chart)).toEqual([]);
});
