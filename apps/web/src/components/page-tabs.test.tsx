import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { PageTabs, TabPart, TabShared } from "./page-tabs";
import { ALL } from "../lib/page-tabs";

const SET = { tabs: [["a", "A"], ["b", "B"], [ALL, "Tất cả"]], blocks: { a: ["one"], b: ["two"] } } as const;
const page = (tabs: string[]) => renderToStaticMarkup(<PageTabs set={SET} name="t" label="Thử">
  <TabShared tabs={tabs}><i>chung</i></TabShared><TabPart block="one"><b>một</b></TabPart><TabPart block="two"><b>hai</b></TabPart></PageTabs>);
const shown = (html: string) => !/hidden=""[^>]*><i>/.test(html);

it("something shared by a few tabs shows on those only", () => {
  expect(shown(page(["a"]))).toBe(true);
  expect(shown(page(["b"]))).toBe(false);
});
