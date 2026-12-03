"""Group CF: Retirement Starts Today, strategy explorer (Streamlit).

UI only. Every number comes from strategy.py (the notebook's code) with the settings in
defaults.py (the notebook's parameters cell).
Run locally:  streamlit run app.py
"""

from __future__ import annotations

import datetime as dt
import time
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import defaults as D
from strategy import backtest, drawdown, get_data, perf_stats, tilt_weights

st.set_page_config(page_title=f"Group CF · {D.STRATEGY_NAME}", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")

# Colours (docs/design.md): Nova blue = strategy, Nova red = benchmark, grey = reference.
# Both sets pass the colour-blind separation checks in this order.
C_STRAT, C_BENCH, C_REF = "#005BAA", "#ED1B34", "#8a8984"
ASSET_COLORS = ["#005BAA", "#ED1B34", "#008300", "#6250d6", "#c98500"]
INK, INK_2, GRID = "#1b1b1b", "#4b4b4b", "#ececec"

# Nova SBE details the theme file can't set: red bar under the title, notes, footer band.
st.markdown("""
<style>
h1::after { content: ""; display: block; width: 60px; height: 8px;
            background: #ED1B34; margin-top: 14px; }
.cf-kicker { font: 600 12px/1.3 Inter, sans-serif; letter-spacing: .12em;
             text-transform: uppercase; color: #4b4b4b; margin: 0 0 -6px; }
.cf-lead { font-size: 17px; color: #4b4b4b; max-width: 760px; margin: 4px 0 18px; }
[data-testid="stMainBlockContainer"] { max-width: 1180px; }
.cf-bar-title { margin: 0 0 4px; color: #1b1b1b; }
.cf-note { border-left: 4px solid #1b1b1b; background: #f2f2f2; color: #1b1b1b;
           padding: 10px 14px; font-size: 14px; margin: 0 0 18px; }
.cf-note.changed { border-left-color: #ED1B34; }
.cf-footer { background: #1b1b1b; color: #ffffff; padding: 26px 30px; margin-top: 48px;
             font-size: 13px; line-height: 1.7; }
.cf-footer a { color: #ffffff; text-decoration: underline; }
.cf-footer .muted { color: #a6a6a6; }
.cf-footer strong { font-family: "Playfair Display", serif; font-size: 18px; }
/* Key figures: equal boxes by default. A box grows only as far as its own number or label needs
   (the others share what is left), and boxes move to a new row when they no longer fit. */
[data-testid="stMetricValue"] > div, [data-testid="stMetricLabel"] > div,
[data-testid="stMetricLabel"] p { overflow: visible; text-overflow: clip; }
.st-key-kpis [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
.st-key-kpis [data-testid="stColumn"] { flex: 1 1 0 !important; width: auto !important;
                                        min-width: max-content !important; }
/* Narrow windows (half a laptop screen, tablets): control bar in 2 columns, smaller figures. */
@media (max-width: 1200px) {
  .st-key-controls [data-testid="stHorizontalBlock"] { flex-wrap: wrap; row-gap: 12px; }
  [data-testid="stMetricValue"] { font-size: 1.9rem; }
}
@media (min-width: 641px) and (max-width: 1200px) {
  .st-key-controls [data-testid="stColumn"] { flex: 1 1 calc(50% - 1rem) !important;
                                              min-width: calc(50% - 1rem) !important; }
}
@media (min-width: 641px) and (max-width: 1060px) {   /* key figures in rows of 3 + 2 */
  .st-key-kpis [data-testid="stColumn"] { flex-basis: calc(33% - 1rem) !important; }
}
@media (max-width: 640px) {   /* phones: one control per row, the value on its own row */
  .st-key-kpis [data-testid="stColumn"]:first-child { flex-basis: 100% !important; }
  .st-key-controls [data-testid="stColumn"] { flex: 1 1 100% !important;
                                              min-width: 100% !important; }
}
</style>
""", unsafe_allow_html=True)
REF = "Our strategy (default settings)"

# Row names of Table 1 (notebook section 6) -> labels shown in the app
LABELS = {"Return": "Annualised return", "Volatility": "Annualised volatility",
          "Sharpe": "Sharpe ratio", "Alpha": "Alpha (annualised)", "Beta": "Beta",
          "Tracking error": "Tracking error", "Information ratio": "Information ratio",
          "Maximum drawdown": "Maximum drawdown", "Growth of 1": "Growth of 1"}
PCT_ROWS = {"Return", "Volatility", "Alpha", "Tracking error", "Maximum drawdown"}
DEFAULT_SHARE = round(sum(D.W_STRAT[t] for t in D.DEFENSIVE) * 100)   # 40 (%)


# ---------------------------------------------------------------- data
@st.cache_data(ttl=dt.timedelta(hours=12), show_spinner="Downloading prices and the T-bill rate…")
def load():
    """Download the data; if Yahoo Finance or FRED keeps refusing, use the copy saved in data/."""
    for attempt in range(3):
        try:
            return *get_data(D.TICKERS, D.START, D.END, D.INTERVAL, D.RF_SERIES, D.RF_URL), None
        except Exception as e:  # outages or rate limits
            print(f"Data download failed (attempt {attempt + 1} of 3): {e}")
            if attempt < 2:
                time.sleep(4)
    folder = Path(__file__).parent / "data"
    saved_prices = pd.read_csv(folder / "prices.csv", index_col=0, parse_dates=True)
    saved_rf = pd.read_csv(folder / "rf.csv", index_col=0, parse_dates=True)["rf"]
    return saved_prices, saved_prices.pct_change().iloc[1:], saved_rf, D.SAVED_DATA_DATE


prices, rets, rf, saved_on = load()
if saved_on:
    st.caption(f"Yahoo Finance or FRED is not responding, so the app is using data saved on {saved_on}.")

start_month = prices.index[0]          # portfolio bought at the end of this month


# ---------------------------------------------------------------- settings
def reset():
    st.session_state.rebal = D.REBAL_DEFAULT
    st.session_state.share = DEFAULT_SHARE
    st.session_state.cost = D.COST_DEFAULT
    st.session_state.invest = D.INITIAL_INVESTMENT


def keep_selected(key: str, default: str):
    """Segmented controls can be clicked off; fall back to our strategy's value."""
    if st.session_state.get(key) is None:
        st.session_state[key] = default


if "rebal" not in st.session_state:
    reset()

# Widgets update st.session_state before each rerun, so the results can be computed
# here and the controls drawn further down, under the headline.
rebal = D.REBAL_OPTIONS[st.session_state.rebal]
cost = D.COSTS[D.COST_OPTIONS[st.session_state.cost]]
share = st.session_state.share / 100
invest = float(st.session_state.invest)
weights = tilt_weights(D.W_STRAT, D.DEFENSIVE, share)

is_default = (st.session_state.rebal == D.REBAL_DEFAULT and st.session_state.share == DEFAULT_SHARE
              and st.session_state.cost == D.COST_DEFAULT)


# ---------------------------------------------------------------- calculations
@st.cache_data(show_spinner=False)
def run(target_w: tuple, rebal: str, cost: float, invest: float):
    out, before, _ = backtest(rets, dict(target_w), D.REBAL_MONTH, cost, invest, rebal=rebal)
    return out, before


def with_start(values: pd.Series, invest: float) -> pd.Series:
    """Add the starting value at the purchase month (Sep 2010), as the notebook does."""
    return pd.concat([pd.Series([invest], index=[start_month]), values])


strat, strat_w = run(tuple(weights.items()), rebal, cost, invest)
bench, _ = run(tuple(D.W_BENCH.items()), "annual", cost, invest)          # benchmark: our rule, same cost
ref, _ = run(tuple(D.W_STRAT.items()), "annual", D.BASE_COST, invest)    # notebook settings
table = perf_stats(strat["net"], bench["net"], rf)
ref_bench, _ = run(tuple(D.W_BENCH.items()), "annual", D.BASE_COST, invest)
ref_table = perf_stats(ref["net"], ref_bench["net"], rf)


# ---------------------------------------------------------------- header
st.markdown('<p class="cf-kicker">Investor prospectus · Group CF · 2270 Financial Modeling</p>',
            unsafe_allow_html=True)
st.title(D.STRATEGY_NAME, anchor=False)
end_s, end_b = strat["value"].iloc[-1], bench["value"].iloc[-1]
gap = end_s - end_b
st.markdown(
    f'<p class="cf-lead">USD {invest:,.0f} invested in {start_month:%B %Y} would have grown to '
    f'<b>${end_s:,.0f}</b> by {rets.index[-1]:%B %Y}, '
    f'${abs(gap):,.0f} {"more" if gap >= 0 else "less"} than a {D.BENCHMARK_LABEL}. '
    'Change the assumptions below to see how the result depends on them.</p>',
    unsafe_allow_html=True)


# ---------------------------------------------------------------- control bar
with st.container(border=True, key="controls"):
    st.markdown('<p class="cf-kicker cf-bar-title">Try different assumptions</p>',
                unsafe_allow_html=True)
    c = st.columns([1.3, 1.3, 1.3, 1.0], gap="medium")
    c[0].segmented_control(
        "Rebalancing", list(D.REBAL_OPTIONS), key="rebal", selection_mode="single",
        on_change=keep_selected, args=("rebal", D.REBAL_DEFAULT),
        help="Rebalancing sells what has grown and buys what has fallen, back to the target "
             "weights. Ours: once a year, in December.")
    c[1].slider("Defensive share: bonds + gold", 0, 100, step=5, key="share", format="%d%%",
                help="Weight of IEF (bonds) and GLD (gold). The rest goes to equities (VOO, MSFT, "
                     "BRK-B); the mix inside each group stays as in our strategy. Ours: 40%.")
    c[1].caption(" · ".join(f"{t} {w:.0%}" for t, w in weights.items()))
    c[2].segmented_control(
        "Trading costs", list(D.COST_OPTIONS), key="cost", selection_mode="single",
        on_change=keep_selected, args=("cost", D.COST_DEFAULT),
        help="Charged on the amount traded at each rebalancing, for both portfolios. "
             "Ours: 0.50%, a typical retail cost before 2019.")
    c[3].number_input("Amount invested (USD)", min_value=1_000, max_value=1_000_000,
                      step=1_000, key="invest", help="Invested once, in September 2010.")
    c[3].button("↺ Reset", on_click=reset, use_container_width=True)

if is_default:
    st.markdown('<div class="cf-note">✓ Our strategy\'s settings: these numbers match the '
                'backtest in our notebook and prospectus.</div>', unsafe_allow_html=True)
else:
    changed = []
    if st.session_state.rebal != D.REBAL_DEFAULT:
        changed.append(f"rebalancing {st.session_state.rebal.lower()}")
    if st.session_state.share != DEFAULT_SHARE:
        changed.append(f"defensive share {st.session_state.share}% (ours: {DEFAULT_SHARE}%)")
    if st.session_state.cost != D.COST_DEFAULT:
        changed.append("no trading costs" if cost == 0 else f"trading costs {st.session_state.cost}")
    st.markdown('<div class="cf-note changed">Changed from our strategy: ' + "; ".join(changed)
                + ". The dashed grey line shows our strategy for comparison.</div>",
                unsafe_allow_html=True)

s, b = table["Strategy"], table["Benchmark"]
st.caption("Our strategy. Small figures: difference from the 60/40 benchmark.")
with st.container(key="kpis"):
    k = st.columns(5)
k[0].metric(f"Value in {rets.index[-1]:%b %Y}", f"${end_s:,.0f}",
            f"{gap:+,.0f}", border=True)
k[1].metric("Annualised return", f"{s['Return']:.2%}",
            f"{s['Return'] - b['Return']:+.2%}",
            border=True)
k[2].metric("Volatility", f"{s['Volatility']:.2%}",
            f"{s['Volatility'] - b['Volatility']:+.2%}",
            delta_color="inverse", border=True)
k[3].metric("Sharpe ratio", f"{s['Sharpe']:.2f}",
            f"{s['Sharpe'] - b['Sharpe']:+.2f}", border=True)
k[4].metric("Maximum drawdown", f"{s['Maximum drawdown']:.1%}",
            f"{s['Maximum drawdown'] - b['Maximum drawdown']:+.1%}", border=True)


# ---------------------------------------------------------------- charts
def long(series: dict[str, pd.Series]) -> pd.DataFrame:
    df = pd.concat(series, axis=1)
    df.index.name = "Date"
    return df.reset_index().melt("Date", var_name="Series", value_name="Value")


def line_chart(series: dict[str, pd.Series], colors: dict[str, str], y_title: str,
               y_format: str, dashed: tuple = (), height: int = 420,
               zero: bool = True) -> alt.Chart:
    """Lines with a crosshair tooltip. Colour follows the series name, never its position."""
    order = list(series)
    df = long(series)
    color = alt.Color("Series:N", sort=order,
                      scale=alt.Scale(domain=order, range=[colors[o] for o in order]),
                      legend=alt.Legend(orient="top", title=None, labelLimit=0))
    dash = alt.StrokeDash("Series:N", sort=order, legend=None,
                          scale=alt.Scale(domain=order,
                                          range=[[5, 4] if o in dashed else [1, 0] for o in order]))
    base = alt.Chart(df).encode(
        x=alt.X("Date:T", title=None),
        y=alt.Y("Value:Q", title=y_title, axis=alt.Axis(format=y_format),
                scale=alt.Scale(zero=zero)),
        color=color)
    hover = alt.selection_point(fields=["Date"], nearest=True, on="pointerover",
                                empty=False, clear="pointerout")
    wide = df.pivot(index="Date", columns="Series", values="Value").reset_index()
    rule = alt.Chart(wide).mark_rule(color=C_REF).encode(
        x="Date:T",
        opacity=alt.condition(hover, alt.value(0.6), alt.value(0)),
        tooltip=[alt.Tooltip("Date:T", format="%b %Y")]
                + [alt.Tooltip(field=c, type="quantitative", format=y_format) for c in order],
    ).add_params(hover)
    lines = base.mark_line(strokeWidth=2).encode(strokeDash=dash)
    points = base.mark_point(size=60, filled=True).encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0))).transform_filter(hover)
    return ((lines + rule + points).properties(height=height)
            .configure(font="Inter")
            .configure_axis(labelColor=INK_2, titleColor=INK_2, labelFontSize=12,
                            titleFontSize=12, titleFontWeight=500, titlePadding=14, gridColor=GRID,
                            domainColor="#dddddd", tickColor="#dddddd")
            .configure_legend(labelColor=INK, labelFontSize=13, symbolStrokeWidth=3)
            .configure_view(strokeWidth=0))


values = {"Strategy": with_start(strat["value"], invest),
          "Benchmark": with_start(bench["value"], invest)}
if not is_default:
    values[REF] = with_start(ref["value"], invest)
colors = {"Strategy": C_STRAT, "Benchmark": C_BENCH, REF: C_REF}

tab_perf, tab_table, tab_dd, tab_w, tab_about = st.tabs(
    ["Performance", "All measures", "Drawdowns", "Holdings over time", "About the strategy"])

with tab_perf:
    st.subheader(f"Value of USD {invest:,.0f} invested in {start_month:%b %Y}")
    st.altair_chart(line_chart(values, colors, "Portfolio value (USD)", "$,.0f", dashed=(REF,),
                               zero=False),
                    use_container_width=True, theme=None)
    st.caption("Both portfolios start with the same amount and reinvest all dividends. Values are "
               "after trading costs. Each month's return uses the weights held at the end of the "
               "previous month, so no future information is used. Dividing by the amount invested "
               "gives the growth-of-1 chart in our prospectus.")

with tab_table:
    st.subheader("Performance measures")
    show = table.copy()
    if not is_default:
        show[REF] = ref_table["Strategy"]
    fmt = show.astype(object)
    for row in show.index:
        f = "{:.2%}" if row in PCT_ROWS else "{:.2f}"
        fmt.loc[row] = ["–" if pd.isna(v) else f.format(v) for v in show.loc[row]]
    fmt.index = [LABELS[r] for r in fmt.index]
    st.dataframe(fmt, use_container_width=True)
    st.caption(f"Monthly returns after trading costs, {rets.index[0]:%b %Y} to {rets.index[-1]:%b %Y}. "
               "Annualised with a factor of 12, arithmetic means. Risk-free rate: 3-month US "
               "Treasury bill (FRED, TB3MS), the rate known at the start of each month. Alpha and "
               "beta from a regression of the strategy's excess returns on the benchmark's; alpha "
               "annualised, beta not. Information ratio = annualised active return / tracking error. "
               "The first seven rows are Table 1 of our notebook and prospectus; for the benchmark, "
               "alpha is 0, beta 1 and tracking error 0 by definition.")
    st.download_button("Download table (CSV)", show.rename(index=LABELS).to_csv().encode(),
                       file_name="cf_performance.csv", mime="text/csv")

with tab_dd:
    st.subheader("How far each portfolio fell below its previous high")
    dd = {k: drawdown(v) for k, v in values.items() if k != REF}
    st.altair_chart(line_chart(dd, colors, "Drawdown", ".0%"), use_container_width=True,
                    theme=None)
    st.caption("0% means the portfolio is at a new high. The deepest point is the worst loss an "
               "investor who bought at the previous peak would have seen.")

with tab_w:
    st.subheader("Strategy weights at each month-end")
    w_series = {t: strat_w[t] for t in weights}
    st.altair_chart(line_chart(w_series, dict(zip(weights, ASSET_COLORS)), "Weight", ".0%"),
                    use_container_width=True, theme=None)
    st.caption("Weights drift as prices move and return to target at each rebalancing. "
               "With no rebalancing, the best-performing assets take over the portfolio.")

with tab_about:
    # Wording follows the prospectus, sections 1–3 (version of 27 Nov 2026).
    st.subheader("Who this is for")
    st.markdown(
        "Young professionals aged 21 to 25, living and working in the United States, who have "
        "recently graduated and are making their **first investment in the US market**. A typical "
        "client invests **USD 10,000** once.\n\n"
        "- **Goal:** long-term capital growth to build retirement savings. No withdrawals before "
        "retirement, so all returns are reinvested.\n"
        "- **Horizon:** about **40 years**, retiring at around 65.\n"
        "- **Attitude to risk:** moderately above average. Young, with a growing income and a long "
        "horizon, they can bear temporary losses. As first-time investors they prefer a simple, "
        "mostly diversified portfolio, want to limit large falls so they stay invested, and have "
        "little time to follow markets.")

    st.subheader("What we hold and why")
    roles = {"VOO": "Long-term growth at low cost: about 500 large US companies in one fund",
             "MSFT": "Extra growth from an established technology company",
             "BRK-B": "Growth from a conglomerate, less tied to a single sector than MSFT",
             "IEF": "Reduce losses and volatility: US government bonds tend to fall less "
                    "than stocks in recessions",
             "GLD": "Protection when stocks and bonds struggle, and against inflation"}
    st.markdown("| Asset | Ticker | Weight | Role |\n|---|---|---|---|\n"
                + "\n".join(f"| {D.ASSET_NAMES[t]} | {t} | {w:.0%} | {roles[t]} |"
                            for t, w in D.W_STRAT.items()))
    st.markdown(
        "In total 60% is in stocks, 30% in bonds and 10% in gold. The core (70%) is VOO, IEF and "
        "GLD for broad, stable exposure; MSFT and BRK-B (15% each) add growth, and no single "
        "company is worth more than 15%. The weights follow the client's profile and were not "
        "optimised.")

    st.subheader("How the portfolio is managed")
    st.markdown(
        "On the last trading day of each December, the portfolio sells a little of what grew and "
        "buys a little of what lagged, back to the target weights. Once a year keeps it simple and "
        "costs low. The benchmark (60% SPY, 40% IEF) is rebalanced on the same day, so any "
        "difference in results comes from the choice of assets. Each rebalancing is charged 0.50% "
        "of the amount traded (typical before US brokers removed commissions in 2019); 0.025% "
        "reflects retail costs today.")

    st.subheader("Data and method")
    st.markdown(
        f"Monthly prices adjusted for dividends and splits from Yahoo Finance (`yfinance`), "
        f"{start_month:%b %Y} to {prices.index[-1]:%b %Y}, all in US dollars. Risk-free rate: "
        "3-month US Treasury bill (TB3MS) from FRED. Each month's return uses the weights held at "
        "the end of the previous month, so no decision uses information that was not yet known. "
        "The calculations are the same code as in our notebook.")

# ---------------------------------------------------------------- footer
st.markdown(f"""
<div class="cf-footer">
  <strong>{D.STRATEGY_NAME}</strong><br>
  Group CF · 2270 Financial Modeling · Nova School of Business and Economics, 2026<br>
  Data: Yahoo Finance (yfinance) and FRED (TB3MS). Same calculations as our
  notebook. <a href="{D.REPO_URL}">Source code on GitHub</a><br>
  <span class="muted">Student project, not an official Nova SBE page and not investment advice.
  Past performance is not a reliable indicator of future results.</span>
</div>
""", unsafe_allow_html=True)
