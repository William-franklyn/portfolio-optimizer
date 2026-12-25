import { useState } from "react";
import { money, pct, type Results, type Spot } from "./types";

const W = 640, H = 340, L = 48, R = 16, T = 14, B = 44;

/** The efficient frontier. Tap or hover a dot to pick that portfolio. */
export default function Curve({ data, level, pick }: { data: Results; level: number; pick: (i: number) => void }) {
  const [hover, setHover] = useState<number | null>(null);
  const all: Spot[] = [...data.curve, ...data.noRules, ...data.funds];
  const maxX = Math.ceil(Math.max(...all.map((p) => p.bumpiness)) * 20) / 20;
  const minY = Math.min(0, Math.floor(Math.min(...all.map((p) => p.growth)) * 50) / 50);
  const maxY = Math.ceil(Math.max(...all.map((p) => p.growth)) * 50) / 50;
  const x = (v: number) => L + (v / maxX) * (W - L - R);
  const y = (v: number) => H - B - ((v - minY) / (maxY - minY)) * (H - T - B);
  const line = (pts: Spot[]) => pts.map((p, i) => `${i ? "L" : "M"}${x(p.bumpiness)},${y(p.growth)}`).join("");
  const steps = (from: number, to: number, by: number) =>
    Array.from({ length: Math.round((to - from) / by) + 1 }, (_, i) => from + i * by);
  const here = data.curve[hover ?? level];
  const cost = here.rulesCost * data.portfolio;

  return (
    <figure>
      <div className="legend">
        <span><i className="key rules" />Best splits that follow the family's rules</span>
        <span><i className="key free" />Best splits with no rules</span>
        <span><i className="key fund" />One fund alone</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Expected growth against bumpiness for each best split">
        {steps(minY, maxY, 0.02).map((v) => (
          <g key={v}><line className="grid" x1={L} x2={W - R} y1={y(v)} y2={y(v)} /><text x={L - 8} y={y(v) + 4} textAnchor="end">{pct(v, 0)}</text></g>
        ))}
        {steps(0, maxX, 0.05).map((v) => <text key={v} x={x(v)} y={H - B + 18} textAnchor="middle">{pct(v, 0)}</text>)}
        <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle">Bumpiness (volatility per year)</text>
        <path className="line free" d={line(data.noRules)} />
        <path className="line rules" d={line(data.curve)} />
        {data.funds.map((f) => {
          const right = x(f.bumpiness) > W * 0.75;
          return (
            <g key={f.ticker}>
              <circle className="fund" cx={x(f.bumpiness)} cy={y(f.growth)} r={4} />
              <text x={x(f.bumpiness) + (right ? -9 : 9)} y={y(f.growth) + 4} textAnchor={right ? "end" : "start"}>{f.name}</text>
            </g>
          );
        })}
        <circle className="here" cx={x(here.bumpiness)} cy={y(here.growth)} r={7} />
        {data.curve.map((p, i) => (
          <circle key={i} className="target" cx={x(p.bumpiness)} cy={y(p.growth)} r={13}
            onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)} onClick={() => pick(i)} />
        ))}
      </svg>
      <figcaption>
        Risk level {(hover ?? level) + 1}: expected growth {pct(here.growth)}, bumpiness {pct(here.bumpiness)}.{" "}
        <b>{cost < 50_000 ? "Here the rules cost almost nothing." : `At this risk, the rules cost about ${money(cost)} of growth a year.`}</b>
      </figcaption>
    </figure>
  );
}
