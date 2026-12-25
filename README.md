# Portfolio Optimizer

**A family has $100 million to invest. What's the best way to split it?**

This finds the split with the most growth at each level of risk, follows the family's rules, and shows what would have happened in past crises. It uses real prices, and updates itself every month.

## How it works

| Step | In plain words | Where |
|---|---|---|
| 1. Get prices | Download month-end prices for six funds from Yahoo Finance | `optimizer/data.py` |
| 2. Measure | How much each fund grew, how bumpy it was, and which ones move together | `optimizer/core.py` |
| 3. Find the best splits | For 21 levels of growth, find the split with the smallest bumps. Together they form the **efficient frontier** | `optimizer/core.py` |
| 4. Follow the rules | Keep $12M in cash for a house, at most 30% in one fund, at most 10% in real estate | `optimizer/config.py` |
| 5. Replay bad times | What each split would have lost in 2008, 2020 and 2022 | `optimizer/core.py` |
| 6. Show it | A website with a risk slider, and an Excel workbook with live formulas | `web/`, `optimizer/excel.py` |

The funds are SPY (US stocks), EFA (foreign stocks), AGG (US bonds), GLD (gold), VNQ (real estate) and BIL (cash).

## The math

- **Growth of a split:** `w · μ`, each fund's share times its expected growth, added up.
- **Bumpiness of a split:** `√(wᵀ Σ w)`. The covariance matrix `Σ` holds how bumpy each fund is and how much each pair moves together. This is why mixing helps: when funds don't fall together, the bumps partly cancel.
- **Best split:** the smallest `wᵀ Σ w` for a given growth, with shares adding up to 100% and every rule obeyed. Solved with SciPy's SLSQP.

## Choices worth explaining

- **Past growth is pulled halfway toward the average** of the risky funds (called shrinkage). Past winners were often lucky, and an optimizer that trusts the past fully piles into them. Cash is left alone, because its growth is an interest rate.
- **All funds are judged on the same months,** so none looks good just for missing a crash.
- **The chart also shows the curve with no rules,** so you can see what the rules cost.
- **The house switch compares at the same risk.** Turning it off shows the best split that is just as bumpy, so the only difference is the house.
- **Bad data stops the build.** Missing months or prices raise an error instead of publishing wrong numbers.

## Limits

The future can look very different from the past. Funds that usually move apart can fall together in a panic. Taxes and fees are left out, and crisis losses use month-end prices, so the worst day was often worse. The family is made up. This is a student project, not financial advice.

## Run it

```bash
pip install -r requirements.txt
python -m pytest            # tests
python build.py             # download prices and build the results
cd web && npm install && npm run dev
```

GitHub Actions does the same on every code change and on the 2nd of each month. To publish the site on Vercel, import this repo and deploy. `vercel.json` holds the settings.

## Tests

The tests check a two-fund case against the textbook answer, that every split obeys the rules, and that none of 20,000 random splits beats the curve.

## Author

William Mahunda, Computer Science, Alfred University
