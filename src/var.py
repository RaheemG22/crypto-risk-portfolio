"""Value at Risk and Expected Shortfall, three ways.

Sign convention: P&L is negative for losses; VaR and ES are reported as
positive loss amounts ("we could lose X").
"""

import numpy as np
import pandas as pd
from scipy import stats

from src import config


def treasury_pnl(prices, holdings=config.TREASURY):
    """Daily USD P&L of the treasury book: value x daily return, from the day every asset has data."""
    held = {k: v for k, v in holdings.items() if k in prices}
    returns = prices[list(held)].pct_change().dropna(how="any")
    pnl = returns * pd.Series(held)
    pnl["TOTAL"] = pnl.sum(axis=1)
    return pnl


def historical_var_es(pnl, confidence=config.CONFIDENCE):
    """Read the loss straight off history: no distribution assumed."""
    cutoff = np.quantile(pnl, 1 - confidence)
    tail = pnl[pnl <= cutoff]
    return -cutoff, -tail.mean()


def normal_var_es(pnl, confidence=config.CONFIDENCE):
    """Assume P&L is a bell curve. Fast, common, and too optimistic for crypto."""
    mu, sigma = pnl.mean(), pnl.std(ddof=1)
    z = stats.norm.ppf(1 - confidence)
    var = -(mu + sigma * z)
    es = -(mu - sigma * stats.norm.pdf(z) / (1 - confidence))
    return var, es


def student_t_var_es(pnl, confidence=config.CONFIDENCE):
    """Fit a fat-tailed Student-t; low degrees of freedom = more extreme days.

    Returns VaR, ES and the fitted degrees of freedom.
    """
    df, loc, scale = stats.t.fit(pnl)
    alpha = 1 - confidence
    q = stats.t.ppf(alpha, df)
    var = -(loc + scale * q)
    # closed-form ES for a location-scale Student-t (valid for df > 1)
    es = -(loc - scale * (df + q**2) / (df - 1) * stats.t.pdf(q, df) / alpha)
    return var, es, df


def var_table(pnl, confidence=config.CONFIDENCE):
    """Side-by-side comparison of the three methods for the TOTAL book."""
    total = pnl["TOTAL"]
    h_var, h_es = historical_var_es(total, confidence)
    n_var, n_es = normal_var_es(total, confidence)
    t_var, t_es, df = student_t_var_es(total, confidence)
    return pd.DataFrame(
        {"VaR": [h_var, n_var, t_var], "Expected Shortfall": [h_es, n_es, t_es]},
        index=["Historical", "Normal (bell curve)", f"Student-t (df={df:.1f})"],
    )


def tail_stats(pnl):
    """Numbers that show *why* the bell curve fails: kurtosis and real vs expected breaches."""
    total = pnl["TOTAL"]
    n_var, _ = normal_var_es(total)
    breaches = int((total < -n_var).sum())
    expected = len(total) * (1 - config.CONFIDENCE)
    return {
        "days": len(total),
        "excess_kurtosis": float(stats.kurtosis(total)),  # 0 for a bell curve
        "normal_var_breaches": breaches,
        "expected_breaches": expected,
    }


def rolling_historical_var(pnl, window=365, confidence=config.CONFIDENCE):
    """1-year rolling historical VaR, to see risk change through each cycle."""
    return -pnl["TOTAL"].rolling(window).quantile(1 - confidence)
