"""Step 1: get the price history."""
from pathlib import Path

import pandas as pd

from .config import FUNDS

PRICES = Path(__file__).parent.parent / "data" / "prices.csv"


def download() -> pd.DataFrame:
    """Month-end prices with dividends included, from Yahoo Finance."""
    import yfinance as yf

    daily = yf.download(list(FUNDS), start="2004-01-01", auto_adjust=True, progress=False)["Close"]
    monthly = daily[list(FUNDS)].resample("ME").last()
    # The current month isn't over, so its "month-end" price isn't one yet.
    this_month = pd.Timestamp.today().to_period("M")
    monthly = monthly[monthly.index.to_period("M") < this_month]
    # Keep only months where every fund existed, so all are judged on the same years.
    return monthly.dropna()


def check(prices: pd.DataFrame) -> None:
    """Stop loudly if the data looks wrong, instead of publishing bad numbers."""
    if list(prices.columns) != list(FUNDS):
        raise ValueError(f"Expected {list(FUNDS)}, got {list(prices.columns)}")
    if len(prices) < 120:
        raise ValueError(f"Only {len(prices)} months of data; need at least 120")
    if prices.isna().any().any() or (prices <= 0).any().any():
        raise ValueError("Missing or non-positive prices")
    months = prices.index.to_period("M")
    if len(months) != (months[-1] - months[0]).n + 1:
        raise ValueError("There are gaps between months")


def save(prices: pd.DataFrame) -> None:
    prices.round(4).to_csv(PRICES, index_label="date")


def load() -> pd.DataFrame:
    return pd.read_csv(PRICES, index_col="date", parse_dates=True)
