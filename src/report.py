"""Run everything and save the results.

    python -m src.report            # use cached prices if present
    python -m src.report --refresh  # download again
"""

import sys

import matplotlib

matplotlib.use("Agg")  # save charts to files, no pop-up windows
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from src import config
from src.data import load_prices
from src.loans import build_loan_book
from src.scenarios import run_stress_tests
from src.var import normal_var_es, rolling_historical_var, tail_stats, treasury_pnl, var_table


def _m(x):
    return f"${x / 1e6:,.1f}m"


def plot_tails(total, path):
    """Histogram of daily P&L against the bell curve and the fitted Student-t."""
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(total / 1e6, bins=120, density=True, alpha=0.5, label="Actual daily P&L")
    x = np.linspace(total.min(), total.max(), 500)
    ax.plot(x / 1e6, stats.norm.pdf(x, total.mean(), total.std()) * 1e6, label="Normal (bell curve)")
    df, loc, scale = stats.t.fit(total)
    ax.plot(x / 1e6, stats.t.pdf(x, df, loc, scale) * 1e6, label=f"Student-t (df={df:.1f})")
    ax.set_yscale("log")
    ax.set_xlabel("Daily P&L ($m)")
    ax.set_title("Crypto P&L has fat tails: the bell curve misses the crash days")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_rolling_var(pnl, path):
    total = pnl["TOTAL"]
    rolling = rolling_historical_var(pnl)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(total.index, total / 1e6, width=1.5, color="grey", alpha=0.6, label="Daily P&L")
    ax.plot(rolling.index, -rolling / 1e6, color="crimson", label="1-year rolling 99% VaR")
    ax.set_ylabel("$m")
    ax.set_title("Daily P&L vs rolling historical VaR")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_stress(stress, path):
    fig, ax = plt.subplots(figsize=(10, 5))
    names = stress.index
    ax.barh(names, -stress["treasury_pnl_usd"] / 1e6, label="Treasury loss")
    ax.barh(names, stress["bad_debt_usd"] / 1e6, left=-stress["treasury_pnl_usd"] / 1e6, label="Loan bad debt")
    ax.set_xlabel("Loss ($m)")
    ax.set_title("Stress test losses by scenario")
    ax.invert_yaxis()
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(refresh=False):
    prices = load_prices(refresh=refresh)
    pnl = treasury_pnl(prices)
    book = build_loan_book()
    table = var_table(pnl)
    tails = tail_stats(pnl)
    stress = run_stress_tests(prices, book)

    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(config.REPORTS_DIR / "var_comparison.csv")
    stress.to_csv(config.REPORTS_DIR / "stress_tests.csv")
    book.to_csv(config.REPORTS_DIR / "loan_book.csv", index=False)
    plot_tails(pnl["TOTAL"], config.REPORTS_DIR / "fat_tails.png")
    plot_rolling_var(pnl, config.REPORTS_DIR / "rolling_var.png")
    plot_stress(stress, config.REPORTS_DIR / "stress_tests.png")

    total_book = sum(config.TREASURY.values())
    print(f"\nTreasury book {_m(total_book)} | {pnl.index.min():%Y-%m-%d} to {pnl.index.max():%Y-%m-%d}")
    print(f"\n1-day 99% VaR and Expected Shortfall:")
    for method, row in table.iterrows():
        print(f"  {method:<24} VaR {_m(row['VaR']):>9}   ES {_m(row['Expected Shortfall']):>9}")
    print(
        f"\nFat tails: excess kurtosis {tails['excess_kurtosis']:.1f} (bell curve = 0); "
        f"normal VaR was breached {tails['normal_var_breaches']} times vs "
        f"{tails['expected_breaches']:.0f} expected"
    )
    print(f"\nLoan book: {len(book)} loans, {_m(book['loan_usd'].sum())} lent")
    print("\nStress tests:")
    for name, r in stress.iterrows():
        note = f"  (proxy: {r['proxied']})" if r["proxied"] else ""
        print(
            f"  {name:<38} BTC {r['BTC move']:+.0%}  treasury {_m(r['treasury_pnl_usd']):>9}  "
            f"liquidations {r['liquidations']:>3}  bad debt {_m(r['bad_debt_usd']):>8}{note}"
        )
    print(f"\nSaved tables and charts to {config.REPORTS_DIR.relative_to(config.ROOT)}/")


if __name__ == "__main__":
    main(refresh="--refresh" in sys.argv)
