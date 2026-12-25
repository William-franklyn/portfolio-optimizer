"""Steps 2 to 5: measure the funds, find the best splits, replay bad times."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .config import CASH, MONTHS, POINTS, SHRINK


# ---------- Step 2: measure growth, bumpiness, and what moves together ----------

def monthly_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """How much each fund grew or fell each month (0.02 means +2%)."""
    return prices.pct_change().dropna()


def expected_growth(returns: pd.DataFrame, shrink: float = SHRINK) -> pd.Series:
    """Average yearly growth, pulled partway toward the average of the risky funds.

    Cash is left alone: its growth is an interest rate, not luck.
    """
    past = returns.mean() * MONTHS
    risky = past.index != CASH
    used = past.copy()
    used[risky] = (1 - shrink) * past[risky] + shrink * past[risky].mean()
    return used


def covariance(returns: pd.DataFrame) -> pd.DataFrame:
    """How bumpy each fund is, and how much each pair moves together, per year."""
    return returns.cov() * MONTHS


def growth(weights, mu) -> float:
    return float(np.dot(weights, mu))


def bumpiness(weights, cov) -> float:
    """Volatility: the usual size of a year's surprise, up or down."""
    return float(np.sqrt(weights @ np.asarray(cov) @ weights))


# ---------- Steps 3 and 4: find the best splits that obey the rules ----------

def smoothest(mu, cov, bounds, target=None) -> np.ndarray:
    """The split with the least bumpiness, optionally hitting a growth target."""
    mu, cov = np.asarray(mu), np.asarray(cov)
    low, high = np.array(bounds).T
    must = [{"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones_like(w)}]
    if target is not None:
        must.append({"type": "eq", "fun": lambda w: w @ mu - target, "jac": lambda w: mu})
    start = low + (high - low) * (1 - low.sum()) / (high - low).sum()
    # Work in units of the average variance so the solver isn't squinting at tiny numbers.
    scale = np.trace(cov) / len(mu)
    result = minimize(
        lambda w: w @ cov @ w / scale, start, jac=lambda w: 2 * cov @ w / scale,
        method="SLSQP", bounds=bounds, constraints=must,
        options={"ftol": 1e-12, "maxiter": 1000},
    )
    if not result.success:
        raise RuntimeError(f"No split found for target {target}: {result.message}")
    return result.x


def fastest(mu, bounds) -> np.ndarray:
    """The split with the most growth: fill the best fund to its limit, then the next."""
    low, high = np.array(bounds).T
    weights, left = low.copy(), 1 - low.sum()
    for i in np.argsort(-np.asarray(mu)):
        add = min(high[i] - low[i], left)
        weights[i] += add
        left -= add
    return weights


def frontier(mu, cov, bounds, points: int = POINTS) -> list[np.ndarray]:
    """The efficient frontier: from the smoothest split to the fastest one."""
    safe, fast = smoothest(mu, cov, bounds), fastest(mu, bounds)
    targets = np.linspace(growth(safe, mu), growth(fast, mu), points)
    return [safe, *(smoothest(mu, cov, bounds, t) for t in targets[1:-1]), fast]


def best_at_risk(risk: float, mu, cov, bounds) -> np.ndarray:
    """The split with the most growth that is no bumpier than `risk`.

    Lets us compare two sets of rules fairly, at the same risk. More growth always
    means more bumps, so keep halving the range until the bumps match.
    """
    fast = fastest(mu, bounds)
    if bumpiness(fast, cov) <= risk:
        return fast
    best = smoothest(mu, cov, bounds)
    low, high = growth(best, mu), growth(fast, mu)
    for _ in range(25):
        middle = (low + high) / 2
        split = smoothest(mu, cov, bounds, middle)
        if bumpiness(split, cov) <= risk:
            low, best = middle, split
        else:
            high = middle
    return best


# ---------- Step 5: replay bad times ----------

def fund_changes(prices: pd.DataFrame, start: str, end: str) -> np.ndarray:
    """How much each fund rose or fell over a crisis."""
    return (prices.loc[end].iloc[-1] / prices.loc[start].iloc[-1] - 1).to_numpy()


def crisis_change(weights, prices: pd.DataFrame, start: str, end: str) -> float:
    """What this split would have gained or lost if bought just before a crisis."""
    return float(np.dot(weights, fund_changes(prices, start, end)))


def worst_year(weights, returns: pd.DataFrame) -> float:
    """The worst 12 months in a row, resetting to the chosen split every month."""
    portfolio = returns @ weights
    return float(((1 + portfolio).rolling(MONTHS).apply(np.prod, raw=True) - 1).min())
