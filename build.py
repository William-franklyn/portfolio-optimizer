"""Runs every step and saves what the website shows.

python build.py            download fresh prices, then build
python build.py --offline  reuse data/prices.csv
"""
import json
import sys
from pathlib import Path

from optimizer import core, data, excel
from optimizer.config import CASH, CRISES, FUNDS, HOUSE_CASH, NO_HOUSE_RULES, PORTFOLIO, RULES, SHRINK

OUT = Path(__file__).parent / "web" / "public"


def main() -> None:
    if "--offline" not in sys.argv:
        fresh = data.download()
        data.check(fresh)
        data.save(fresh)
    prices = data.load()
    data.check(prices)

    returns = core.monthly_returns(prices)
    mu, cov = core.expected_growth(returns), core.covariance(returns)
    rules = list(RULES.values())

    def describe(w) -> dict:
        return {
            "weights": [round(max(float(x), 0.0), 5) for x in w],
            "growth": round(core.growth(w, mu), 5),
            "bumpiness": round(core.bumpiness(w, cov), 5),
            "worstYear": round(core.worst_year(w, returns), 5),
            "crises": [round(core.crisis_change(w, prices, a, b), 5) for a, b in CRISES.values()],
        }

    anything = [(0.0, 1.0)] * len(FUNDS)
    curve = []
    for w in core.frontier(mu, cov, rules):
        risk = core.bumpiness(w, cov)
        free_growth = core.growth(core.best_at_risk(risk, mu, cov, anything), mu)
        curve.append({
            **describe(w),
            # Growth given up to follow the rules, compared at the same risk.
            "rulesCost": round(max(free_growth - core.growth(w, mu), 0.0), 5),
            # The best split at the same risk if they weren't buying the house.
            "noHouse": describe(core.best_at_risk(risk, mu, cov, list(NO_HOUSE_RULES.values()))),
        })
    free = core.frontier(mu, cov, anything)
    middle = len(curve) // 2

    results = {
        "from": f"{prices.index[0]:%Y-%m}", "to": f"{prices.index[-1]:%Y-%m}", "months": len(returns),
        "portfolio": PORTFOLIO, "houseCash": HOUSE_CASH, "shrink": SHRINK, "start": middle,
        "cash": list(FUNDS).index(CASH),
        "crises": list(CRISES),
        "crisisFunds": [[round(float(x), 5) for x in core.fund_changes(prices, a, b)] for a, b in CRISES.values()],
        "funds": [
            {"ticker": t, "name": name, "low": RULES[t][0], "high": RULES[t][1],
             "past": round(float(returns[t].mean() * 12), 5), "growth": round(float(mu[t]), 5),
             "bumpiness": round(float(cov.loc[t, t] ** 0.5), 5)}
            for t, name in FUNDS.items()
        ],
        "correlation": returns.corr().round(3).values.tolist(),
        "curve": curve,
        "noRules": [{"growth": round(core.growth(w, mu), 5), "bumpiness": round(core.bumpiness(w, cov), 5)} for w in free],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=1))
    excel.write(OUT / "portfolio.xlsx", mu, cov, prices, curve, middle)
    print(f"Built {len(curve)} portfolios from {results['months']} months ({results['from']} to {results['to']})")
    for f in results["funds"]:
        print(f"  {f['name']:<16} past {f['past']:6.1%}  used {f['growth']:6.1%}  bumpiness {f['bumpiness']:6.1%}")
    m = curve[middle]
    print(f"  Middle portfolio: growth {m['growth']:.1%}, bumpiness {m['bumpiness']:.1%}, crises {m['crises']}")


if __name__ == "__main__":
    main()
