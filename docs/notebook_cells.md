# E's notebook cells (paste into CF_strategy.ipynb)

## Section 0: How to run (markdown cell)

```markdown
## How to run
1. Open in Google Colab and choose **Runtime → Run all**. A fresh session takes about _N_ minutes. <!-- TODO: time it on 3 Dec -->
2. No API keys and no data files. Prices are downloaded from Yahoo Finance with `yfinance`; the
   risk-free rate is the 3-month T-bill (`TB3MS`), read from FRED's public CSV link. All dates are
   set in the parameters cell (section 2).
3. The package versions used are printed in section 1. The app pins the same `yfinance` version.

**Interactive app:** <https://group-cf-strategy.streamlit.app/?embed=true>
**Source code:** <https://github.com/group-cf/cf-strategy-app>

The app uses this notebook's `backtest()` and parameters. Section 9 checks that, with our
strategy's settings, it reproduces this notebook's results exactly.
```

## Section 9: App consistency check (code cell)

Runs after sections 5 and 6 (it uses `rets`, `rf`, `bt` and `table_1`).

```python
# ======================================================================
# 9. APP CONSISTENCY CHECK
# ======================================================================
# Download the app's code from GitHub and run it with our parameters. With the same
# inputs it must give exactly the same results as this notebook.
import subprocess, sys, importlib
APP_REPO = "https://github.com/group-cf/cf-strategy-app"
subprocess.run(["rm", "-rf", "/content/cf-strategy-app"])
subprocess.run(["git", "clone", "-q", APP_REPO, "/content/cf-strategy-app"], check=True)
sys.path.insert(0, "/content/cf-strategy-app")
import strategy as app_s, defaults as app_d
importlib.reload(app_s); importlib.reload(app_d)

# (a) Same parameters as section 2
for name in ["START", "END", "INTERVAL", "W_STRAT", "W_BENCH", "REBAL_MONTH", "COSTS",
             "BASE_COST", "INITIAL_INVESTMENT", "RF_SERIES"]:
    assert getattr(app_d, name) == globals()[name], f"App parameter {name} differs from section 2"

# (b) Same monthly returns as section 5, using the notebook's data (rets, rf)
app_strat = app_s.backtest(rets, app_d.W_STRAT, app_d.REBAL_MONTH, app_d.BASE_COST)[0]
app_bench = app_s.backtest(rets, app_d.W_BENCH, app_d.REBAL_MONTH, app_d.BASE_COST)[0]
assert np.allclose(app_strat["net"], bt["strat_net"], atol=1e-12), "Strategy returns differ"
assert np.allclose(app_bench["net"], bt["bench_net"], atol=1e-12), "Benchmark returns differ"

# (c) Same data when the app downloads it itself
app_prices, app_rets, app_rf = app_s.get_data(app_d.TICKERS, app_d.START, app_d.END,
                                              app_d.INTERVAL, app_d.RF_SERIES, app_d.RF_URL)
assert np.allclose(app_rets, rets, atol=1e-12) and np.allclose(app_rf, rf, atol=1e-12), "App data differ"

# (d) Same Table 1 as section 6 (the notebook shows some rows x100, the app keeps decimals)
app_table = app_s.perf_stats(app_strat["net"], app_bench["net"], rf)
scale = pd.Series(1.0, index=table_1.index)
scale[["Return", "Volatility", "Alpha", "Tracking error"]] = 100
assert np.allclose(app_table.loc[table_1.index].mul(scale, axis=0), table_1,
                   atol=1e-10, equal_nan=True), "Table 1 differs"

print(f"✅ App reproduces notebook: parameters, data, monthly returns and Table 1 identical "
      f"(USD {INITIAL_INVESTMENT:,} → {app_strat['value'].iloc[-1] * INITIAL_INVESTMENT:,.0f}).")
```
