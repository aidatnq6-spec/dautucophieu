import index from "../../../lib/search-index.json";

/** The names of the pages and blocks, for a page opened before the last rebuild (lib/search-load.ts). No figures in it. */
export function GET() {
  return Response.json(index, { headers: { "Cache-Control": "no-store" } });
}
