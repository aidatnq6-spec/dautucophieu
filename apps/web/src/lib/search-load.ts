import type { SearchEntry } from "./search";

/** The search index. A page opened before the app was rebuilt asks for a file that is gone; the same list then comes from a fixed address (owner, 02/01/2027). */
export async function loadIndex(): Promise<SearchEntry[]> {
  try { return (await import("./search-index.json")).default as SearchEntry[]; } catch { /* rebuilt since this page was opened */ }
  const response = await fetch("/api/search-index", { credentials: "same-origin" });
  if (!response.ok) throw new Error("search index");
  return await response.json() as SearchEntry[];
}
