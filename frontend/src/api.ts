import type { Exchange, Order, Portfolio, Ticker } from "./types";
const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok)
    throw new Error(payload?.detail ?? `Erreur API (${response.status})`);
  return payload as T;
}
export const api = {
  exchanges: () => request<Exchange[]>("/exchanges"),
  ticker: (exchange: string, symbol: string) =>
    request<Ticker>(
      `/markets/ticker?exchange=${encodeURIComponent(exchange)}&symbol=${encodeURIComponent(symbol)}`,
    ),
  portfolio: () => request<Portfolio>("/paper/portfolio"),
  paperOrder: (
    exchange: string,
    symbol: string,
    side: "buy" | "sell",
    amount: number,
  ) =>
    request<Order>("/paper/orders", {
      method: "POST",
      body: JSON.stringify({ exchange, symbol, side, amount }),
    }),
  reset: () => request<Portfolio>("/paper/reset", { method: "POST" }),
};
