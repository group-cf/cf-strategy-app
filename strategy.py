"""Calculations used by the app.

- get_data():  notebook sections 4.1 and 4.3 (data collection and returns), the same lines
               wrapped in a function. Copied 26 Nov 2026.
- backtest():  notebook section 5.1, copied unchanged. Copied 26 Nov 2026.
- perf_stats(): notebook section 6 (Table 1), C's code wrapped in a function. Copied 29 Nov 2026.
- tilt_weights(), drawdown(): app only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf


# ======================================================================
# NOTEBOOK 4.1 + 4.3: DATA COLLECTION AND RETURNS
# ======================================================================
def get_data(TICKERS, START, END, INTERVAL, RF_SERIES, RF_URL):
    """Monthly prices, monthly returns and the monthly risk-free rate, as in the notebook."""
    # --- Prices: monthly closes adjusted for dividends and splits ---------
    prices = yf.download(TICKERS, start=START, end=END, interval=INTERVAL,
                         auto_adjust=True, progress=False)['Close']
    prices.index = prices.index.tz_localize(None)   # remove time zone so dates match the FRED data
    prices = prices[TICKERS]                        # same column order as the parameters

    # --- Risk-free rate: 3-month T-bill from FRED -----
    rf_raw = pd.read_csv(RF_URL, index_col=0, parse_dates=True)
    rf_raw.columns = [RF_SERIES]                                            # name the column
    rf_raw[RF_SERIES] = pd.to_numeric(rf_raw[RF_SERIES], errors='coerce')   # make sure values are numbers

    # keep our period plus one earlier month: each month's return uses the
    # rate known at the start of that month, i.e. the previous month's rate
    rf_start = pd.Timestamp(START) - pd.DateOffset(months=1)
    rf_raw = rf_raw.loc[rf_start:prices.index[-1]]

    # --- Monthly returns of each asset ------------------------------------
    rets = prices.pct_change().iloc[1:]

    # --- Monthly risk-free rate -------------------------------------------
    rf_m = rf_raw[RF_SERIES] / 100 / 12
    rf = rf_m.shift(1).reindex(rets.index).rename('rf')

    # app-only safety checks (same conditions as notebook 4.2 / 4.3)
    if prices.isna().any().any():
        raise RuntimeError("Missing prices in the Yahoo Finance download.")
    if rf.isna().any():
        raise RuntimeError("Risk-free rate not aligned with returns.")
    return prices, rets, rf


# ======================================================================
# NOTEBOOK 5.1: BACKTEST FUNCTION (unchanged)
# ======================================================================
def backtest(rets, target_w, rebal_month=12, cost=0.005, initial_value=1.0, rebal='annual'):
    """Simulate a portfolio with fixed target weights, month by month.

    Inputs
      rets          : monthly asset returns (one column per asset)
      target_w      : target weights, e.g. {'VOO': 0.30, ...} (must sum to 1)
      rebal_month   : month in which weights are reset to target (12 = December)
      cost          : trading cost per amount traded (0.005 = 0.50%)
      initial_value : starting value (1 = growth of 1; 10_000 = USD 10,000)
      rebal         : 'annual' (our rule), 'monthly' or 'none'

    Outputs
      results, weights before trading, weights after trading (one row per month)
    """
    # Prepare inputs and check that the weights add up to 100%
    target_w = pd.Series(target_w, dtype=float)
    assert abs(target_w.sum() - 1) < 1e-9, "Target weights must sum to 1"
    asset_rets = rets[target_w.index]          # returns of the assets in this portfolio

    # Start: portfolio bought at the target weights (no cost on this first purchase)
    weights = target_w.copy()
    value = initial_value
    results, before, after = [], [], []

    # Month by month: each month starts from the previous month's end weights
    for date, month_rets in asset_rets.iterrows():

        # 1) Portfolio return, using last month's end weights (no future information)
        gross = (weights * month_rets).sum()

        # 2) Weights drift: each holding grows with its own return
        drifted = weights * (1 + month_rets) / (1 + gross)

        # 3) Rebalancing month: trade back to target; turnover = purchases + sales
        rebalance_now = (rebal == 'monthly') or (rebal == 'annual' and date.month == rebal_month)
        if rebalance_now:
            turnover = (target_w - drifted).abs().sum()
            new_weights = target_w.copy()
        else:
            turnover = 0.0
            new_weights = drifted

        # 4) Trading cost (cost rate x turnover), deducted in the month of the trade
        cost_share = cost * turnover
        value_before_cost = value * (1 + gross)
        value = value_before_cost * (1 - cost_share)
        net = (1 + gross) * (1 - cost_share) - 1

        # Save the month's results and weights
        results.append({'gross': gross, 'turnover': turnover, 'cost': cost_share, 'net': net,
                        'value': value, 'cost_amount': value_before_cost * cost_share})
        before.append(drifted)
        after.append(new_weights)
        weights = new_weights                  # end weights become next month's starting weights

    # Return three monthly tables
    idx = asset_rets.index
    return pd.DataFrame(results, index=idx), pd.DataFrame(before, index=idx), pd.DataFrame(after, index=idx)


# ======================================================================
# NOTEBOOK 6: PERFORMANCE MEASURES (Table 1)
# ======================================================================
def perf_stats(rs, rb, rf):
    """Table 1 of notebook section 6, as a function of the monthly net returns.

    Steps 1)-8) are C's section 6 code unchanged, except that the inputs are arguments
    instead of columns of `bt`, and the table stays in decimals (the notebook multiplies
    the return, volatility, alpha and tracking-error rows by 100 for display).
    Two app-only rows are added at the end: maximum drawdown (notebook section 7) and
    growth of 1.
    """
    #1)Monthly returns after costs and the risk-free rate
    df = pd.DataFrame ({"strat":rs, "bench": rb, "rf": rf}).dropna()

    #2)Excess returns over the risk-free rate, and active return vs the benchmark
    ex_s = df["strat"] - df["rf"]
    ex_b = df["bench"] - df["rf"]
    act = df["strat"] - df["bench"]

    #3)Annualised return and volatility (12 months per year)
    ret_s = df["strat"].mean() * 12
    ret_b = df["bench"].mean() * 12
    vol_s = df["strat"].std() * np.sqrt(12)
    vol_b = df["bench"].std() * np.sqrt(12)

    #4)Sharpe Ratio: average excess return per unit of risk
    sharpe_s = ex_s.mean() / ex_s.std() * np.sqrt(12)
    sharpe_b = ex_b.mean() / ex_b.std() * np.sqrt(12)

    #5)Beta: sensitivity of the strategy to the benchmark (CAPM regression slope)
    beta = np.cov(ex_s, ex_b)[0,1] / np.var(ex_b, ddof=1)

    #6)Alpha: annual return not explained by benchmark exposure
    alpha = (ex_s.mean() - beta * ex_b.mean()) * 12

    #7)Tracking error and information ratio: active return per unit of active risk
    te = act.std() * np.sqrt (12)
    ir = act.mean() * 12 / te

    #8)Results table (Table_1)
    table_1 = pd.DataFrame({
        'Strategy':  [ret_s, vol_s, sharpe_s, alpha, beta, te, ir],
        'Benchmark': [ret_b, vol_b, sharpe_b, 0, 1, 0, np.nan]},
        index=['Return', 'Volatility', 'Sharpe', 'Alpha', 'Beta', 'Tracking error', 'Information ratio'])

    # App only: maximum drawdown (as in notebook section 7) and growth of 1
    cum = (1 + df[["strat", "bench"]]).cumprod()
    table_1.loc['Maximum drawdown'] = (cum / cum.cummax() - 1).min().values
    table_1.loc['Growth of 1'] = cum.iloc[-1].values
    return table_1


# ======================================================================
# APP ONLY
# ======================================================================
def tilt_weights(target_w, defensive, share):
    """Set the combined weight of the defensive assets to `share`, keeping the mix within
    each group (defensive / equities) as in target_w. At the original share the original
    weights are returned unchanged, so the default app run equals the notebook exactly."""
    w = pd.Series(target_w, dtype=float)
    is_def = w.index.isin(defensive)
    if np.isclose(w[is_def].sum(), share):
        return dict(target_w)
    w[is_def] = w[is_def] / w[is_def].sum() * share
    w[~is_def] = w[~is_def] / w[~is_def].sum() * (1 - share)
    return w.to_dict()


def drawdown(values):
    """Fall from the highest value so far (0 = at a new high)."""
    return values / values.cummax() - 1
