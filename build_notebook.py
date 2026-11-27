"""Build FM_backtest.ipynb with core.py copied verbatim into it.

The notebook must run on its own in a fresh Colab session (no extra files), while the
Streamlit app imports core.py. Generating the notebook from core.py keeps the two
identical. Run:  python build_notebook.py
"""
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).parent
core_src = (HERE / "core.py").read_text(encoding="utf-8")

APP_URL = "https://goldminers.streamlit.app/"   # private: graders are invited by email
REPO_URL = "https://github.com/Matos3001/2270-FM-2627T2-GroupBA"   # private: graders get access with the submission

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("""# Gold Miners & Treasuries: Strategy Backtest
**2270 Financial Modeling: Group Assignment**

Moodle group: *<group name>* · Members: *<names>*

**Strategy.** Each quarter-end, hold the **10 largest gold and silver miners (GDX-style universe) headquartered in
developed markets** (equal weight, 40% of capital in total) and an **iShares 7-10 Year Treasury ETF (IEF)** for the
other 60%. Rebalanced quarterly. Net of trading costs and a 0.15% all-in fee (institutional share class). Sample
**February 2000 to October 2026**, monthly returns in USD.

This notebook reproduces every number, table and figure in the prospectus. It runs top to bottom in a fresh
Google Colab session: *Runtime → Run all*. Data: a **Morningstar Direct export** of monthly returns and market caps
(every gold and silver miner since 2000, including delisted ones), kept in the project's **private** GitHub
repository and downloaded at run time; the T-bill rate and an API-only replication (Section 10) come from Yahoo
Finance (`yfinance`) and the SEC EDGAR API.

Interactive app: """ + APP_URL + """ · Source code: """ + REPO_URL),

    md("""## 1. Setup
**Access to the data (private repository).** The Morningstar licence allows the data to be shared with a small
group only, so the repository is private. Before *Run all*, add the read-only token provided with the submission
as a Colab secret: key icon in the left sidebar → *Add new secret* → name `GITHUB_TOKEN`, value = the token →
enable *Notebook access*. The token is never written into the notebook and is revoked after grading."""),
    code("""%pip install -q -U "yfinance>=1.0"
import os
if not os.environ.get("GITHUB_TOKEN"):
    try:
        from google.colab import userdata          # Colab secret, see above
        os.environ["GITHUB_TOKEN"] = userdata.get("GITHUB_TOKEN")
    except Exception:
        pass                                        # running locally: the data file is read from disk"""),

    md("""## 2. Strategy and data code
The cell below is identical to `core.py` in the GitHub repository, which the Streamlit app imports, so the app
and this notebook always compute the same numbers. It contains the universe, data download, point-in-time
market-cap ranking, backtest and performance measures. The sample dates are set in `START` and `END`."""),
    code(core_src),
    md("""**Figure and table style.** One style for every figure, matching the app: each series keeps the same colour
(`SERIES` in the code above), titles state the finding with numbers computed from the results, and figures and
tables are numbered so the prospectus can cite them."""),
    code("""import matplotlib as mpl
import matplotlib.pyplot as plt
from cycler import cycler
mpl.rcParams.update(MPL_RC)
mpl.rcParams["axes.prop_cycle"] = cycler(color=[SERIES[n][0] for n in SERIES_ORDER])
SOURCE = ("Source: Morningstar Direct, Yahoo Finance; group calculations. Simulated, net of fees and trading costs; "
          "USD, monthly.")
_fig_n, _tab_n = [0], [0]


def sstyle(name):
    light, _, dash, width, short = SERIES.get(name, OTHER_SERIES)
    ls = {"solid": "-", "dash": "--", "dot": ":", "longdash": (0, (8, 3)), "dashdot": "-."}[dash]
    return dict(color=light, lw=width, ls=ls, label=short or name)


def titled(fig, finding, subtitle=None, ax=None, source=SOURCE):
    \"\"\"'Figure n. <finding>' as the title, the measure and period as a subtitle, the source underneath.\"\"\"
    _fig_n[0] += 1
    fig.suptitle(f"Figure {_fig_n[0]}. {finding}", x=0.01, ha="left")
    if subtitle:
        (ax or fig.axes[0]).set_title(subtitle)
    fig.supxlabel(source, x=0.01, ha="left", fontsize=7.5, color="#6F6D66")


def end_labels(ax, frame, min_gap_frac=0.035, log=False):
    \"\"\"Short labels at the right end of each line, pushed apart so they do not overlap.\"\"\"
    last = frame.ffill().iloc[-1].sort_values()
    lo, hi = ax.get_ylim()
    f = np.log if log else (lambda v: v)
    gap, prev, pos = (f(hi) - f(lo)) * min_gap_frac, -np.inf, {}
    for nme, v in last.items():
        y = max(f(v), prev + gap); pos[nme] = y; prev = y
    for nme, y in pos.items():
        ax.annotate(sstyle(nme)["label"], xy=(frame.index[-1], np.exp(y) if log else y), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color="#1B1B19",
                    fontweight="semibold" if nme == "Strategy" else "normal", annotation_clip=False)


def table(df, fmt, caption, bold="Strategy"):
    \"\"\"A styled table numbered 'Table n.'.\"\"\"
    _tab_n[0] += 1
    sty = (df.style.format(fmt, na_rep="–").set_caption(f"Table {_tab_n[0]}. {caption}")
           .set_table_styles([{"selector": "caption", "props": "caption-side:top;text-align:left;font-weight:600;"
                                                               "font-size:12px;padding:0 0 6px 0"},
                              {"selector": "td", "props": "text-align:right;font-variant-numeric:tabular-nums"}]))
    if bold in df.index:
        sty = sty.apply(lambda r: ["font-weight:600" if r.name == bold else ""] * len(r), axis=1)
    return sty"""),

    md("""## 3. Data
| Item | Choice |
|---|---|
| Source | Morningstar Direct export (`MORNINGSTAR_FILES`): monthly total returns and month-end market caps, USD |
| Universe | Every stock Morningstar classes as a gold or silver miner (plus listed gold/silver names from "Other Precious Metals & Mining"), **active and delisted**, any country: about 1,500 companies |
| Sample | First decision 31 Jan 2000; monthly returns Feb 2000 to Oct 2026 |
| Market cap | Company market cap at each month-end as published by Morningstar (point in time) |
| Benchmarks | iShares/SPDR/VanEck ETFs from their launch; before launch a stand-in (Section 10) |
| Risk-free rate | 3-month T-bill index from the export when present, else the 13-week T-bill yield (`^IRX`, Yahoo Finance) at the end of month *t*, ÷12, applied to month *t+1* (printed below) |

**Survivorship bias: much reduced, not zero.** Delisted and acquired miners are in the data (Placer Dome,
Homestake, Goldcorp, Randgold, Yamana, Newcrest, Kirkland Lake, ...), so each quarter's top 10 is chosen from the
companies that existed at that time, not from today's survivors. The candidate list is built from the data; the only
hand-made inputs are listed in the core code with their reasons (royalty companies, HQ corrections, duplicate share
lines, database errors; Section 10 prints them).
* **Acquisitions:** a company counts as trading only in months with a real return (Morningstar often keeps a market
  cap, or a frozen 0% return, after a takeover). A holding with no return until the next rebalance earns the T-bill
  rate (its value treated as cash).
* **Polyus** (Russia) is written down to zero in February 2022, when foreign investors lost access.
* **Gaps in 2000-03:** some large miners of that time are missing or incomplete in the export (Normandy Mining, TVX
  Gold, the pre-2002 Franco-Nevada Mining Corp, Sons of Gwalia; Kinross has market caps only from Dec-2003), so the
  earliest years are not fully free of survivorship bias; small companies' market caps in 2000-01 are less reliable."""),
    code("""data = load_data(START, END, source=DATA_SOURCE, morningstar_files=MORNINGSTAR_FILES)
uni = data["universe"]
mcap = data["mcap"]
print(f"Data source: {data['source']}; candidate miners: {mcap.notna().any().sum()}")
print(f"Sample: {START} to {END}")
for k, v in data.get("notes", {}).items():
    print(f"Note ({k}): {v}")
# Miners that were ever among the 15 largest developed-HQ candidates at a quarter-end
q = mcap[mcap.index.month.isin([3, 6, 9, 12])]
dev = [c for c in q.columns if uni.loc[c, "developed"] or c in DEVELOPED_FROM]
qd = q[dev].copy()
for t, d in DEVELOPED_FROM.items():
    if t in qd:
        qd.loc[qd.index < d, t] = np.nan
rank = qd.rank(axis=1, ascending=False)
top15 = rank.columns[(rank <= 15).any()]
coverage = pd.DataFrame({
    "Name": uni.loc[top15, "name"], "HQ": uni.loc[top15, "country"], "Metal": uni.loc[top15, "metal"],
    "Royalty": uni.loc[top15, "royalty"],
    "In top 15 from": [qd[t][rank[t] <= 15].index.min().strftime("%Y-%m") for t in top15],
    "to": [qd[t][rank[t] <= 15].index.max().strftime("%Y-%m") for t in top15],
    "Max mcap ($bn)": (mcap[top15].max() / 1e9).round(1),
}).sort_values("In top 15 from")
print(f"{len(coverage)} miners were among the 15 largest developed-HQ candidates at some quarter-end:")
coverage"""),

    md("## 4. Backtest (default settings)"),
    md("""**Trading costs.** Each rebalance pays, on the amount traded in each asset, an institutional all-in cost
(commission, half-spread and market impact): **5 bps** for US-listed shares, **15 bps** for non-US shares
(local-market access and FX conversion) and **1 bp** for the Treasury ETF (`COSTS_BPS`).

**Fees.** As an investment fund, the strategy charges an **all-in fee of 0.15% a year for the institutional share
class** (`MGMT_FEE`, covering management, custody, administration and audit), accrued monthly; standard and retail
classes would pay 0.25% and 0.40% (`FEE_CLASSES`). All strategy results are **net of trading costs and the
institutional fee**. Benchmarks are investable ETFs already net of their expense ratios, and peer-fund returns are
net of their fees.

| Comparable gold-miner ETF | Expense ratio |
|---|---|
| VanEck Gold Miners (GDX) | 0.51% |
| VanEck Junior Gold Miners (GDXJ) | 0.52% |
| Sprott Gold Miners (SGDM) | 0.46% |
| iShares MSCI Global Gold Miners (RING) | 0.39% |

Source: Morningstar, prospectus net expense ratio."""),
    code("""res = backtest(data, miner_weight=0.40, n=10, bond="IEF", freq="Q", weighting="equal", include_royalty=True)
strat = res["returns"]
bench = benchmarks(data, strat.index)
rf = data["rf"].reindex(strat.index)
series = pd.concat([strat, bench], axis=1)
print(f"Months: {len(strat)} ({strat.index[0]:%b %Y} to {strat.index[-1]:%b %Y})")"""),

    md("### 4.1 Top-10 membership over time"),
    code("""held = pd.DataFrame({t: pd.Series(1, index=h) for t, h in res["holdings"].items()}).T.reindex(columns=uni.index).fillna(0)
held = held.loc[:, held.sum() > 0]
held = held[held.apply(lambda c: c[c > 0].index.min()).sort_values().index]   # in order of first entry
fig, ax = plt.subplots(figsize=(10, 0.24 * held.shape[1] + 1.2))
ax.imshow(held.T.values, aspect="auto", interpolation="nearest",
          cmap=mpl.colors.ListedColormap(["#F0EFEC", SERIES["Strategy"][0]]))
ax.set_yticks(range(held.shape[1]), [uni.loc[t, "name"] for t in held.columns], fontsize=7.5)
years = [i for i, d in enumerate(held.index) if d.month == 12 and d.year % 5 == 0]
ax.set_xticks(years, [held.index[i].year for i in years]); ax.grid(False)
always = [uni.loc[t, "name"] for t in held.columns if held[t].mean() > 0.9]
titled(fig, f"{held.shape[1]} miners were in the top 10 at some point" +
       (f"; {' and '.join(always[:2])} almost throughout" if always else ""),
       "Holdings after each quarterly rebalance (blue = held), in order of first entry")
plt.show()
held.sum().sort_values(ascending=False).rename("Quarters held").to_frame().T"""),

    md("## 5. Cumulative performance (all series start at 1)"),
    code("""wealth = cumulative(series)
fig, ax = plt.subplots(figsize=(10, 4.6))
for c in reversed(wealth.columns):                    # Strategy drawn last, on top
    ax.plot(wealth.index, wealth[c], **sstyle(c))
ax.set_yscale("log")
ax.yaxis.set_major_locator(mpl.ticker.FixedLocator([0.5, 1, 2, 4, 8, 16, 32]))
ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"${v:g}"))
ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter()); ax.tick_params(axis="y", which="minor", length=0)
ax.set_xlim(wealth.index[0], wealth.index[-1]); ax.margins(x=0)
end_labels(ax, wealth, log=True)
titled(fig, f"$1 grew to ${wealth['Strategy'].iloc[-1]:.2f} in the strategy and "
            f"${wealth[PRIMARY_BENCH].iloc[-1]:.2f} in its benchmark",
       f"Growth of $1, log scale, {wealth.index[0]:%b %Y} – {wealth.index[-1]:%b %Y} (the peer fund from its launch)")
plt.show()
wealth.ffill().iloc[-1].round(2).rename("Value of $1 at end").to_frame().T"""),

    md("""## 6. Performance measures
All measures use monthly returns, measured against the primary benchmark (**40% GDX / 60% IEF**, rebalanced
quarterly on the same dates as the strategy, so both follow the same rebalancing rule; other mixes likewise).

* **CAGR** = compound annual growth rate, what $1 actually grew at. **Mean return (ann.)** = mean monthly return × 12
  (arithmetic; higher than CAGR for volatile series, e.g. GDX). **Volatility** = monthly standard deviation × √12.
* **Sharpe ratio** = annualized mean excess return over the T-bill rate ÷ annualized volatility of excess returns.
* **Alpha, beta**: OLS of monthly excess returns on benchmark excess returns. Alpha × 12; **beta is not annualized**.
* **Information ratio** = annualized mean active return (strategy − benchmark) ÷ annualized tracking error.
* Strategy returns are net of trading costs (see Section 7 for sensitivity)."""),
    code("""perf = performance_table(series, bench[PRIMARY_BENCH], rf)
fmt = {c: "{:.1%}" for c in ["CAGR", "Mean return (ann.)", "Ann. volatility", "Alpha (ann.)", "Tracking error",
                              "Max drawdown"]}
fmt.update({c: "{:.2f}" for c in ["Sharpe ratio", "Alpha t-stat", "Beta", "Information ratio"]})
fmt["Months"] = "{:.0f}"
table(perf, fmt, f"Performance measures, {strat.index[0]:%b %Y} – {strat.index[-1]:%b %Y} "
                 f"(relative measures against {PRIMARY_BENCH})")"""),
    code("""fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
order = list(perf.index)[::-1]
for ax, col, fmt_ in zip(axes, ["CAGR", "Ann. volatility", "Sharpe ratio"], ["{:.1%}", "{:.1%}", "{:.2f}"]):
    for i, nme in enumerate(order):
        col_ = SERIES[nme][0] if nme in ("Strategy", PRIMARY_BENCH) else "#B9B7AF"
        ax.plot([0, perf.loc[nme, col]], [i, i], color="#ECEBE5", lw=1, zorder=1)
        ax.scatter(perf.loc[nme, col], i, s=46 if nme == "Strategy" else 30, color=col_, zorder=2)
        ax.annotate(fmt_.format(perf.loc[nme, col]), (perf.loc[nme, col], i), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=7.5, color="#52514E")
    ax.set_title(col); ax.grid(False); ax.set_xticks([])
axes[0].set_yticks(range(len(order)), [sstyle(nme)["label"] for nme in order])
d_sr = perf.loc["Strategy", "Sharpe ratio"] - perf.loc[PRIMARY_BENCH, "Sharpe ratio"]
d_cagr = (perf.loc["Strategy", "CAGR"] - perf.loc[PRIMARY_BENCH, "CAGR"]) * 100
titled(fig, f"Similar risk to the benchmark, {d_cagr:+.1f} pt a year more compound return; Sharpe {d_sr:+.2f}")
plt.show()"""),

    md("## 7. Drawdowns, turnover and transaction costs"),
    code("""dd = wealth / wealth.cummax() - 1
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.fill_between(dd.index, dd["Strategy"], 0, color=SERIES["Strategy"][0], alpha=0.16, lw=0)
for c in [PRIMARY_BENCH, "GDX (VanEck Gold Miners)", "Strategy"]:
    ax.plot(dd.index, dd[c], **sstyle(c))
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0)); ax.legend(ncol=3)
ax.set_xlim(dd.index[0], dd.index[-1]); ax.margins(x=0)
titled(fig, f"The deepest fall was {dd['Strategy'].min():.1%}, against {dd[PRIMARY_BENCH].min():.1%} for the "
            f"benchmark and {dd['GDX (VanEck Gold Miners)'].min():.1%} for GDX", "Drawdown from the previous peak")
plt.show()
to = res["turnover"].iloc[1:]
print(f"Turnover (buys + sells, all assets incl. the bond ETF): {to.sum() / (len(strat) / 12):.0%} of capital a year "
      f"(one-way about {to.sum() / (len(strat) / 12) / 2:.0%})")
print(f"Average trading cost: {res['cost'].sum() / (len(strat) / 12):.3%} of capital a year")"""),
    md("Fee sensitivity (trading costs at the base case)."),
    code("""fee_rows = {}
for fee in [0.0, 0.0015, 0.0025, 0.0040, 0.0051]:
    m = metrics(backtest(data, fee_pa=fee)["returns"], bench[PRIMARY_BENCH], rf)
    fee_rows[f"{fee:.2%} fee"] = {k: m[k] for k in ["CAGR", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat"]}
pd.DataFrame(fee_rows).T.style.format({"CAGR": "{:.2%}", "Alpha (ann.)": "{:.2%}", "Sharpe ratio": "{:.2f}",
                                       "Alpha t-stat": "{:.2f}"})"""),
    md("Trading-cost sensitivity (management fee at the base case): no costs, institutional, double, and retail-style."),
    code("""cost_cases = {"No costs": (0, 0, 0), "Institutional (base)": (5, 15, 1),
              "2x institutional": (10, 30, 2), "Retail-style": (20, 60, 5)}
rows = {}
for name, (us, intl, etf) in cost_cases.items():
    for freq in ["M", "Q", "A"]:
        out = backtest(data, freq=freq, cost_us_bps=us, cost_intl_bps=intl, cost_etf_bps=etf)
        m = metrics(out["returns"], bench[PRIMARY_BENCH], rf)
        rows[(name, {"M": "Monthly", "Q": "Quarterly", "A": "Annual"}[freq])] = {
            "CAGR": m["CAGR"], "Sharpe ratio": m["Sharpe ratio"], "Alpha (ann.)": m["Alpha (ann.)"],
            "Information ratio": m["Information ratio"], "Cost per year": out["cost"].sum() / (len(strat) / 12)}
pd.DataFrame(rows).T.style.format({"CAGR": "{:.2%}", "Alpha (ann.)": "{:.2%}", "Cost per year": "{:.3%}",
                                   "Sharpe ratio": "{:.2f}", "Information ratio": "{:.2f}"})"""),

    md("## 8. Robustness: changing one assumption at a time"),
    code("""variants = {
    "Default (40%, N=10, equal, IEF, quarterly, developed HQ)": {},
    "Market-cap weighting": {"weighting": "mcap"},
    "Exclude royalty/streaming": {"include_royalty": False},
    "Exclude silver miners (gold only)": {"include_silver": False},
    "Include emerging-market HQs": {"markets": "all"},
    "Retail share class (0.40% fee)": {"fee_pa": FEE_CLASSES["Retail (0.40%)"]},
    "Bonds: 50% SHY / 50% TLT": {"bond": {"SHY": 0.5, "TLT": 0.5}},
    "N = 5": {"n": 5}, "N = 15": {"n": 15},
    "Monthly rebalancing": {"freq": "M"}, "Annual rebalancing": {"freq": "A"},
    "Bonds: SHY (1-3y)": {"bond": "SHY"}, "Bonds: IEI (3-7y)": {"bond": "IEI"},
    "Bonds: TLH (10-20y)": {"bond": "TLH"}, "Bonds: TLT (20y+)": {"bond": "TLT"},
    "Miners 20%": {"miner_weight": 0.2}, "Miners 60%": {"miner_weight": 0.6},
}
rob = {}
for name, kw in variants.items():
    r = backtest(data, **kw)["returns"]
    m = metrics(r, bench[PRIMARY_BENCH], rf)
    rob[name] = {k: m[k] for k in ["CAGR", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)", "Beta",
                                   "Information ratio", "Max drawdown"]}
pd.DataFrame(rob).T.style.format({"CAGR": "{:.1%}", "Ann. volatility": "{:.1%}", "Alpha (ann.)": "{:.1%}",
                                  "Max drawdown": "{:.1%}", "Sharpe ratio": "{:.2f}", "Beta": "{:.2f}",
                                  "Information ratio": "{:.2f}"})"""),

    md("""## 9. Parameter study (design research)
Before launching a systematic fund, a manager tests how sensitive the rule is to its design choices. This section
runs **every combination** of: share of capital in miners (20%-100%), number of miners N (5, 8, 10, 12, 15),
equal vs market-cap weighting, developed-market HQs only vs including emerging markets, silver miners in or out,
and royalty companies in or out: **720 backtests**, all with the default bond ETF, rebalancing, costs and fee.

Combinations are compared on the **Sharpe ratio** (return per unit of risk, so a higher miner share does not win
just by taking more risk). To check for **selection bias**, designs are ranked **in-sample on 2010-2017** (the
period the study was first set up on, with the API data from 2010) and then evaluated on **two out-of-sample
periods**: **2018-2026**, and **2000-2009**, added later with the Morningstar data. A design that is genuinely
robust should rank well in every period; one that is merely lucky will not. Each period is only 8-10 years and
roughly one phase of the gold cycle (2000-2009 bull market, 2011-2015 bust, 2018-2026 recovery), so single-period
rankings are noisy.

**How our design was chosen.** The core rule (40% in miners, the 10 largest, equal weight, IEF) was the group's
first choice, made before any backtest. Royalty companies were in the universe from the start; silver miners were
added after checking GDX's holdings, so that the universe matches the benchmark's; the developed-market HQ filter
formalises the group's original "no high-risk countries" rule (MSCI classification); quarterly rebalancing was
argued for before testing and confirmed when a first test showed high turnover with monthly rebalancing. These
refinements were made while a 2010-2026 backtest was available (the developed-HQ and rebalancing variants were
backtested), but the group did not choose any of them on returns. The years **2000-2009** were not seen until the
design was fixed: the cleanest out-of-sample test of the whole design (Section 10). The parameter study itself was
run after the design was fixed and was not used to choose it."""),
    code("""study = param_study(data)        # in = STUDY_IN_START..STUDY_SPLIT (2010-2017); out = 2018-; pre = 2000-2009
for p in ["out", "pre"]:
    study[f"rank_{p}"] = study[f"sharpe_{p}"].rank(ascending=False, method="first").astype(int)
params = ["miner_weight", "n", "weighting", "markets", "include_silver", "include_royalty"]
is_default = ((study["weighting"] == "equal") & (study["markets"] == "developed")
              & study["include_silver"] & study["include_royalty"])
heat = study[is_default].pivot(index="n", columns="miner_weight", values="sharpe_full")
fig, ax = plt.subplots(figsize=(9, 3.6))
cmap = mpl.colors.LinearSegmentedColormap.from_list("seq", SEQUENTIAL)
im = ax.imshow(heat.values, cmap=cmap, aspect="auto")
ax.set_xticks(range(heat.shape[1]), [f"{x:.0%}" for x in heat.columns])
ax.set_yticks(range(heat.shape[0]), heat.index); ax.grid(False)
mid = np.nanmean([np.nanmin(heat.values), np.nanmax(heat.values)])
for i in range(heat.shape[0]):
    for j in range(heat.shape[1]):
        ax.text(j, i, f"{heat.values[i, j]:.2f}", ha="center", va="center", fontsize=8,
                color="white" if heat.values[i, j] > mid else "#1B1B19")
i0, j0 = list(heat.index).index(10), [round(x, 2) for x in heat.columns].index(0.4)
ax.add_patch(plt.Rectangle((j0 - 0.5, i0 - 0.5), 1, 1, fill=False, lw=2, ec="#1B1B19"))
ax.set_xlabel("Share of capital in miners"); ax.set_ylabel("Number of miners (N)")
best = heat.stack().idxmax()
titled(fig, f"Full-sample Sharpe ratio is highest at {best[1]:.0%} in miners, N = {best[0]} ({heat.max().max():.2f}); "
            f"our design (outlined) {heat.loc[10, heat.columns[j0]]:.2f}",
       "Sharpe ratio, full sample (equal weight, developed HQ, silver and royalty included)")
fig.colorbar(im, ax=ax, shrink=0.8); plt.show()"""),
    md("**Average effect of each choice** (mean Sharpe across all other combinations):"),
    code("""marg = []
for p in params:
    g = study.groupby(p)[["sharpe_full", "sharpe_in", "sharpe_out", "sharpe_pre"]].mean()
    marg += [{"Dimension": p, "Choice": str(k), **v} for k, v in g.round(3).to_dict("index").items()]
pd.DataFrame(marg).set_index(["Dimension", "Choice"])"""),
    md("**Top 10 by in-sample Sharpe (2010-2017) and how they did out of sample (2018-2026 and 2000-2009):**"),
    code("""top = study.sort_values("rank_in").head(10)
display(top[params + ["sharpe_in", "sharpe_out", "rank_out", "sharpe_pre", "rank_pre", "sharpe_full"]].style.format(
    {"miner_weight": "{:.0%}", **{c: "{:.2f}" for c in ["sharpe_in", "sharpe_out", "sharpe_pre", "sharpe_full"]}}))
d = study[is_default & (study["miner_weight"].round(2) == 0.4) & (study["n"] == 10)].iloc[0]
for a, b in [("in", "out"), ("in", "pre"), ("out", "pre")]:
    print(f"Spearman rank correlation of Sharpe, {a} vs {b}, across {len(study)} designs: "
          f"{study[f'sharpe_{a}'].corr(study[f'sharpe_{b}'], method='spearman'):.2f}")
print(f"Our design (40%, N=10, equal, developed, silver+royalty): rank {int(d['rank_in'])} in-sample (2010-17), "
      f"{int(d['rank_out'])} in 2018-26, {int(d['rank_pre'])} in 2000-09, of {len(study)}")"""),
    md("""**Ranking by alpha t-stat instead of Sharpe.** The Sharpe ratio rewards a higher miner share in good gold
years; the alpha t-stat (from the regression on 40% GDX / 60% IEF) measures return beyond that exposure, scaled by
its noise. Below: how persistent each ranking is, where our design ranks, and the designs that rank in the
**better half in all three periods** under each measure, sorted by their worst rank."""),
    code("""ours = study[is_default & (study["miner_weight"].round(2) == 0.4) & (study["n"] == 10)].index[0]
PERIODS3 = ("in", "out", "pre")
summary = {}
for metric, label in [("sharpe", "Sharpe ratio"), ("tstat", "Alpha t-stat")]:
    rk = {p: study[f"{metric}_{p}"].rank(ascending=False, method="first") for p in PERIODS3}
    summary[label] = {"Spearman in vs out (2018-26)": study[f"{metric}_in"].corr(study[f"{metric}_out"], method="spearman"),
                      "Spearman in vs pre (2000-09)": study[f"{metric}_in"].corr(study[f"{metric}_pre"], method="spearman"),
                      "Designs above median in all three": len(above_median_both(study, metric, PERIODS3)),
                      **{f"Our design: rank {p}": int(rk[p][ours]) for p in PERIODS3},
                      **{f"Our design: {label} {p}": study.loc[ours, f"{metric}_{p}"] for p in PERIODS3}}
from statistics import NormalDist
t_bonf = NormalDist().inv_cdf(1 - 0.05 / len(study))           # one-sided 5%, Bonferroni over all designs
print(f"Highest full-sample alpha t-stat among {len(study)} designs: {study['tstat_full'].max():.2f}. "
      f"With {len(study)} designs tested, a t-stat must exceed about {t_bonf:.1f} (Bonferroni, 5% one-sided) "
      f"before the best design can be called significant; designs above that: {(study['tstat_full'] > t_bonf).sum()}.")
pd.DataFrame(summary).T.style.format("{:.2f}", na_rep="-")"""),
    code("""cols = (params + ["rank_in", "rank_out", "rank_pre"]
        + [f"{m}_{p}" for m in ("sharpe", "tstat") for p in ("in", "out", "pre", "full")])
fmt_s = {"miner_weight": "{:.0%}", **{c: "{:.2f}" for c in cols if c.startswith(("sharpe", "tstat"))}}
for metric, label in [("sharpe", "Sharpe ratio"), ("tstat", "alpha t-stat")]:
    both = above_median_both(study, metric, PERIODS3)
    print(f"Ranked by {label}: {len(both)} designs in the better half in all three periods. "
          "Share of them with each choice:")
    print("  " + "; ".join(f"{p}: " + ", ".join(f"{k} {v:.0%}" for k, v in both[p].value_counts(normalize=True).items())
                           for p in params))
    display(both[cols].head(10).style.format(fmt_s).set_caption(f"Top 10 by worst of the three ranks ({label})"))"""),
    md("""**Disclosure.** The strategy's design choices were studied on historical data. Choosing the best of many
backtested variants overstates expected performance (selection bias / backtest overfitting), so the prospectus
reports the chosen design's in- and out-of-sample results and the full grid rather than only the best case. A
t-stat of 2 is the bar for ONE test; across many designs some pass it by luck, so the best of the grid is judged
against the stricter multiple-testing bar printed above. Picking a design from the "better half in all three
periods" tables would also use 2018-2026 and 2000-2009, so they would then no longer be out-of-sample."""),

    md("""## 10. Data checks: stand-ins, cleaning, later start dates and an API-only replication
**Benchmark stand-ins.** Before each benchmark ETF existed, a stand-in is used, and the real ETF from its first
month: Vanguard Treasury / Total Bond funds for the bond ETFs (net of their own fees), the LBMA gold price and the
MSCI ACWI index for GLD and ACWI, and for GDX a market-cap-weighted index of all gold and silver miners built from
the Morningstar data (the last three net of the ETF's expense ratio).

**Cleaning the Morningstar universe.** The export is used as delivered except for the hand-made tables in the
core code, each with its reason: duplicate share lines that carry a parent's whole market cap, non-precious
businesses (platinum, diamonds, titanium, copper; only listed gold/silver names are kept from Morningstar's
"Other Precious Metals & Mining"), shells, and database errors in some market caps (found by comparing each
month-end market cap with the previous one grown by the month's return). Where Morningstar kept a secondary
listing (e.g. Frankfurt or OTC) for a delisted company, the primary listing was exported too and takes precedence."""),
    code("""rules = pd.concat([pd.Series(MS_EXCLUDE, name="Reason").to_frame().assign(Rule="Excluded"),
                   pd.DataFrame({"Reason": [f"market cap above ${lim:,}m blanked" + (f" until {u}" if u else "")
                                            for lim, u in MS_MCAP_LIMIT.values()]},
                                index=list(MS_MCAP_LIMIT)).assign(Rule="Market cap error")])
display(rules)
display(pd.Series({k: (f"until {v:%b %Y}" if v is not None else "whole sample") for k, v in data["proxy_until"].items()},
                  name="Stand-in used").to_frame())"""),
    md("""**Out-of-sample years and later start dates.** First, the main run split into **2000-2009**, years not seen
until the design was fixed (the cleanest out-of-sample test), and **2010-2026**, the years whose backtest was
available while the universe and rebalancing were refined (Section 9 explains how; none was chosen on returns).
Then the same strategy launched in **2006** (GDX launch) or **2010**, each run from scratch on the same data.
2000-2026 covers a full gold cycle: the 2001-2011 bull market, the 2008 crash and the 2011-2015 bust."""),
    code("""split_rows = {}
for label, lo, hi in [("2000-2009 (unseen before design was fixed)", "2000-01-01", "2009-12-31"),
                      ("2010-2026 (backtest available during design)", "2010-01-01", END)]:
    m_ = (strat.index >= lo) & (strat.index <= hi)
    split_rows[f"Strategy, {label}"] = metrics(strat[m_], bench[PRIMARY_BENCH][m_], rf[m_])
    split_rows[f"{PRIMARY_BENCH}, {label}"] = metrics(bench[PRIMARY_BENCH][m_], bench[PRIMARY_BENCH][m_], rf[m_])
pd.DataFrame(split_rows).T.style.format(fmt, na_rep="-")"""),
    code("""def from_date(d, start):
    first = pd.Timestamp(start) - pd.offsets.MonthEnd(1)          # first decision date
    return {k: (v.loc[first:] if isinstance(getattr(v, "index", None), pd.DatetimeIndex) else v) for k, v in d.items()}

sub_rows, sub_runs = {}, {}
for label, start in [("2000", START), ("2006", "2006-01-01"), ("2010", "2010-01-01")]:
    d_s = from_date(data, start)
    r_s = backtest(d_s)["returns"]
    b_s = benchmarks(d_s, r_s.index)
    rf_s = d_s["rf"].reindex(r_s.index)
    sub_rows[f"Strategy, from {label}"] = metrics(r_s, b_s[PRIMARY_BENCH], rf_s)
    sub_rows[f"{PRIMARY_BENCH}, from {label}"] = metrics(b_s[PRIMARY_BENCH], b_s[PRIMARY_BENCH], rf_s)
    sub_runs[label] = r_s
pd.DataFrame(sub_rows).T.style.format(fmt, na_rep="-")"""),
    md("""**API-only replication (Yahoo Finance, from 2010).** The same strategy built only from free APIs: prices and
FX from `yfinance`, share counts from Yahoo and the SEC EDGAR API (dated by filing date, restated for splits; before
a company's first known count, the earliest count is back-filled, a disclosed look-ahead), market cap = close ×
shares. It starts in 2010 because earlier share counts and several ETFs are not available, and its universe is our
own list of miners with Yahoo price history, so **it cannot hold miners that were acquired** (Goldcorp, Yamana,
Kirkland Lake, Newcrest, Randgold, ...). Comparing it with the Morningstar run over the same months measures that
survivorship bias."""),
    code("""try:                                       # live download: skip, rather than stop the notebook, if Yahoo fails
    data_y = load_data(YAHOO_START, END, source="yahoo")
except Exception as err:
    data_y = None
    print(f"Yahoo replication skipped (download failed: {err}). The main results above do not depend on it.")
d_10 = from_date(data, YAHOO_START)
res_10 = backtest(d_10)
runs = {f"Morningstar from {k}": v for k, v in sub_runs.items()}
if data_y is not None:
    res_y = backtest(data_y)
    runs["Yahoo API-only from 2010"] = res_y["returns"]
    cmp = pd.DataFrame({"Morningstar (main data), from 2010": res_10["returns"],
                        "Yahoo API-only, from 2010": res_y["returns"]})
    b_10 = benchmarks(d_10, cmp.index)
    display(performance_table(cmp, b_10[PRIMARY_BENCH], d_10["rf"].reindex(cmp.index)).style.format(fmt, na_rep="-"))
    same = [len(set(res_10["holdings"][t]) & set(res_y["holdings"].get(t, []))) for t in res_10["holdings"]]
    print(f"Average number of the 10 miners held in common: {np.mean(same):.1f}")
    only_ms = pd.Series([x for t in res_10["holdings"] for x in res_10["holdings"][t]
                         if x not in res_y["holdings"].get(t, [])]).value_counts()
    only_ms.index = [uni.loc[x, "name"] for x in only_ms.index]
    print("Rebalances at which a miner is held only with the Morningstar data (Yahoo cannot see it):")
    print(only_ms.head(10).to_string())
fig, ax = plt.subplots(figsize=(10, 4))
blues = ["#0D366B", "#1C5CAB", "#5598E7"]
for k, (label, r) in enumerate(runs.items()):
    w = cumulative(r.to_frame(label))
    ax.plot(w.index, w[label], label=label, color=blues[min(k, 2)] if "Yahoo" not in label else "#E34948",
            ls="--" if "Yahoo" in label else "-")
ax.set_yscale("log")
ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"${v:g}"))
ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter()); ax.legend()
gap_txt = ""
if data_y is not None:
    gap_txt = (f"; from 2010 the Yahoo-only version shows {cmp.iloc[:, 1].add(1).prod() ** (12 / len(cmp)) - 1:.1%} "
               f"a year against {cmp.iloc[:, 0].add(1).prod() ** (12 / len(cmp)) - 1:.1%} with complete data")
titled(fig, "Later start dates earn less" + gap_txt,
       "Growth of $1 by start date and data source, log scale (dashed: Yahoo API-only, no acquired miners)")
plt.show()"""),

    md("""## 11. Interactive app
The Streamlit app lets the user change the miner/bond split, the number of miners, equal vs market-cap
weighting, the bond ETF, the rebalancing frequency, trading costs, whether royalty/streaming companies are
included and the benchmark used for alpha, beta and the information ratio, and
shows the resulting performance against the benchmarks using the same code as this notebook.

* App: """ + APP_URL + """
* Repository: """ + REPO_URL),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"},
    "colab": {"provenance": []},
})
nbf.write(nb, HERE / "FM_backtest.ipynb")
print("wrote", HERE / "FM_backtest.ipynb")
