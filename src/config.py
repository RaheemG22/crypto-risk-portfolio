"""Settings for a hypothetical crypto lender. Every position and loan is made up; amounts are in USD."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
REPORTS_DIR = ROOT / "reports"

START_DATE = "2019-01-01"
CONFIDENCE = 0.99
SEED = 42  # fixed so the made-up loan book is the same on every run

# Yahoo Finance tickers -> short names
TICKERS = {
    "BTC-USD": "BTC",
    "ETH-USD": "ETH",
    "SOL-USD": "SOL",
    "USDC-USD": "USDC",
    "USDT-USD": "USDT",
}
STABLECOINS = ["USDC", "USDT"]

# The firm's own treasury holdings (market value in USD)
TREASURY = {"BTC": 40_000_000, "ETH": 25_000_000, "SOL": 5_000_000, "USDC": 20_000_000, "USDT": 10_000_000}

# Customer loan book: borrowers post crypto collateral and borrow USD stablecoins.
# LTV = loan / collateral value. Riskier coins get stricter limits.
LOAN_BOOK = {
    "n_loans": 500,
    "total_loans_usd": 150_000_000,
    "collateral_mix": {"BTC": 0.50, "ETH": 0.35, "SOL": 0.15},
}
LTV_POLICY = {
    #        max LTV at origination, margin call, forced liquidation
    "BTC": {"initial": 0.65, "margin_call": 0.75, "liquidation": 0.83},
    "ETH": {"initial": 0.65, "margin_call": 0.75, "liquidation": 0.83},
    "SOL": {"initial": 0.50, "margin_call": 0.65, "liquidation": 0.75},
}
# Discount when the firm dumps liquidated collateral into a falling market
SLIPPAGE = {"normal": 0.02, "stressed": 0.10}

# Historical crash windows: shocks are measured from the first close to the
# lowest close inside each window (daily closes, so intraday lows are deeper).
HISTORICAL_SCENARIOS = {
    "COVID crash (Mar 2020)": ("2020-03-07", "2020-03-16"),
    "Terra/LUNA collapse (May 2022)": ("2022-05-05", "2022-05-12"),
    "FTX collapse (Nov 2022)": ("2022-11-06", "2022-11-10"),
    "USDC depeg / SVB (Mar 2023)": ("2023-03-09", "2023-03-12"),
}
# Hypothetical shocks (decimal price moves) for things history hasn't shown yet
HYPOTHETICAL_SCENARIOS = {
    "Severe crash (hypothetical)": {"BTC": -0.50, "ETH": -0.60, "SOL": -0.75, "USDC": 0.0, "USDT": 0.0},
    "USDC breaks to $0.88 (hypothetical)": {"BTC": -0.10, "ETH": -0.12, "SOL": -0.15, "USDC": -0.12, "USDT": -0.02},
}
