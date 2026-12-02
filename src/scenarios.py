"""Turn real crash windows into price shocks, then run every scenario."""

import pandas as pd

from src import config
from src.loans import stress_loan_book, summarise_stress


def window_shock(prices, start, end):
    """Worst move inside a window: first close -> lowest close, per asset.

    An asset with no data in the window (SOL didn't list until 2020) gets the
    worst move of the other non-stablecoins, so the shock isn't silently zero.
    """
    window = prices.loc[start:end]
    shocks = {}
    for asset in prices:
        col = window[asset].dropna()
        shocks[asset] = float(col.min() / col.iloc[0] - 1) if len(col) > 1 else None

    volatile = [a for a in shocks if a not in config.STABLECOINS and shocks[a] is not None]
    proxy = min(shocks[a] for a in volatile) if volatile else 0.0
    proxied = [a for a, s in shocks.items() if s is None]
    for a in proxied:
        shocks[a] = 0.0 if a in config.STABLECOINS else proxy
    return shocks, proxied


def all_scenarios(prices):
    """Historical windows (measured from data) plus hypothetical shocks."""
    out = {}
    for name, (start, end) in config.HISTORICAL_SCENARIOS.items():
        shocks, proxied = window_shock(prices, start, end)
        out[name] = {"shocks": shocks, "proxied": proxied, "slippage": config.SLIPPAGE["stressed"]}
    for name, shocks in config.HYPOTHETICAL_SCENARIOS.items():
        out[name] = {"shocks": shocks, "proxied": [], "slippage": config.SLIPPAGE["stressed"]}
    return out


def run_stress_tests(prices, book, holdings=config.TREASURY):
    """Treasury loss + loan-book damage for each scenario, as one table."""
    rows = []
    for name, sc in all_scenarios(prices).items():
        treasury_loss = sum(holdings[a] * sc["shocks"].get(a, 0.0) for a in holdings)
        loans = summarise_stress(stress_loan_book(book, sc["shocks"], sc["slippage"]))
        rows.append(
            {
                "scenario": name,
                **{f"{a} move": sc["shocks"].get(a, 0.0) for a in config.TICKERS.values()},
                "treasury_pnl_usd": treasury_loss,
                **loans,
                "total_loss_usd": -treasury_loss + loans["bad_debt_usd"],
                "proxied": ", ".join(sc["proxied"]),
            }
        )
    return pd.DataFrame(rows).set_index("scenario")
