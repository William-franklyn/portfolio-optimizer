// The shape of results.json, which build.py writes.
export interface Fund { ticker: string; name: string; low: number; high: number; past: number; growth: number; bumpiness: number }
export interface Spot { growth: number; bumpiness: number }
export interface Portfolio extends Spot { weights: number[]; worstYear: number; crises: number[] }
export interface Results {
  from: string; to: string; months: number;
  portfolio: number; houseCash: number; shrink: number; start: number; cash: number;
  crises: string[]; funds: Fund[]; correlation: number[][]; curve: Portfolio[]; noRules: Spot[];
}

export const pct = (x: number, digits = 1) => `${(x * 100).toFixed(digits)}%`;
export const money = (x: number) => `${x < 0 ? "−" : ""}$${(Math.abs(x) / 1e6).toFixed(1)}M`;
export const month = (ym: string) =>
  new Date(`${ym}-15T12:00:00`).toLocaleDateString("en-US", { month: "short", year: "numeric" });
