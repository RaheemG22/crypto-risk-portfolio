# Crypto Risk Portfolio

Crypto market risk: VaR, Expected Shortfall and liquidation stress tests on a crypto lending book, covering the COVID, LUNA and FTX crashes and the USDC depeg. Python.

> **The question this project answers:** if crypto crashes tonight, how much does the firm lose, and which borrowers get liquidated?

## The setup

A hypothetical crypto lender. All positions and loans are made up; prices are public market data.

| Book | What's in it |
|---|---|
| Treasury | $100m: BTC $40m, ETH $25m, SOL $5m, USDC $20m, USDT $10m |
| Loan book | 500 loans, $150m lent in stablecoins, backed by BTC / ETH / SOL collateral |

**Loan-to-value (LTV) policy:** riskier collateral gets stricter limits.

| Collateral | Max LTV at start | Margin call | Forced liquidation |
|---|---|---|---|
| BTC, ETH | 65% | 75% | 83% |
| SOL | 50% | 65% | 75% |

## What it does

| Part | Method |
|---|---|
| **VaR and Expected Shortfall** | 1-day 99%, three ways: historical, normal (bell curve) and Student-t (fat tails) |
| **Fat-tail check** | Excess kurtosis, and how often the bell-curve VaR is breached vs how often it should be |
| **Rolling VaR** | 1-year rolling historical VaR, to see risk change through each cycle |
| **Liquidation stress test** | Replays real crash windows, then counts margin calls, liquidations and bad debt |
| **Stablecoin depeg** | What happens when the "safe" collateral breaks |

### Stress scenarios

| Scenario | Source |
|---|---|
| COVID crash, Mar 2020 | Measured from real prices |
| Terra/LUNA collapse, May 2022 | Measured from real prices |
| FTX collapse, Nov 2022 | Measured from real prices |
| USDC depeg / SVB, Mar 2023 | Measured from real prices |
| Severe crash: BTC −50%, ETH −60%, SOL −75% | Hypothetical |
| USDC breaks to $0.88 | Hypothetical, near the Mar 2023 intraday low |

**Bad debt** = what the firm eats when liquidated collateral, sold at a 10% fire-sale discount, is worth less than the loan.

## Key results

_Run `python -m src.report`, then add the numbers here._

## How to run

```bash
pip install -r requirements.txt
python -m pytest tests     # checks the maths
python -m src.report       # downloads prices, runs everything, saves to reports/
```

Outputs in `reports/`: `var_comparison.csv`, `stress_tests.csv`, `loan_book.csv`, `fat_tails.png`, `rolling_var.png`, `stress_tests.png`.

## Data notes and limits

- Daily closes from Yahoo Finance. Crypto trades 24/7 on UTC days, so there's no exchange-calendar issue.
- Shocks use daily closes, so they understate intraday crashes. USDC's daily close in Mar 2023 never showed the ~$0.88 intraday low, which is why the hypothetical depeg scenario exists.
- SOL listed in 2020. For the COVID window, it takes the worst move of BTC and ETH as a proxy, and the output flags this.
- Shocks hit instantly. Real liquidations happen in a falling market over hours, which the 10% slippage approximates.
- The loan book is randomly generated with a fixed seed, so every run gives the same book.

## Repository layout

```
src/config.py     portfolio, loan policy and scenarios: all settings in one place
src/data.py       price download and caching
src/var.py        VaR, Expected Shortfall and fat-tail statistics
src/loans.py      loan book and liquidation logic
src/scenarios.py  crash windows -> shocks, and the stress-test table
src/report.py     runs everything, prints a summary, saves tables and charts
tests/            checks on the maths using made-up numbers
```

## Disclaimer

Built for learning and portfolio purposes, using **public data only**. It contains no confidential information from any employer. All positions and loans are hypothetical, and nothing here is investment advice.
