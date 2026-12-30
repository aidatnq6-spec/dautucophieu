/** The ticker a link opens in Bảng giá và biểu đồ (owner, 28/12/2026). The address keeps it, so it can be opened in a new tab or reloaded. */
export type ChartPick = { symbol: string; interval: "1D" | "1W" | "1H" };
export const PICKED = "trend-chart-pick";  // told on window to a chart already drawn, which reads its address only once

export const chartHref = (symbol: string, interval: ChartPick["interval"] = "1D") => `/trend?ma=${encodeURIComponent(symbol)}&khung=${interval}#bieu-do`;

export function pickFrom(search: string): ChartPick | null {
  const params = new URLSearchParams(search), symbol = params.get("ma") ?? "", asked = params.get("khung");
  return /^[A-Z0-9]{3,10}$/.test(symbol) ? { symbol, interval: asked === "1W" || asked === "1H" ? asked : "1D" } : null;
}
