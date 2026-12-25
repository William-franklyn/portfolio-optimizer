import { money, pct, type Results, type Split } from "./types";

// Why each crisis hurt, in plain words. The dollar amounts come from the data.
const WHY: Record<string, string> = {
  "2008 financial crisis": "Banks failed and stocks fell by about half. Bonds and gold went up, so they softened the fall.",
  "COVID crash, 2020": "The world shut down and stocks dropped fast. Bonds and gold held up.",
  "Rate hikes, 2022": "Interest rates rose fast, so older bonds that paid less lost value. Bonds and gold fell along with stocks, and only cash held up.",
};

/** For each crisis: the total, then how much each fund added or took away. */
export default function Crises({ data, split }: { data: Results; split: Split }) {
  return (
    <div className="crises">
      {data.crises.map((name, c) => {
        const parts = data.funds
          .map((f, i) => ({ name: f.name, dollars: split.weights[i] * data.crisisFunds[c][i] * data.portfolio }))
          .filter((p) => Math.abs(p.dollars) >= 50_000)   // would show as $0.0M
          .sort((a, b) => b.dollars - a.dollars);
        const list = (up: boolean) => parts.filter((p) => p.dollars > 0 === up);
        return (
          <article key={name}>
            <h3><span>{name}</span><span className="num">{money(split.crises[c] * data.portfolio)} <small>{pct(split.crises[c])}</small></span></h3>
            <p>{WHY[name]}</p>
            <dl>
              <div><dt>Helped</dt><dd>{list(true).map((p) => `${p.name} +${money(p.dollars)}`).join(", ") || "Nothing"}</dd></div>
              <div><dt>Hurt</dt><dd>{list(false).reverse().map((p) => `${p.name} ${money(p.dollars)}`).join(", ") || "Nothing"}</dd></div>
            </dl>
          </article>
        );
      })}
    </div>
  );
}
