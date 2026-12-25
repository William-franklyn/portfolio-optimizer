"""Made-up prices are used here ONLY to test the math. The website uses real ones."""
import numpy as np
import pandas as pd
import pytest

from optimizer import core, data
from optimizer.config import CASH, CRISES, FUNDS, NO_HOUSE_RULES, RULES


@pytest.fixture(scope="module")
def prices():
    rng = np.random.default_rng(7)
    yearly = np.array([0.10, 0.07, 0.03, 0.08, 0.08, 0.015])
    vol = np.array([0.15, 0.17, 0.05, 0.16, 0.20, 0.005])
    corr = np.full((6, 6), 0.2)
    np.fill_diagonal(corr, 1)
    steps = rng.multivariate_normal(yearly / 12, np.outer(vol, vol) * corr / 12, 220)
    dates = pd.date_range("2007-06-30", periods=220, freq="ME")
    return pd.DataFrame(100 * np.cumprod(1 + steps, axis=0), dates, list(FUNDS))


@pytest.fixture(scope="module")
def stats(prices):
    returns = core.monthly_returns(prices)
    return returns, core.expected_growth(returns), core.covariance(returns)


def test_two_funds_match_the_textbook_answer():
    # Uncorrelated funds with volatilities 10% and 20%: the smoothest mix is 80/20.
    cov = np.diag([0.01, 0.04])
    w = core.smoothest([0.05, 0.08], cov, [(0, 1), (0, 1)])
    assert w == pytest.approx([0.8, 0.2], abs=1e-4)
    assert core.bumpiness(w, cov) == pytest.approx(np.sqrt(0.008), abs=1e-6)


def test_every_split_obeys_the_family_rules(stats):
    _, mu, cov = stats
    for w in core.frontier(mu, cov, list(RULES.values())):
        assert w.sum() == pytest.approx(1, abs=1e-6)
        for share, (low, high) in zip(w, RULES.values()):
            assert low - 1e-6 <= share <= high + 1e-6
        assert w[list(FUNDS).index(CASH)] >= 0.12 - 1e-6   # the house money


def test_more_growth_always_means_more_bumps(stats):
    _, mu, cov = stats
    curve = core.frontier(mu, cov, list(RULES.values()))
    assert np.all(np.diff([core.growth(w, mu) for w in curve]) > 0)
    assert np.all(np.diff([core.bumpiness(w, cov) for w in curve]) > -1e-7)


def test_no_random_split_beats_the_curve(stats):
    # Try 20,000 random legal splits. None may be smoother at the same growth.
    _, mu, cov = stats
    bounds = list(RULES.values())
    curve = core.frontier(mu, cov, bounds)
    g = [core.growth(w, mu) for w in curve]
    v = [core.bumpiness(w, cov) for w in curve]
    low, high = np.array(bounds).T
    tries = np.random.default_rng(1).dirichlet(np.ones(6), 20_000) * (1 - low.sum()) + low
    tries = tries[(tries <= high).all(axis=1)]
    assert len(tries) > 500
    for w in tries:
        growth = core.growth(w, mu)
        if growth >= g[0]:
            assert core.bumpiness(w, cov) >= np.interp(growth, g, v) - 2e-4


def test_rules_never_help(stats):
    # Rules can only shrink the choices, so the free curve is at least as smooth.
    _, mu, cov = stats
    free = [(0.0, 1.0)] * 6
    for w in core.frontier(mu, cov, list(RULES.values()))[1:-1]:
        best = core.smoothest(mu, cov, free, core.growth(w, mu))
        assert core.bumpiness(best, cov) <= core.bumpiness(w, cov) + 1e-6


def test_dropping_the_house_rule_never_hurts_at_the_same_risk(stats):
    _, mu, cov = stats
    for w in core.frontier(mu, cov, list(RULES.values()))[::4]:
        risk = core.bumpiness(w, cov)
        split = core.best_at_risk(risk, mu, cov, list(NO_HOUSE_RULES.values()))
        assert split.sum() == pytest.approx(1, abs=1e-6)
        assert core.bumpiness(split, cov) <= risk + 1e-9
        assert core.growth(split, mu) >= core.growth(w, mu) - 1e-5


def test_best_at_risk_lands_back_on_the_curve(stats):
    _, mu, cov = stats
    bounds = list(RULES.values())
    w = core.frontier(mu, cov, bounds)[12]
    again = core.best_at_risk(core.bumpiness(w, cov), mu, cov, bounds)
    assert core.growth(again, mu) == pytest.approx(core.growth(w, mu), abs=1e-5)


def test_shrinking_keeps_the_average_but_narrows_the_gap(stats):
    returns, _, _ = stats
    full, half = core.expected_growth(returns, 0), core.expected_growth(returns, 0.5)
    assert half[CASH] == full[CASH]   # cash is left alone
    full, half = full.drop(CASH), half.drop(CASH)
    assert half.mean() == pytest.approx(full.mean())
    assert np.ptp(half) == pytest.approx(np.ptp(full) / 2)


def test_crisis_change_by_hand():
    dates = pd.to_datetime(["2007-10-31", "2009-02-28"])
    prices = pd.DataFrame({"A": [100, 50], "B": [100, 110]}, dates)
    # Half loses 50%, half gains 10%: -25% + 5% = -20%.
    assert core.crisis_change([0.5, 0.5], prices, "2007-10", "2009-02") == pytest.approx(-0.20)


def test_crises_are_inside_the_data(prices):
    for start, end in CRISES.values():
        assert len(prices.loc[start]) and len(prices.loc[end])


def test_bad_data_is_refused(prices):
    data.check(prices)
    for bad in (prices.iloc[:50], prices.drop(prices.index[30]), prices.mask(prices == prices.iloc[3, 2])):
        with pytest.raises(ValueError):
            data.check(bad)
