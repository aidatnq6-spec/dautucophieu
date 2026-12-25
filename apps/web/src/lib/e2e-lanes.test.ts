import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { expect, it } from "vitest";
import { laneFiles } from "../../e2e-lanes.mjs";

const dir = path.join(__dirname, "../../../../tests/e2e");
const files = readdirSync(dir).filter((f) => f.endsWith(".spec.ts"));
const seconds = JSON.parse(readFileSync(path.join(dir, "durations.json"), "utf8")) as Record<string, number>;

it("puts every spec file in exactly one of three parts, a new one included (25/12/2026)", () => {
  const all = [...files, "brand-new.spec.ts"];
  const parts = ["1/3", "2/3", "3/3"].map((l) => laneFiles(all, seconds, l));
  expect(parts.flat().sort()).toEqual(all.filter((f) => f !== "onboarding.spec.ts").sort());
  const time = parts.map((p) => p.reduce((s, f) => s + (seconds[f] ?? 0), 0));
  expect(Math.max(...time)).toBeLessThan(Math.min(...time) * 1.15);
});

it("refuses a part that does not exist instead of running nothing (25/12/2026)", () => {
  expect(() => laneFiles(files, seconds, "4/3")).toThrow();
  expect(() => laneFiles(files, seconds, "x")).toThrow();
});
