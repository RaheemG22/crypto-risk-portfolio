"""Checks on the risk maths with small made-up numbers (no real data)."""

import numpy as np
import pandas as pd
import pytest

from src.data import parse_yahoo_chart
from src.loans import build_loan_book, stress_loan_book, summarise_stress
from src.scenarios import window_shock
from src.var import historical_var_es, normal_var_es, student_t_var_es

POLICY = {"BTC": {"initial": 0.65, "margin_call": 0.75, "liquidation": 0.83}}


def test_historical_var_reads_the_tail():
    pnl = pd.Series(np.arange(-50, 50, dtype=float))  # 100 days: -50 .. 49
    var, es = historical_var_es(pnl, confidence=0.95)
    assert var == pytest.approx(45.05)  # 5th percentile loss
    assert es > var  # ES averages the losses beyond VaR, so it is always bigger


def test_fat_tails_make_student_t_var_bigger_than_normal():
    rng = np.random.default_rng(0)
    pnl = pd.Series(rng.standard_t(df=3, size=20_000))
    n_var, _ = normal_var_es(pnl)
    t_var, _, df = student_t_var_es(pnl)
    assert df < 5
    assert t_var > n_var


def test_normal_var_matches_textbook():
    rng = np.random.default_rng(1)
    pnl = pd.Series(rng.normal(0, 1, 200_000))
    var, _ = normal_var_es(pnl, confidence=0.99)
    assert var == pytest.approx(2.326, abs=0.02)  # 99% z-score


def test_loan_triggers_and_bad_debt():
    book = pd.DataFrame(
        {"collateral_asset": ["BTC"] * 3, "loan_usd": [60.0, 60.0, 60.0], "collateral_usd": [100.0, 80.0, 70.0]}
    )
    shocked = stress_loan_book(book, {"BTC": -0.25}, slippage=0.10, policy=POLICY)
    # LTVs after a 25% fall: 0.80 (margin call), 1.00 and 1.14 (liquidated)
    assert shocked["status"].tolist() == ["margin call", "liquidated", "liquidated"]
    # 70 -> 52.5 collateral, sold at 10% off = 47.25, loan 60 -> 12.75 bad debt
    assert shocked["bad_debt"].iloc[2] == pytest.approx(12.75)
    assert summarise_stress(shocked)["liquidations"] == 2


def test_loan_book_respects_starting_ltv_limits():
    book = build_loan_book()
    assert (book["ltv"] <= 0.65 + 1e-9).all()
    assert book["loan_usd"].sum() == pytest.approx(150_000_000)


def test_window_shock_uses_lowest_close_and_proxies_missing_assets():
    dates = pd.date_range("2022-05-05", periods=4)
    prices = pd.DataFrame(
        {"BTC": [100.0, 80.0, 70.0, 90.0], "ETH": [10.0, 6.0, 7.0, 8.0], "SOL": [np.nan] * 4, "USDC": [1.0] * 4},
        index=dates,
    )
    shocks, proxied = window_shock(prices, "2022-05-05", "2022-05-08")
    assert shocks["BTC"] == pytest.approx(-0.30)
    assert shocks["ETH"] == pytest.approx(-0.40)
    assert shocks["SOL"] == pytest.approx(-0.40) and proxied == ["SOL"]  # worst of BTC/ETH
    assert shocks["USDC"] == 0.0


def test_parse_yahoo_chart_uses_utc_dates():
    ts = [int(pd.Timestamp("2023-03-11", tz="UTC").timestamp())]
    payload = {"chart": {"result": [{"timestamp": ts, "indicators": {"quote": [{"close": [0.88]}]}}]}}
    s = parse_yahoo_chart(payload)
    assert s.index[0] == pd.Timestamp("2023-03-11") and s.iloc[0] == 0.88
