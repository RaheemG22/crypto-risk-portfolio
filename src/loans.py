"""A made-up crypto-backed loan book and what crashes do to it."""

import numpy as np
import pandas as pd

from src import config


def build_loan_book(seed=config.SEED, settings=config.LOAN_BOOK, policy=config.LTV_POLICY):
    """Random but realistic-looking loans: a few whales, many small borrowers.

    Each loan starts at or below its coin's maximum starting LTV.
    """
    rng = np.random.default_rng(seed)
    n = settings["n_loans"]
    assets = list(settings["collateral_mix"])
    weights = list(settings["collateral_mix"].values())

    collateral_asset = rng.choice(assets, size=n, p=weights)
    sizes = rng.lognormal(mean=0, sigma=1.2, size=n)  # long right tail = whales
    loan_usd = sizes / sizes.sum() * settings["total_loans_usd"]

    max_ltv = np.array([policy[a]["initial"] for a in collateral_asset])
    start_ltv = rng.uniform(0.35, 1.0, size=n) * max_ltv
    collateral_usd = loan_usd / start_ltv

    return pd.DataFrame(
        {
            "collateral_asset": collateral_asset,
            "loan_usd": loan_usd,
            "collateral_usd": collateral_usd,
            "ltv": start_ltv,
        }
    )


def stress_loan_book(book, shocks, slippage, policy=config.LTV_POLICY):
    """Apply price shocks and sort each loan into healthy / margin call / liquidated.

    Bad debt: when liquidated collateral, sold at a discount (slippage),
    is worth less than the loan, the firm eats the gap.
    """
    shocked = book.copy()
    move = shocked["collateral_asset"].map(shocks).fillna(0.0)
    shocked["collateral_usd"] = shocked["collateral_usd"] * (1 + move)
    shocked["ltv"] = shocked["loan_usd"] / shocked["collateral_usd"]

    mc = shocked["collateral_asset"].map(lambda a: policy[a]["margin_call"])
    liq = shocked["collateral_asset"].map(lambda a: policy[a]["liquidation"])
    shocked["status"] = np.select(
        [shocked["ltv"] >= liq, shocked["ltv"] >= mc], ["liquidated", "margin call"], default="healthy"
    )

    recovery = shocked["collateral_usd"] * (1 - slippage)
    shortfall = (shocked["loan_usd"] - recovery).clip(lower=0)
    shocked["bad_debt"] = np.where(shocked["status"] == "liquidated", shortfall, 0.0)
    return shocked


def summarise_stress(shocked):
    """One line per scenario: how many loans hit each trigger and the loss."""
    liquidated = shocked["status"] == "liquidated"
    return {
        "margin_calls": int((shocked["status"] == "margin call").sum()),
        "liquidations": int(liquidated.sum()),
        "liquidated_loans_usd": float(shocked.loc[liquidated, "loan_usd"].sum()),
        "bad_debt_usd": float(shocked["bad_debt"].sum()),
    }
