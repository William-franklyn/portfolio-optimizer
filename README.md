# Portfolio Optimizer

**A family has $100 million to invest. What's the best way to split it?**

Pick how much risk the family takes, and this shows the split with the most growth at that level. It follows the family's rules, shows what those rules cost, and replays past crises. It runs on real prices and updates itself every month.

### [Try it live](https://portfolio-optimizer3.vercel.app/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/split-dark.png">
  <img src="docs/split-light.png" width="720" alt="The website at risk level 11 of 21: 30% US stocks, 30% US bonds, 22% gold and 18% cash, with 6.5% expected growth a year">
</picture>

## What I found

*Numbers use prices from May 2007 to November 2026. The live site may be newer.*

**1. The house costs nothing until risk level 16.** The family must keep $12M in cash to buy a house. At levels 1 to 15, the best split holds more cash than that anyway. Above that, the cash would rather be invested, and keeping it costs up to about $0.4M of growth a year.

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#3987e5, #eb6834"}}}}%%
xychart-beta
    title "Cash the best split wants (bars) and the $12M house (line)"
    x-axis "Risk level" [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
    y-axis "Cash, $ millions" 0 --> 35
    bar [30, 28.8, 27.6, 26.4, 25.1, 23.9, 22.7, 21.4, 20.2, 18.9, 17.6, 16.3, 15, 13.7, 12.4, 10.5, 7.2, 3.7, 0, 0, 0]
    line [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12]
```

**2. Bonds don't always protect you.** They softened 2008 and 2020, but fell along with stocks in 2022. This is the split at level 11:

| Crisis | Total | What helped | What hurt |
|---|---|---|---|
| 2008 financial crisis | **−8.9%** | Gold, bonds, cash | US stocks |
| COVID crash, 2020 | **−4.0%** | Bonds, gold, cash | US stocks |
| Rate hikes, 2022 | **−13.5%** | Cash | US stocks, bonds, gold |

**3. Every rule has a price.** The blue line follows the family's rules, and the orange one has no rules. The gap between them is the growth the family gives up, about $0.5M a year at level 11.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/curve-dark.png">
  <img src="docs/curve-light.png" width="720" alt="Expected growth against bumpiness. The curve that follows the rules sits below the curve with no rules.">
</picture>

## How it works

```mermaid
flowchart TD
    A["<b>1. Get prices</b><br/>Month-end prices for six funds"] --> B{"Any missing<br/>or bad data?"}
    B -- Yes --> X["Stop. Publish nothing."]
    B -- No --> C["<b>2. Measure</b><br/>Growth, bumpiness, and<br/>which funds move together"]
    R["<b>The family's rules</b><br/>At least $12M in cash<br/>At most 30% in one fund<br/>At most 10% in real estate"] --> D
    C --> D["<b>3. Find the best splits</b><br/>The smoothest split at<br/>21 levels of growth"]
    D --> E["<b>4. Replay bad times</b><br/>2008, 2020 and 2022"]
    E --> F["Website"]
    E --> G["Excel workbook"]
```

The six funds:

| Fund | Stands for | Growth used | Bumpiness |
|---|---|---|---|
| SPY | US stocks | 9.3% | 15.5% |
| EFA | Foreign stocks | 6.5% | 17.3% |
| AGG | US bonds | 5.2% | 4.6% |
| GLD | Gold | 8.7% | 17.7% |
| VNQ | Real estate | 7.6% | 22.2% |
| BIL | Cash (T-bills) | 1.4% | 0.6% |

### How it stays up to date

```mermaid
flowchart LR
    T["2nd of each month,<br/>or a code change"] --> A["GitHub Actions<br/>runs the tests"]
    A --> B["Downloads prices,<br/>rebuilds the results"]
    B --> C["Saves them to<br/>this repo"]
    C --> D["Vercel updates<br/>the website"]
```

There is no server or database. The math runs ahead of time, and the website just reads one file, `results.json`.

## The math

**Growth of a split.** Each fund's share times its expected growth, added up:

```math
\text{growth} = w \cdot \mu
```

**Bumpiness of a split.** The covariance matrix Σ holds how bumpy each fund is and how much each pair moves together. This is why mixing helps: when funds don't fall together, the bumps partly cancel.

```math
\text{bumpiness} = \sqrt{w^\top \Sigma \, w}
```

**Best split.** The least bumpy one for a given growth, with shares adding up to 100% and every rule obeyed. It is solved with SciPy's SLSQP. All the best splits together form the **efficient frontier**.

**What a rule costs.** To be fair, two sets of rules must be compared at the same risk. So the code keeps halving the range of possible growth until the bumpiness matches, like guessing a number by going higher or lower:

```mermaid
flowchart LR
    A["Try the growth<br/>in the middle"] --> B{"Bumpier than<br/>the target?"}
    B -- "Yes, aim lower" --> C["Keep the<br/>lower half"]
    B -- "No, aim higher" --> D["Keep the<br/>upper half"]
    C --> E{"Done<br/>25 times?"}
    D --> E
    E -- No --> A
    E -- Yes --> F["The most growth<br/>at that risk"]
```

## Choices worth explaining

- **Past growth is pulled halfway toward the average** of the five risky funds (called shrinkage). Past winners were often lucky, and an optimizer that trusts the past fully piles into them. Cash is left alone, because its growth is an interest rate.
- **All funds are judged on the same months,** so none looks good just for missing a crash.
- **Bad data stops the build.** Missing months or prices raise an error instead of publishing wrong numbers.

## Where things are

| File | What it does |
|---|---|
| [`optimizer/config.py`](optimizer/config.py) | Every assumption and rule. Start here to change something |
| [`optimizer/data.py`](optimizer/data.py) | Downloads and checks the prices |
| [`optimizer/core.py`](optimizer/core.py) | All the math |
| [`optimizer/excel.py`](optimizer/excel.py) | Writes the Excel workbook, with live formulas |
| [`build.py`](build.py) | Runs every step and saves the results |
| [`web/`](web) | The website, in React and TypeScript |
| [`tests/`](tests) | The tests |

## Run it

```bash
pip install -r requirements.txt
python -m pytest            # run the tests
python build.py             # download prices and build the results
cd web && npm install && npm run dev
```

## Tests

The 11 tests check, among other things, that:

- a two-fund case matches the textbook answer
- every split obeys the family's rules
- out of 20,000 random splits, none that follows the rules beats the curve
- missing or bad prices are refused

## Limits

- The future can look very different from the past, and funds that usually move apart can fall together in a panic.
- Taxes and fees are left out.
- Crisis losses use month-end prices, so the worst day was often worse.
- The family is made up. This is a student project, not financial advice.

## Author

William Mahunda, Computer Science, Alfred University
