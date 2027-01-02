import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AppNav } from "./app-nav";

let path = "/";
vi.mock("next/navigation", () => ({ usePathname: () => path }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

/** A menu `wide` px long in a 390 px window, its current link starting at `left`. */
function sizes(wide: number, left: number) {
  vi.spyOn(HTMLElement.prototype, "scrollWidth", "get").mockReturnValue(wide);
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(390);
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (this: HTMLElement) {
    return new DOMRect(this.matches("[aria-current]") ? left : 0, 0, this.matches("[aria-current]") ? 90 : 390, 40);
  });
}

it("brings the open page's link into the middle of the phone's one-row menu", () => {
  sizes(3102, 1109);
  path = "/macro";
  render(<AppNav />);
  expect(screen.getByRole("navigation").scrollLeft).toBe(1109 - (390 - 90) / 2);
});

it("leaves the menu alone where all of it fits", () => {
  sizes(390, 20);
  path = "/macro";
  render(<AppNav />);
  expect(screen.getByRole("navigation").scrollLeft).toBe(0);
});
