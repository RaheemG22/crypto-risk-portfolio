"""Download and cache daily crypto prices from Yahoo Finance's public chart endpoint."""

import warnings

import pandas as pd

from src import config

YAHOO_CHART_URL = "https://query2.finance.yahoo.com/v8/finance/chart/{ticker}"


def parse_yahoo_chart(payload):
    """Raw Yahoo chart JSON -> daily close series indexed by UTC date.

    Crypto trades 24/7 and Yahoo uses UTC days, so no exchange-calendar or
    summer-time headaches here (unlike the EGX in project 1).
    """
    result = payload["chart"]["result"][0]
    timestamps = result.get("timestamp") or []
    closes = result["indicators"]["quote"][0]["close"]
    dates = pd.to_datetime(timestamps, unit="s", utc=True).tz_localize(None).normalize()
    series = pd.Series(closes, index=dates, dtype=float)
    return series[~series.index.duplicated(keep="last")].dropna()


def fetch_yahoo_chart(ticker, start=config.START_DATE):
    import requests

    params = {
        "period1": int(pd.Timestamp(start, tz="UTC").timestamp()),
        "period2": int(pd.Timestamp.now(tz="UTC").timestamp()),
        "interval": "1d",
    }
    resp = requests.get(
        YAHOO_CHART_URL.format(ticker=ticker),
        params=params,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30,
    )
    resp.raise_for_status()
    return parse_yahoo_chart(resp.json())


def load_prices(refresh=False):
    """Close prices for every asset, cached to data/raw/prices.csv.

    Assets keep their own start dates (SOL only lists from 2020), so the
    table has gaps at the top. Each calculation decides how to handle them.
    """
    cache = config.RAW_DIR / "prices.csv"
    if cache.exists() and not refresh:
        return pd.read_csv(cache, index_col=0, parse_dates=True)

    series = {}
    for ticker, name in config.TICKERS.items():
        try:
            series[name] = fetch_yahoo_chart(ticker)
        except Exception as err:
            warnings.warn(f"{ticker} failed: {err}")
    prices = pd.DataFrame(series).sort_index()

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    prices.to_csv(cache)
    return prices
