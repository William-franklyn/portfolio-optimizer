// The shape of results.json, which build.py writes.
export interface Fund { ticker: string; name: string; low: number; high: number; past: number; growth: number; bumpiness: number }
export interface Spot { growth: number; bumpiness: number }
export interface Split extends Spot { weights: number[]; worstYear: number; crises: number[] }
export interface Portfolio extends Split { rulesCost: number; noHouse: Split }
export interface Results {
  from: string; to: string; months: number;
  portfolio: number; houseCash: number; shrink: number; start: number; cash: number;
  crises: string[]; crisisFunds: number[][]; funds: Fund[]; correlation: number[][]; curve: Portfolio[]; noRules: Spot[];
}

export const pct = (x: number, digits = 1) => `${x < 0 ? "−" : ""}${Math.abs(x * 100).toFixed(digits)}%`;
export const money = (x: number, digits = 1) => `${x < 0 ? "−\u2060" : ""}$${(Math.abs(x) / 1e6).toFixed(digits)}M`;
export const month = (ym: string) =>
  new Date(`${ym}-15T12:00:00`).toLocaleDateString("en-US", { month: "short", year: "numeric" });
