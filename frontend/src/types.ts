export interface Exchange {
  id: string;
  name: string;
  capabilities: { ticker?: boolean; ohlcv?: boolean };
}
export interface Ticker {
  exchange: string;
  symbol: string;
  last: number;
  bid?: number | null;
  ask?: number | null;
  high?: number | null;
  low?: number | null;
  percentage?: number | null;
}
export interface Position {
  asset: string;
  amount: number;
  average_entry_price: number;
}
export interface Order {
  id: string;
  exchange: string;
  symbol: string;
  side: "buy" | "sell";
  amount: number;
  price: number;
  notional: number;
  status: string;
  created_at: string;
}
export interface Portfolio {
  quote_currency: string;
  cash: number;
  positions: Position[];
  orders: Order[];
  realized_pnl: number;
}
