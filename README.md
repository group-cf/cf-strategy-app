# Group CF: Retirement Starts Today, strategy explorer

Interactive companion to Group CF's investment strategy prospectus.
Change how often the portfolio is rebalanced, how much goes into bonds and gold, the trading costs and the amount invested, and compare the strategy (VOO, MSFT, BRK-B, IEF, GLD) with a 60/40 portfolio (SPY, IEF).

- **Live app:** <https://group-cf-strategy.streamlit.app/?embed=true>

With its default settings the app reproduces the results table in the prospectus and notebook.

## Files

| File | What it is |
|---|---|
| `app.py` | Streamlit interface only, with no finance logic |
| `strategy.py` | `get_data` (notebook 4.1 + 4.3), `backtest` (5.1) and `perf_stats` (6, Table 1), the notebook's code wrapped in functions |
| `defaults.py` | Copy of the notebook's parameters cell: tickers, weights, dates, costs |
| `data/` | Copy of the prices and T-bill rate saved on 3 Dec 2026, used only if the download fails |
| `requirements.txt` | Pinned package versions |
| `.github/workflows/keep-awake.yml` | Scheduled job that keeps the deployed app awake |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Data and assumptions

Monthly prices adjusted for dividends and splits from Yahoo Finance (`yfinance` 0.2.66, the same version as the notebook), Sep 2010 to Oct 2026.
Risk-free rate: 3-month US T-bill (`TB3MS`) from FRED's public CSV link. No API keys.
Each month's return uses the weights held at the end of the previous month (no look-ahead). Trading costs are charged on the amount traded at each rebalancing.
Educational project; not investment advice.
