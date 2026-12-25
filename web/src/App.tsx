import { useEffect, useState } from "react";
import Crises from "./Crises";
import Curve from "./Curve";
import { money, month, pct, type Results } from "./types";

export default function App() {
  const [data, setData] = useState<Results | null>(null);
  const [failed, setFailed] = useState(false);
  const [level, setLevel] = useState(0);
  const [house, setHouse] = useState(true);

  useEffect(() => {
    fetch("/results.json")
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then((d: Results) => { setData(d); setLevel(d.start); })
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <main><h1>No results yet</h1><p>The first data build hasn't finished. Try again in a few minutes.</p></main>;
  if (!data) return <main><p>Loading…</p></main>;

  const withHouse = data.curve[level];
  const now = house ? withHouse : withHouse.noHouse;
  const biggest = Math.max(...data.curve.flatMap((p) => p.weights));
  const moved = data.funds.map((_, i) => (withHouse.noHouse.weights[i] - withHouse.weights[i]) * data.portfolio);
  const extra = (withHouse.noHouse.growth - withHouse.growth) * data.portfolio;
  // The first risk level where dropping the house rule changes the split.
  const matters = data.curve.findIndex((p) => p.weights.some((w, i) => Math.abs(w - p.noHouse.weights[i]) * data.portfolio >= 100_000));
  const same = moved.every((m) => Math.abs(m) < 100_000);

  return (
    <main>
      <header>
        <h1>How would you split $100 million?</h1>
        <p>A family wants its money to grow without scary drops. Move the slider to choose how much risk they take, and see the best split for that level.</p>
      </header>

      <section className="control">
        <label htmlFor="risk">Risk level <b>{level + 1}</b> of {data.curve.length}</label>
        <input id="risk" type="range" min={0} max={data.curve.length - 1} value={level} onChange={(e) => setLevel(+e.target.value)} />
        <div className="ends"><span>Smoothest</span><span>Most growth</span></div>
      </section>

      <dl className="stats">
        <div><dt>Expected growth per year</dt><dd>{pct(now.growth)}</dd></div>
        <div><dt>Bumpiness (volatility)</dt><dd>{pct(now.bumpiness)}</dd></div>
        <div><dt>Worst 12 months since {data.from.slice(0, 4)}</dt><dd>{money(now.worstYear * data.portfolio)}</dd></div>
      </dl>

      <section>
        <h2>The split</h2>
        <label className="switch">
          <input type="checkbox" role="switch" checked={house} onChange={(e) => setHouse(e.target.checked)} />
          The family is buying a {money(data.houseCash, 0)} house
        </label>
        <ul className="bars">
          {data.funds.map((f, i) => (
            <li key={f.ticker}>
              <span>{f.name} <small>{f.ticker}</small></span>
              <span className="track"><i style={{ width: `${(now.weights[i] / biggest) * 100}%` }} /></span>
              <span className="num">
                {money(now.weights[i] * data.portfolio)}
                {!house && Math.abs(moved[i]) >= 100_000 && <small>{moved[i] > 0 ? "+" : ""}{money(moved[i])}</small>}
              </span>
              <span className="num dim">{pct(now.weights[i], 0)}</span>
            </li>
          ))}
        </ul>
        {!house && (
          <p className="change" aria-live="polite">
            {same
              ? `Nothing changes here. At this risk level, the best split already holds more cash than the house needs.${matters > level ? ` The house starts to matter at level ${matters + 1}.` : ""}`
              : extra < 50_000
                ? "With no house to pay for, the split shifts a little, but growth barely changes at the same risk."
                : `With no house to pay for, the cash can go to work. At the same risk, they could expect about ${money(extra)} more growth a year.`}
          </p>
        )}
        <p className="note">The rules: {house && <>keep at least {money(data.houseCash)} in cash for a house, </>}put no more than {pct(data.funds[0].high, 0)} in any one fund, and no more than {pct(data.funds.find((f) => f.ticker === "VNQ")!.high, 0)} in real estate, because they already own property.</p>
      </section>

      <section>
        <h2>If a bad time happened again</h2>
        <p>What would this split have lost, and which parts helped?</p>
        <Crises data={data} split={now} />
      </section>

      <section>
        <h2>Every best split on one curve</h2>
        <p>Higher means more growth. Further right means a bumpier ride. The gap between the two lines is what the family's rules cost.</p>
        <Curve data={data} level={level} pick={setLevel} />
      </section>

      <section>
        <h2>What the math starts from</h2>
        <div className="scroll">
          <table>
            <thead><tr><th>Fund</th><th>Past growth</th><th>Growth used</th><th>Bumpiness</th></tr></thead>
            <tbody>
              {data.funds.map((f) => (
                <tr key={f.ticker}><td>{f.name}</td><td>{pct(f.past)}</td><td>{pct(f.growth)}</td><td>{pct(f.bumpiness)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">Past growth can be luck, so each estimate is pulled {pct(data.shrink, 0)} of the way toward the average of the five risky funds. Cash is left alone.</p>
        <p><a className="button" href="/portfolio.xlsx" download>Download the Excel version</a></p>
      </section>

      <footer>
        <p>Built from {data.months} months of real prices, {month(data.from)} to {month(data.to)} (Yahoo Finance, dividends included).</p>
        <p>The family is made up. The future can look very different from the past, and this leaves out taxes and fees. It's a student project, not financial advice.</p>
        <p>By William Mahunda · <a href="https://github.com/William-franklyn/portfolio-optimizer">Code on GitHub</a></p>
      </footer>
    </main>
  );
}
