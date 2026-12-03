"""Settings: a copy of the notebook's parameters cell (CF_strategy.ipynb, section 2).

Copied 26 Nov 2026. Re-copy at the 3 Dec freeze if anything in section 2 changes.
With these values the app reproduces the notebook (checked in notebook section 9).
"""

STRATEGY_NAME = "Retirement Starts Today"

# ---------------------------------------------------------------- notebook section 2
# --- Period analysed and data frequency
START    = '2010-09-01'   # start: first month in which all five assets exist (VOO launched Sep 2010)
END      = '2026-11-01'   # end: data stops the month before this date -> last month is Oct 2026
INTERVAL = '1mo'          # monthly data

# --- Portfolios: target weights
W_STRAT = {'VOO': 0.30, 'MSFT': 0.15, 'BRK-B': 0.15, 'IEF': 0.30, 'GLD': 0.10}   # strategy
W_BENCH = {'SPY': 0.60, 'IEF': 0.40}                                             # comparison portfolio: 60% stocks, 40% bonds

# --- Rebalancing rule
REBAL_MONTH = 12          # once a year, at the end of December, trade back to the target weights

# --- Transaction costs (share of each amount traded)
COSTS = {'base': 0.005,      # 0.50%: typical retail cost before commissions were removed in 2019
         'today': 0.00025,   # 0.025%: typical retail cost today (Schwarz et al., 2025)
         'zero': 0.0}        # no costs, for comparison
BASE_COST = COSTS['base']    # main scenario used in the results

# --- Investment
INITIAL_INVESTMENT = 10_000   # USD 10,000 invested once; no further deposits; dividends reinvested

# --- Risk-free rate
RF_SERIES = 'TB3MS'           # 3-month US Treasury bill rate (FRED, % per year)
RF_URL = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={RF_SERIES}'

# --- All tickers to download (IEF only once, it's in both portfolios)
TICKERS = list(W_STRAT) + [t for t in W_BENCH if t not in W_STRAT]

ANN_FACTOR = 12               # monthly data

# ---------------------------------------------------------------- app only
BENCHMARK_LABEL = "60/40 portfolio (SPY 60%, IEF 40%)"

# Assets the "defensive share" slider moves together; the rest are equities.
DEFENSIVE = ['IEF', 'GLD']

# Rebalancing choices: label shown -> `rebal` argument of backtest()
REBAL_OPTIONS = {'Yearly': 'annual',
                 'Monthly': 'monthly',
                 'Never': 'none'}
REBAL_DEFAULT = 'Yearly'

# Cost choices: label shown -> key in COSTS
COST_OPTIONS = {'0.50%': 'base',
                '0.025%': 'today',
                'None': 'zero'}
COST_DEFAULT = '0.50%'

ASSET_NAMES = {'VOO': 'Vanguard S&P 500 ETF', 'MSFT': 'Microsoft', 'BRK-B': 'Berkshire Hathaway (B)',
               'IEF': 'iShares 7–10 Year US Treasury Bond ETF', 'GLD': 'SPDR Gold Shares',
               'SPY': 'SPDR S&P 500 ETF'}

APP_URL = "https://group-cf-strategy.streamlit.app/?embed=true"   # embed view: without Streamlit's toolbar
SAVED_DATA_DATE = "3 December 2026"   # data/: used only if the download fails
REPO_URL = "https://github.com/group-cf/cf-strategy-app"
