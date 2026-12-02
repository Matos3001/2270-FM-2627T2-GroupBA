"""Build FM_backtest.ipynb with core.py copied verbatim into it.

The notebook must run on its own in a fresh Colab session (no extra files), while the
Streamlit app imports core.py. Generating the notebook from core.py keeps the two
identical. Run:  python build_notebook.py
"""
import re
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).parent
core_src = (HERE / "core.py").read_text(encoding="utf-8")
END_YEAR = re.search(r'^END = "(\d{4})-', core_src, flags=re.M).group(1)   # text cells follow core.END


def assumptions_rows() -> list[tuple[str, str, str]]:
    """(#, area, in short) for every row of ASSUMPTIONS.md, read at build time so the notebook's assumptions
    table always matches the agreed document (a test checks this)."""
    rows = []
    for line in (HERE / "ASSUMPTIONS.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| ([0-9]+(?:-[0-9]+)?) \| ([^|]+) \| ([^|]+) \|", line)
        if m:
            rows.append((m.group(1), m.group(2).strip(), m.group(3).strip()))
    return rows


ASSUMPTIONS_TABLE = "| # | Area | In short |\n|---|---|---|\n" + "\n".join(
    f"| {n} | {area} | {short} |" for n, area, short in assumptions_rows())

APP_URL = "https://goldminers.streamlit.app/"   # private: graders are invited by email
REPO_URL = "https://github.com/Matos3001/2270-FM-2627T2-GroupBA"   # private: graders get access with the submission

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

# Section numbers come from this one list, so inserting a section renumbers every heading and cross-reference.
ORDER = ["setup", "code", "key", "assumptions", "portfolio", "growth", "perf", "regime", "risk", "robust", "study",
         "checks", "app"]
NUM = {k: i + 1 for i, k in enumerate(ORDER)}


def sec(key, title):
    return f"## {NUM[key]}. {title}"


def ref(key):
    return f"Section {NUM[key]}"


cells = [
    md(f"""# NovaSBE Bullion & Bond: Strategy Backtest
**2270 Financial Modeling: Group Assignment**

Moodle group: *[group name]* · Members: *[names]*

**Model at a glance**

| | |
|---|---|
| **Strategy** | Each calendar quarter-end, the **10 largest gold and silver miners headquartered in developed markets**, equal weight, 40% of capital; **7-10 year US Treasuries** (IEF in the backtest) for the other 60% |
| **Benchmark** | 40% GDX / 60% IEF: the same two exposures held passively ({ref("assumptions")}, #21) |
| **Data** | Morningstar Direct export: monthly USD total returns and market caps of every gold and silver miner since 2000, including delisted ones |
| **Sample** | From February 2000 to the export's last month; {ref("key")} states the exact months |
| **Costs and fees** | Net of trading costs and a 0.20% a year all-in fee (institutional class: fund fee, the bond ETF's own fee and trading) |
| **Assumptions** | One line each in {ref("assumptions")}; full wording and measured effects in `ASSUMPTIONS.md` |
| **Checks** | {ref("robust")}: one change at a time; {ref("study")}: 720 designs; {ref("checks")}: data checks and a free-API replication |
| **Headline result** | {ref("key")}, Table 1 |

This notebook reproduces every number, table and figure in the prospectus. It runs top to bottom in a fresh
Google Colab session (*Runtime → Run all*, about two minutes). Data: a **Morningstar Direct export** of monthly returns
and market caps (every gold and silver miner since 2000, including delisted ones), kept in the project's **private**
GitHub repository and downloaded at run time; the T-bill rate and an API-only replication ({ref("checks")}) come from
Yahoo Finance (`yfinance`) and the SEC EDGAR API.

**How to read this notebook**
* **{ref("key")} gives the headline result in one table.** Everything after it explains or tests that result.
* {ref("assumptions")}: every assumption in one line.
* Sections {NUM["portfolio"]}–{NUM["risk"]}: what the strategy holds, how it performed and what it cost.
* **Sections {NUM["robust"]}–{NUM["checks"]} are checks around this simple core**, not extra parts of the
  strategy: changing one assumption at a time, all 720 designs of the same rules, and the data checks, including
  a replication on free APIs only (the route that needs no licensed data).
* Every section opens with a highlighted **Finding** line; its numbers are computed when the notebook runs.
* Figures and tables are numbered (*Figure n.*, *Table n.*) so the prospectus can cite them. Percentages show one
  decimal, ratios two; all returns are simulated, net of costs and fees, in USD.

Interactive app: """ + APP_URL + """ · Source code: """ + REPO_URL),

    md(sec("setup", "Setup") + """
**Access to the data (private repository).** The Morningstar licence allows the data to be shared with a small
group only, so the repository is private. Before *Run all*, add the read-only token provided with the submission
as a Colab secret: key icon in the left sidebar → *Add new secret* → name `GITHUB_TOKEN`, value = the token →
enable *Notebook access*. The token is never written into the notebook and is revoked after grading."""),
    code("""import os, subprocess, sys
pip = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-U",
                      "yfinance>=1.0"], capture_output=True, text=True)        # quiet; errors are printed
if pip.returncode:
    print(pip.stderr)
if not os.environ.get("GITHUB_TOKEN"):
    try:
        from google.colab import userdata          # Colab secret, see above
        os.environ["GITHUB_TOKEN"] = userdata.get("GITHUB_TOKEN")
    except Exception:
        pass                                        # running locally: the data file is read from disk
import importlib.metadata as md
print(f"Environment ready: yfinance {md.version('yfinance')}; data access token "
      f"{'found' if os.environ.get('GITHUB_TOKEN') else 'not set (the data file is read from disk if present)'}.")"""),

    md(sec("code", "Strategy and data code") + """
The next cell is identical to `core.py` in the GitHub repository, which the Streamlit app imports, so the app and
this notebook compute the same numbers. It holds the universe, data loaders, point-in-time market-cap ranking, backtest
and performance measures. The sample dates are `START` and `END`."""),
    code(core_src),
    md("""**Figure and table style.** One style for every figure, matching the app: each series keeps the same colour
(`SERIES` in the code above), titles state the finding with numbers computed from the results, and figures and
tables are numbered so the prospectus can cite them."""),
    code("""import logging
import re
import matplotlib as mpl
import matplotlib.pyplot as plt
from cycler import cycler
from IPython.display import HTML, display
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)    # no "findfont" notices in the output
mpl.rcParams.update(MPL_RC)
mpl.rcParams["axes.prop_cycle"] = cycler(color=[SERIES[n][0] for n in SERIES_ORDER])
SOURCE = ("Source: Morningstar Direct, Yahoo Finance; group calculations. Simulated, net of fees and trading costs; "
          "USD, monthly.")
_fig_n, _tab_n = [0], [0]

# --- number formats: percentages 1 decimal, ratios and t-stats 2, a real minus sign, an en dash for "missing"
_NEG = re.compile("(?<![0-9A-Za-z])-(?=[0-9])")


def minus(text):
    \"\"\"Real minus sign (U+2212) for negative numbers in a text; hyphens in ranges such as 2010-2017 stay.\"\"\"
    return _NEG.sub("\\u2212", str(text))


def cname(name, width=30):
    \"\"\"A shorter company name for charts and tables: no 'Shs ... Settlement' tail, no Inc / Ltd / Corp / Co suffix.\"\"\"
    name = re.sub(r"\\s+Shs\\b.*$", "", name)
    for _ in range(3):
        name = re.sub(r"\\s+(Inc|Ltd|Corp|Limited|Co)\\.?$", "", name)
    return name if len(name) <= width else name[:width - 1] + "\u2026"


def num(dp=2, pct=False, signed=False, scale=1.0, suffix=""):
    \"\"\"Number formatter: `dp` decimals; pct=True shows a fraction as a percentage; scale/suffix for other units.\"\"\"
    def f(v):
        if pd.isna(v):
            return "\\u2013"
        s = f"{v * (100 if pct else scale):+.{dp}f}" if signed else f"{v * (100 if pct else scale):.{dp}f}"
        if float(s) == 0:
            s = s.lstrip("+-")                                     # no "-0.0"
        return minus(s) + ("%" if pct else suffix)
    return f


Y0, Y_IN, Y_SPLIT, Y_END = (int(x[:4]) for x in (START, STUDY_IN_START, STUDY_SPLIT, END))
REGIMES = [(f"{Y0}-{Y_IN - 1}", f"{Y0}-01-01", f"{Y_IN - 1}-12-31"), (f"{Y_IN}-{Y_SPLIT}", STUDY_IN_START, STUDY_SPLIT),
           (f"{Y_SPLIT + 1}-{Y_END}", f"{Y_SPLIT + 1}-01-01", END)]   # the parameter study's periods
P_PRE, P_IN, P_OUT = (f"{a}-{b % 100:02d}" for a, b in ((Y0, Y_IN - 1), (Y_IN, Y_SPLIT), (Y_SPLIT + 1, Y_END)))
PCT1, PCT1S, RATIO2, INT0 = num(1, pct=True), num(1, pct=True, signed=True), num(2), num(0)
BP1 = num(1, scale=1e4, suffix=" bp")                              # a fraction of capital shown in basis points
PERF_FMT = {"CAGR": PCT1, "Mean return (ann.)": PCT1, "Ann. volatility": PCT1, "Sharpe ratio": RATIO2,
            "Alpha (ann.)": PCT1, "Alpha t-stat": RATIO2, "Beta": RATIO2, "Tracking error": PCT1,
            "Information ratio": RATIO2, "Max drawdown": PCT1, "Months": INT0}


def sstyle(name):
    light, _, dash, width, short = SERIES.get(name, OTHER_SERIES)
    ls = {"solid": "-", "dash": "--", "dot": ":", "longdash": (0, (8, 3)), "dashdot": "-."}[dash]
    return dict(color=light, lw=width, ls=ls, label=short or name)


def titled(fig, finding, subtitle=None, ax=None, source=SOURCE):
    \"\"\"'Figure n. <finding>' as the title, the measure and period as a subtitle, the source underneath.\"\"\"
    _fig_n[0] += 1
    fig.suptitle(minus(f"Figure {_fig_n[0]}. {finding}"), x=0.01, ha="left")
    if subtitle:
        (ax or fig.axes[0]).set_title(minus(subtitle))
    fig.supxlabel(source, x=0.01, ha="left", fontsize=7.5, color="#6F6D66")


def end_labels(ax, frame, min_gap_frac=0.035, log=False, values=False):
    \"\"\"Short labels at the right end of each line, pushed apart so they do not overlap.\"\"\"
    last = frame.ffill().iloc[-1].sort_values()
    lo, hi = ax.get_ylim()
    f = np.log if log else (lambda v: v)
    gap, prev, pos = (f(hi) - f(lo)) * min_gap_frac, -np.inf, {}
    for nme, v in last.items():
        y = max(f(v), prev + gap); pos[nme] = y; prev = y
    for nme, y in pos.items():
        ax.annotate(sstyle(nme)["label"] + (f"  ${last[nme]:.1f}" if values else ""),
                    xy=(frame.index[-1], np.exp(y) if log else y), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color="#1B1B19",
                    fontweight="semibold" if nme == "Strategy" else "normal", annotation_clip=False)


RULE = "1px solid rgba(128,128,128,.55)"                           # neutral lines and tints work in light and dark mode
TINT = "background-color:rgba(42,120,214,.13)"


def _fmt_for(col, f):
    if f is None:                                                  # unlisted columns: integers as they are, floats 2 dp
        return INT0 if pd.api.types.is_integer_dtype(col) else RATIO2 if pd.api.types.is_float_dtype(col) else None
    if isinstance(f, str):
        return lambda v, f=f: "\\u2013" if pd.isna(v) else minus(f.format(v))
    return f


def table(df, fmt=None, caption="", bold="Strategy", highlight=(), hide_index=False, text=None):
    \"\"\"A styled table numbered 'Table n.'. `fmt` maps columns to formatters (num(), PCT1, ...) or format strings;
    `bold` (a label, a list of labels or a function) and `highlight` (labels) pick rows (bold, tinted); `text` lists the left-aligned columns
    (default: every text column).\"\"\"
    _tab_n[0] += 1
    df = df.copy()
    df.index = df.index.set_names([None] * df.index.nlevels)      # no stray index-name row
    fmt = fmt or {}
    cols = {c: _fmt_for(df[c], fmt.get(c)) for c in df.columns}
    sty = (df.style.format({c: f for c, f in cols.items() if f is not None}, na_rep="\\u2013")
           .set_caption(f"Table {_tab_n[0]}. {caption}")
           .set_table_styles([
               {"selector": "caption", "props": "caption-side:top;text-align:left;font-weight:600;font-size:12px;"
                                                "padding:0 0 6px 0;white-space:nowrap"},
               {"selector": "th", "props": f"font-size:11.5px;font-weight:600;text-align:right;vertical-align:bottom;"
                                           f"padding:3px 10px;border-bottom:{RULE}"},
               {"selector": "th.row_heading", "props": "text-align:left;font-weight:400;border-bottom:none;vertical-align:top"},
               {"selector": "td", "props": "text-align:right;font-variant-numeric:tabular-nums;font-size:12px;"
                                           "padding:3px 10px;border-bottom:1px solid rgba(128,128,128,.14)"}]))
    if text is None:
        text = [c for c in df.columns if df[c].dtype == object or str(df[c].dtype).startswith(("str", "string"))]
    if text:
        sty = sty.set_properties(subset=text, **{"text-align": "left !important", "font-variant-numeric": "normal"})
        sty = sty.apply_index(lambda ix: ["text-align:left !important" if c in text else "" for c in ix], axis=1)
    is_bold = bold if callable(bold) else (lambda v: v in bold) if isinstance(bold, (list, set)) else (lambda v: v == bold)
    if hide_index:
        sty = sty.hide(axis="index")
    else:
        sty = sty.apply_index(lambda ix: ["font-weight:600 !important" if is_bold(v) else "" for v in ix], axis=0)
    return sty.apply(lambda r: [("font-weight:600;" if is_bold(r.name) else "") +
                                (TINT if r.name in highlight else "")] * len(r), axis=1)


def small(text):
    \"\"\"A small grey note (source, definitions, footnotes) under a table or figure.\"\"\"
    display(HTML(f'<div style="font-size:11.5px;opacity:.8;margin:2px 0 14px 0">{minus(text)}</div>'))


def show(df, fmt=None, caption="", note=None, **kw):
    \"\"\"Display a table() and, below it, an optional small note.\"\"\"
    display(table(df, fmt, caption, **kw))
    if note:
        small(note)


def finding(text):
    \"\"\"A short highlighted line that opens a section with its result (numbers are computed by the caller).\"\"\"
    display(HTML('<div style="border-left:4px solid #2A78D6;padding:6px 12px;margin:6px 0 14px 0;'
                 f'background:rgba(42,120,214,.09)"><b>Finding.</b> {minus(text)}</div>'))"""),

    md(sec("key", "Key results") + """
The strategy against its benchmark, **40% GDX / 60% IEF**, rebalanced quarterly on the same dates as the strategy.
Strategy results are net of trading costs and the institutional fee; the benchmark is a no-cost reference mix."""),
    code("""data = load_data(START, END, source=DATA_SOURCE, morningstar_files=MORNINGSTAR_FILES)
uni = data["universe"]
mcap = data["mcap"]
res = backtest(data, miner_weight=0.40, n=10, bond="IEF", freq="Q", weighting="equal", include_royalty=True)
strat = res["returns"]
bench = benchmarks(data, strat.index)
rf = data["rf"].reindex(strat.index)
series = pd.concat([strat, bench], axis=1)
perf = performance_table(series, bench[PRIMARY_BENCH], rf)

S, B = "Strategy", PRIMARY_BENCH
p = lambda measure, name: perf.loc[name, measure]
years = len(strat) / 12
turnover = res["turnover"].iloc[1:].sum() / years              # buys + sells in all assets, share of capital a year
cost_pa = res["cost"].sum() / years
finding(f"The strategy compounded at {PCT1(p('CAGR', S))} a year against {PCT1(p('CAGR', B))} for the benchmark, with "
        f"volatility of {PCT1(p('Ann. volatility', S))} against {PCT1(p('Ann. volatility', B))}. Sharpe ratio "
        f"{RATIO2(p('Sharpe ratio', S))} against {RATIO2(p('Sharpe ratio', B))}; alpha {PCT1(p('Alpha (ann.)', S))} a "
        f"year (t = {RATIO2(p('Alpha t-stat', S))}); maximum drawdown {PCT1(p('Max drawdown', S))} against "
        f"{PCT1(p('Max drawdown', B))}.")
key = pd.DataFrame({
    S: [PCT1(p("CAGR", S)), PCT1(p("Ann. volatility", S)), RATIO2(p("Sharpe ratio", S)),
        f"{PCT1(p('Alpha (ann.)', S))} (t {RATIO2(p('Alpha t-stat', S))})", PCT1(p("Max drawdown", S)),
        PCT1(turnover), BP1(cost_pa)],
    B: [PCT1(p("CAGR", B)), PCT1(p("Ann. volatility", B)), RATIO2(p("Sharpe ratio", B)), "\\u2013",
        PCT1(p("Max drawdown", B)), "\\u2013", "\\u2013"],
}, index=["CAGR (compound annual growth)", "Volatility (annualized)", "Sharpe ratio", "Alpha vs benchmark (t-stat)",
          "Maximum drawdown", "Turnover (buys + sells, share of capital a year)", "Trading costs a year"])
display(table(key, None, f"Key results, {strat.index[0]:%b %Y} \\u2013 {strat.index[-1]:%b %Y}", bold=None, text=[])
        .set_properties(subset=[S], **{"font-weight": "600"}))
small("Strategy: net of trading costs and the 0.08% fund fee (0.20% all-in with the bond ETF's own fee). Benchmark: investable ETFs (stand-ins before their launch), "
      "rebalanced quarterly, no costs modelled, so it has no turnover or cost figure. Alpha: regression of monthly "
      "excess returns on the benchmark's, annualized; t-statistic in brackets.")
notes = "".join(f"<li>{v}</li>" for v in data.get("notes", {}).values())
small(f"<b>Data.</b> {data['source'].capitalize()} export, {mcap.notna().any().sum():,} candidate miners; monthly returns "
      f"{strat.index[0]:%b %Y} \\u2013 {strat.index[-1]:%b %Y} ({len(strat)} months), first decision at the end of "
      f"{strat.index[0] - pd.offsets.MonthEnd(1):%b %Y}.<ul style='margin:2px 0'>{notes}</ul>")"""),
    md("""### Costs and fees
**Trading costs.** Each rebalance pays, on the amount traded in each asset, an institutional estimate of the
commission and half-spread: **5 bps** for US-listed shares, **15 bps** for non-US shares (local-market access and
FX conversion) and **1 bp** for the Treasury ETF (`COSTS_BPS`). Market impact is not modelled: the fund's capacity
limit keeps each trade small against the companies' size (assumptions #3 and #13).

**Fees.** Share classes are priced **all-in**: the fund fee (`MGMT_FEE`: management, custody, administration and
audit, accrued monthly) plus the bond ETF's own fee inside its returns (IEF 0.15% on the 60% sleeve, about 0.09% a
year) plus trading costs (about 0.03% a year). The **institutional class costs 0.20% a year all-in, a 0.08% fund
fee**; standard and retail classes come to about 0.30% and 0.45% all-in (fund fees 0.18% and 0.33%, `FEE_CLASSES`).
**The backtest uses IEF as a stand-in for the bond sleeve**, on both the strategy's and the benchmark's side. The
real fund (Irish UCITS) would hold 7-10 year US Treasuries directly, about 8-12 notes, because a UCITS may put at most
20% in any one fund; with no ETF fee layer it could charge about 0.07% more for the same all-in price, so the
backtest is slightly conservative (assumption #14). All strategy results are **net of trading costs and the institutional fund fee**. Benchmarks are investable ETFs already net of their expense ratios, and peer-fund returns are
net of their fees.

| Comparable gold-miner ETF | Expense ratio |
|---|---|
| VanEck Gold Miners (GDX) | 0.51% |
| VanEck Junior Gold Miners (GDXJ) | 0.52% |
| Sprott Gold Miners (SGDM) | 0.46% |
| iShares MSCI Global Gold Miners (RING) | 0.39% |

Source: Morningstar, prospectus net expense ratio."""),

    md(sec("assumptions", "Model assumptions") + f"""
Every assumption the model makes, in one line each. The full wording,
the measured effect of each and the sources for the legal and tax points are in `ASSUMPTIONS.md` in the repository;
this table is generated from that file, so the two cannot differ. The main effects are re-run in {ref("robust")}
(one change at a time) and {ref("checks")} (data checks).

""" + ASSUMPTIONS_TABLE),

    md(sec("portfolio", "Portfolio") + f"\n### {NUM['portfolio']}.1 Membership over time"),
    code("""held = pd.DataFrame({t: pd.Series(1, index=h) for t, h in res["holdings"].items()}).T.reindex(columns=uni.index).fillna(0)
held = held.loc[:, held.sum() > 0]
held = held[held.apply(lambda c: c[c > 0].index.min()).sort_values().index]   # in order of first entry
fig, ax = plt.subplots(figsize=(10, 0.2 * held.shape[1] + 1.4))
royal = np.array([bool(uni.loc[t, "royalty"]) for t in held.columns])
cells = np.where(royal[:, None] & (held.T.values > 0), 2, held.T.values)       # 0 not held, 1 held, 2 royalty held
ax.imshow(cells, aspect="auto", interpolation="nearest", vmin=0, vmax=2,
          cmap=mpl.colors.ListedColormap(["#F0EFEC", SERIES["Strategy"][0], SEQUENTIAL[-1]]))
ax.legend(handles=[mpl.patches.Patch(color=SERIES["Strategy"][0], label="Mining company"),
                   mpl.patches.Patch(color=SEQUENTIAL[-1], label="Royalty / streaming")], loc="lower left", fontsize=8)
ax.set_yticks(range(held.shape[1]), [cname(uni.loc[t, "name"]) for t in held.columns], fontsize=7.5)
years = [i for i, d in enumerate(held.index) if d.month == 12 and d.year % 5 == 0]
ax.set_xticks(years, [held.index[i].year for i in years]); ax.grid(False)
always = [uni.loc[t, "name"] for t in held.columns if held[t].mean() > 0.9]
finding(f"{held.shape[1]} different miners entered the top 10 over {len(held)} quarterly rebalances" +
        (f"; {' and '.join(always[:2])} were held in almost every quarter." if always else "."))
titled(fig, f"{held.shape[1]} miners were in the top 10 at some point" +
       (f"; {' and '.join(always[:2])} almost throughout" if always else ""),
       "Holdings after each quarterly rebalance (coloured = held), in order of first entry")
plt.show()
n_held = held.sum()
most = pd.DataFrame({"HQ": [uni.loc[t, "country"] for t in held.columns], "Quarters held": n_held.astype(int).values,
                     "Share of quarters": (n_held / len(held)).values,
                     "First held": [held.index[held[t] > 0][0].strftime("%b %Y") for t in held.columns],
                     "Last held": [held.index[held[t] > 0][-1].strftime("%b %Y") for t in held.columns]},
                    index=[cname(uni.loc[t, "name"]) for t in held.columns])
show(most.sort_values("Quarters held", ascending=False).head(10), {"Share of quarters": PCT1},
     f"The ten miners held in the most quarters (of {len(held)} rebalances)", bold=None)"""),

    md(f"### {NUM['portfolio']}.2 Current holdings"),
    code("""last_rb = max(res["holdings"])                                     # last rebalance date
hold = res["holdings"][last_rb]
w_now = res["weights"].loc[res["weights"].index[res["weights"].index > last_rb][0]]    # weights after that rebalance
now = pd.DataFrame({
    "Company": [uni.loc[t, "name"] for t in hold], "HQ": [uni.loc[t, "country"] for t in hold],
    "Metal": [uni.loc[t, "metal"] for t in hold],
    "Type": ["Royalty / streaming" if uni.loc[t, "royalty"] else "Mining company" for t in hold],
    "Market cap ($bn)": [mcap.loc[last_rb, t] / 1e9 for t in hold], "Weight": [w_now[t] for t in hold]}).sort_values(
    "Market cap ($bn)", ascending=False)
now.index = range(1, len(now) + 1)
now.loc["IEF"] = ["iShares 7-10 Year Treasury ETF", "United States", "", "Treasury ETF", np.nan, w_now["IEF"]]
now.loc["Total"] = ["", "", "", "", np.nan, now["Weight"].sum()]
finding(f"After the {last_rb:%d %b %Y} rebalance the simulated portfolio holds the {len(hold)} largest developed-market "
        f"miners at {PCT1(w_now[hold].mean())} each ({PCT1(w_now[hold].sum())} in total) and {PCT1(w_now['IEF'])} in IEF. "
        f"Together they are worth ${now['Market cap ($bn)'].sum():,.0f}bn; the largest is {now['Company'].iloc[0]}.")
show(now, {"Market cap ($bn)": num(1), "Weight": PCT1}, f"Portfolio after the {last_rb:%d %b %Y} rebalance (simulated)",
     bold="Total")
small("Weights are those set at the rebalance; they drift with returns until the next one. Market cap: Morningstar, "
      "USD, at the rebalance date.")"""),

    md(f"### {NUM['portfolio']}.3 Concentration"),
    code("""W = res["weights"]
mw = W[[c for c in W.columns if c in uni.index]]                      # miner weights, share of total capital
sleeve = mw.sum(axis=1)
srt = -np.sort(-mw.to_numpy(), axis=1)                               # each month's weights, largest first
conc = pd.DataFrame({"Largest miner": srt[:, 0], "Top 5 holdings": srt[:, :5].sum(axis=1),
                     "Top 5, share of miner sleeve": srt[:, :5].sum(axis=1) / sleeve.to_numpy(),
                     "Effective number of miners": 1 / ((mw.div(sleeve, axis=0)) ** 2).sum(axis=1).to_numpy(),
                     "Miners held": (mw > 0).sum(axis=1).to_numpy()}, index=W.index)
target = mw.iloc[0].max()                                            # equal weight at a rebalance
rows = {}
for label, lo, hi in REGIMES + [("Full sample", conc.index[0], END)]:
    c = conc.loc[lo:hi]
    rows[label] = {"Largest miner, average": c["Largest miner"].mean(), "Largest miner, maximum": c["Largest miner"].max(),
                   "Top 5, share of miner sleeve": c["Top 5, share of miner sleeve"].mean(),
                   "Effective number of miners": c["Effective number of miners"].mean(),
                   "Miners held": c["Miners held"].mean()}
finding(f"The largest miner position averaged {PCT1(conc['Largest miner'].mean())} of capital and peaked at "
        f"{PCT1(conc['Largest miner'].max())}; the equal-weight target is {PCT1(target)}. The five largest holdings "
        f"averaged {PCT1(conc['Top 5, share of miner sleeve'].mean())} of the miner sleeve "
        f"(equal weight would give 50.0%), and the portfolio behaved like "
        f"{conc['Effective number of miners'].mean():.1f} equally weighted miners.")
show(pd.DataFrame(rows).T, {"Largest miner, average": PCT1, "Largest miner, maximum": PCT1,
                            "Top 5, share of miner sleeve": PCT1, "Effective number of miners": num(1),
                            "Miners held": num(1)},
     "Portfolio concentration by period (month-start weights, after any rebalance)", bold="Full sample")
small("Largest miner and top-5 holdings are shares of total capital except where stated; the 60% Treasury sleeve is a "
      "separate, diversified position (many bond issues). Effective number of miners = "
      "1 / sum of squared weights within the miner sleeve (10 for equal weights); weights drift between rebalances.")
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.plot(conc.index, conc['Largest miner'], **{**sstyle("Strategy"), "lw": 1.3})
ax.axhline(target, color="#6F6D66", lw=1, ls="--")
ax.annotate(f"equal-weight target {PCT1(target)}", (conc.index[-1], target), xytext=(6, 0), textcoords="offset points",
            va="center", fontsize=8.5, color="#52514E", annotation_clip=False)
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0, decimals=0)); ax.set_ylim(0, 0.08)
ax.set_xlim(conc.index[0], conc.index[-1]); ax.margins(x=0)
titled(fig, f"Drift between rebalances lifts the largest miner position to at most {PCT1(conc['Largest miner'].max())} of capital",
       "Largest miner position, share of total capital (month-start weights)")
plt.show()"""),

    md(sec("growth", "Cumulative performance (all series start at 1)")),
    code("""wealth = cumulative(series)
fig, ax = plt.subplots(figsize=(10, 4.6))
for k, (lab, lo, hi) in enumerate(REGIMES):          # faint bands: the three periods used in Sections 7 and 10
    ax.axvspan(pd.Timestamp(lo), pd.Timestamp(hi), color="#F0EFEC" if k % 2 == 0 else "white", zorder=0, lw=0)
    ax.text(pd.Timestamp(lo) + (pd.Timestamp(hi) - pd.Timestamp(lo)) / 2, 0.985, lab, transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=8, color="#6F6D66")
for c in reversed(wealth.columns):                    # Strategy drawn last, on top
    ax.plot(wealth.index, wealth[c], **sstyle(c))
ax.set_yscale("log")
ax.yaxis.set_major_locator(mpl.ticker.FixedLocator([0.5, 1, 2, 4, 8, 16, 32]))
ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"${v:g}"))
ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter()); ax.tick_params(axis="y", which="minor", length=0)
ax.set_xlim(wealth.index[0], wealth.index[-1]); ax.margins(x=0)
end_labels(ax, wealth, log=True, values=True)
last = wealth.ffill().iloc[-1]
finding(f"$1 invested in {wealth.index[0]:%b %Y} grew to ${last['Strategy']:.2f} in the strategy, against "
        f"${last[PRIMARY_BENCH]:.2f} in the benchmark, ${last['GDX (VanEck Gold Miners)']:.2f} in GDX and "
        f"${last['Gold (GLD; LBMA gold before 2004)']:.2f} in gold.")
titled(fig, f"$1 grew to ${wealth['Strategy'].iloc[-1]:.2f} in the strategy and "
            f"${wealth[PRIMARY_BENCH].iloc[-1]:.2f} in its benchmark",
       f"Growth of $1, log scale, {wealth.index[0]:%b %Y} – {wealth.index[-1]:%b %Y} (the peer fund from its launch)")
plt.show()
ends = pd.DataFrame({"Starts": [series[c].first_valid_index().strftime("%b %Y") for c in series.columns],
                     "Value of $1 at end ($)": wealth.ffill().iloc[-1].values}, index=series.columns)
show(ends, {"Value of $1 at end ($)": RATIO2}, f"Value of $1 invested at the start, at {wealth.index[-1]:%b %Y}")"""),

    md(sec("perf", "Performance measures") + f"""
All measures use monthly returns and are measured against the primary benchmark (**40% GDX / 60% IEF**, rebalanced
quarterly like the strategy; the other mixes likewise).

* **CAGR**: compound annual growth rate. **Mean return** = mean monthly return × 12 (arithmetic, so above CAGR for
  volatile series such as GDX). **Volatility** = monthly standard deviation × √12.
* **Sharpe ratio**: annualized mean excess return over the T-bill rate ÷ annualized volatility of excess returns.
* **Alpha, beta**: OLS of monthly excess returns on the benchmark's. Alpha × 12; beta is not annualized.
* **Information ratio**: annualized mean active return ÷ annualized tracking error.
* Strategy returns are net of costs; {ref("risk")} shows the sensitivity."""),
    code("""fmt = PERF_FMT                                       # also used by the tables further down
d_cagr = perf.loc[S, "CAGR"] - perf.loc[B, "CAGR"]
better = [sstyle(n)["label"] for n in perf.index if perf.loc[n, "Sharpe ratio"] > perf.loc[S, "Sharpe ratio"]]
finding(f"Compound return was {PCT1(abs(d_cagr))} a year {'above' if d_cagr > 0 else 'below'} the benchmark's "
        f"({PCT1(perf.loc[S, 'CAGR'])} against {PCT1(perf.loc[B, 'CAGR'])}); Sharpe ratio "
        f"{RATIO2(perf.loc[S, 'Sharpe ratio'])} against {RATIO2(perf.loc[B, 'Sharpe ratio'])}, information ratio "
        f"{RATIO2(perf.loc[S, 'Information ratio'])}." +
        (f" Higher Sharpe ratios in this sample: {', '.join(better)}." if better else ""))
show(perf, fmt, f"Performance measures, {strat.index[0]:%b %Y} – {strat.index[-1]:%b %Y} "
                f"(relative measures against {PRIMARY_BENCH})")"""),
    code("""fig, axes = plt.subplots(1, 4, figsize=(11, 3.4), sharey=True)
order = list(perf.index)[::-1]
for ax, col, f_ in zip(axes, ["CAGR", "Ann. volatility", "Sharpe ratio", "Max drawdown"], [PCT1, PCT1, RATIO2, PCT1]):
    for i, nme in enumerate(order):
        v, col_ = perf.loc[nme, col], (SERIES[nme][0] if nme in ("Strategy", PRIMARY_BENCH) else "#B9B7AF")
        ax.plot([0, v], [i, i], color="#ECEBE5", lw=1, zorder=1)
        ax.scatter(v, i, s=46 if nme == "Strategy" else 30, color=col_, zorder=2)
        ax.annotate(f_(v), (v, i), xytext=(6 if v >= 0 else -6, 0), textcoords="offset points", va="center",
                    ha="left" if v >= 0 else "right", fontsize=7.5, color="#52514E")
    ax.set_title(col); ax.grid(False); ax.set_xticks([])
    lo_, hi_ = ax.get_xlim(); ax.set_xlim(lo_ - 0.12 * (hi_ - lo_) * (col == "Max drawdown"), hi_)
axes[0].set_yticks(range(len(order)), [sstyle(nme)["label"] for nme in order])
titled(fig, f"Strategy against benchmark: CAGR {PCT1(perf.loc[S, 'CAGR'])} vs {PCT1(perf.loc[B, 'CAGR'])}, volatility "
            f"{PCT1(perf.loc[S, 'Ann. volatility'])} vs {PCT1(perf.loc[B, 'Ann. volatility'])}, Sharpe "
            f"{RATIO2(perf.loc[S, 'Sharpe ratio'])} vs {RATIO2(perf.loc[B, 'Sharpe ratio'])}")
plt.show()"""),

    md(sec("regime", "Returns by regime") + f"""
The three periods are those of the parameter study ({ref("study")}): 2000-2009 was not seen until the design was
fixed, 2010-2017 is the study's in-sample period and 2018-{END_YEAR} its second out-of-sample period. Alpha and its
t-statistic are measured against 40% GDX / 60% IEF inside each period."""),
    code("""reg = {}
for label, lo, hi in REGIMES + [("Full sample", START, END)]:
    m = (strat.index >= lo) & (strat.index <= hi)
    for name, r in [(S, strat), (B, bench[B])]:
        reg[(label, name)] = metrics(r[m], bench[B][m], rf[m])
regime = pd.DataFrame(reg).T[["CAGR", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat", "Max drawdown",
                              "Months"]]
for k in regime.index:
    if k[1] == B:                                                    # the benchmark has no alpha against itself
        regime.loc[k, ["Alpha (ann.)", "Alpha t-stat"]] = np.nan
cg = lambda lab, name: regime.loc[(lab, name), "CAGR"]
finding("Compound return, strategy against benchmark: " +
        "; ".join(f"{lab} {PCT1(cg(lab, S))} against {PCT1(cg(lab, B))}" for lab, _, _ in REGIMES) +
        ". Alpha t-statistic: " + ", ".join(f"{RATIO2(regime.loc[(lab, S), 'Alpha t-stat'])} in {lab}"
                                           for lab, _, _ in REGIMES) + ".")
show(regime, PERF_FMT, "Strategy and benchmark by period", bold=lambda r: r == S or (isinstance(r, tuple) and r[1] == S))
fig, ax = plt.subplots(figsize=(10, 3.6))
show_series = [S, B, "GDX (VanEck Gold Miners)", "Gold (GLD; LBMA gold before 2004)"]
labels = [lab for lab, _, _ in REGIMES] + ["Full sample"]
width = 0.2
for j, name in enumerate(show_series):
    vals = []
    for lab, lo, hi in REGIMES + [("Full sample", START, END)]:
        m = (series.index >= lo) & (series.index <= hi)
        vals.append(metrics(series[name][m], bench[B][m], rf[m])["CAGR"])
    xs = np.arange(len(labels)) + (j - 1.5) * width
    ax.bar(xs, vals, width * 0.92, color=sstyle(name)["color"], label=sstyle(name)["label"])
    for x, v in zip(xs, vals):
        ax.annotate(minus(f"{v * 100:.1f}"), (x, v), xytext=(0, 3 if v >= 0 else -9), textcoords="offset points",
                    ha="center", fontsize=7.5, color="#52514E")
ax.axhline(0, color="#C3C2B7", lw=0.8)
lo_, hi_ = ax.get_ylim(); ax.set_ylim(lo_, hi_ + 0.05)           # room for the legend
ax.set_xticks(range(len(labels)), labels); ax.grid(False)
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0, decimals=0)); ax.legend(ncol=4)
d_ = [cg(lab, S) - cg(lab, B) for lab, _, _ in REGIMES]
titled(fig, "Strategy minus benchmark compound return: " + ", ".join(
    f"{d * 100:+.1f} pt in {lab}" for d, (lab, _, _) in zip(d_, REGIMES)), "Compound annual growth rate by period")
plt.show()"""),

    md(sec("risk", "Drawdowns, turnover and transaction costs")),
    code("""dd = wealth / wealth.cummax() - 1
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.fill_between(dd.index, dd["Strategy"], 0, color=SERIES["Strategy"][0], alpha=0.16, lw=0)
for c in [PRIMARY_BENCH, "GDX (VanEck Gold Miners)", "Strategy"]:   # the legend gives each series' deepest fall
    ax.plot(dd.index, dd[c], **{**sstyle(c), "label": f"{sstyle(c)['label']}: {PCT1(dd[c].min())} in {dd[c].idxmin():%b %Y}"})
    ax.scatter([dd[c].idxmin()], [dd[c].min()], s=20, color=sstyle(c)["color"], zorder=3)
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0)); ax.legend(loc="lower left", title="Deepest fall",
                                                                         alignment="left")
ax.set_xlim(dd.index[0], dd.index[-1]); ax.margins(x=0)
finding(f"The strategy's deepest fall was {PCT1(dd['Strategy'].min())} (trough {dd['Strategy'].idxmin():%b %Y}), against "
        f"{PCT1(dd[PRIMARY_BENCH].min())} for the benchmark and {PCT1(dd['GDX (VanEck Gold Miners)'].min())} for GDX. "
        f"Trading costs average {BP1(cost_pa)} a year; the fund fee is {BP1(MGMT_FEE)} a year (0.20% all-in with the bond ETF's fee and trading).")
titled(fig, f"The deepest fall was {dd['Strategy'].min():.1%}, against {dd[PRIMARY_BENCH].min():.1%} for the "
            f"benchmark and {dd['GDX (VanEck Gold Miners)'].min():.1%} for GDX", "Drawdown from the previous peak")
plt.show()
to = res["turnover"].iloc[1:]
small(f"<b>Turnover</b> (buys + sells in all assets, including the bond ETF): {PCT1(to.sum() / (len(strat) / 12))} of "
      f"capital a year (one-way about {PCT1(to.sum() / (len(strat) / 12) / 2)}). <b>Average trading cost:</b> "
      f"{BP1(res['cost'].sum() / (len(strat) / 12))} of capital a year.")"""),
    code("""fee_labels = {0.0: "No fund fee", 0.0008: "0.08% (institutional, 0.20% all-in, base case)",
              0.0018: "0.18% (standard, 0.30% all-in)", 0.0033: "0.33% (retail, 0.45% all-in)",
              0.0051: "0.51% (GDX's expense ratio)"}
fee_rows = {}
for fee, label in fee_labels.items():
    m = metrics(backtest(data, fee_pa=fee)["returns"], bench[PRIMARY_BENCH], rf)
    fee_rows[label] = {k: m[k] for k in ["CAGR", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat"]}
show(pd.DataFrame(fee_rows).T, PERF_FMT, "Sensitivity to the fund fee (trading costs at the base case)",
     bold=fee_labels[0.0008])"""),
    code("""cost_cases = {"No costs": (0, 0, 0), "Institutional (base)": (5, 15, 1),
              "2x institutional": (10, 30, 2), "Retail-style": (20, 60, 5)}
rows = {}
for name, (us, intl, etf) in cost_cases.items():
    for freq in ["M", "Q", "A"]:
        out = backtest(data, freq=freq, cost_us_bps=us, cost_intl_bps=intl, cost_etf_bps=etf)
        b_f = benchmarks(data, out["returns"].index, freq)[PRIMARY_BENCH]   # benchmark on the same schedule
        m = metrics(out["returns"], b_f, rf)
        rows[(name, {"M": "Monthly", "Q": "Quarterly", "A": "Annual"}[freq])] = {
            "CAGR": m["CAGR"], "Sharpe ratio": m["Sharpe ratio"], "Alpha (ann.)": m["Alpha (ann.)"],
            "Information ratio": m["Information ratio"], "Trading cost a year": out["cost"].sum() / (len(strat) / 12)}
show(pd.DataFrame(rows).T, {**PERF_FMT, "Trading cost a year": BP1},
     "Sensitivity to trading costs and rebalancing frequency (fee at the base case)",
     bold=lambda r: r == ("Institutional (base)", "Quarterly"),
     note="Cases: no costs; institutional (5 / 15 / 1 bp for US shares / non-US shares / Treasury ETF, base case); "
          "double; retail-style (20 / 60 / 5 bp). Each case is run with monthly, quarterly and annual rebalancing; "
          "the benchmark mix is rebalanced on the same schedule.")"""),

    md(sec("robust", "Robustness: changing one assumption at a time") +
       f"\nThe strategy itself is the simple core above: ten miners by size, equal weight, Treasuries, quarterly. "
       f"This section and the next two only test that core; none of them adds a rule. Each row below changes one "
       f"design choice of the default strategy and leaves the rest unchanged; {ref('study')} then runs all 720 "
       f"combinations, and {ref('checks')} checks the data and rebuilds the strategy from free APIs only."),
    code("""variants = {
    "Default (40%, N=10, equal, IEF, quarterly, developed HQ)": {},
    "Market-cap weighting": {"weighting": "mcap"},
    "Exclude royalty/streaming": {"include_royalty": False},
    "Exclude silver miners (gold only)": {"include_silver": False},
    "Include emerging-market HQs": {"markets": "all"},
    "Retail share class (0.45% all-in)": {"fee_pa": FEE_CLASSES["Retail (0.45% all-in)"]},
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
    b_v = benchmarks(data, r.index, kw["freq"])[PRIMARY_BENCH] if "freq" in kw else bench[PRIMARY_BENCH]
    m = metrics(r, b_v, rf)                    # benchmark mix rebalanced on the variant's schedule
    rob[name] = {k: m[k] for k in ["CAGR", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)", "Beta",
                                   "Information ratio", "Max drawdown"]}
rd = pd.DataFrame(rob).T
finding(f"Across the {len(rd)} variants CAGR ranges from {PCT1(rd['CAGR'].min())} to {PCT1(rd['CAGR'].max())} and the "
        f"Sharpe ratio from {RATIO2(rd['Sharpe ratio'].min())} to {RATIO2(rd['Sharpe ratio'].max())}; alpha against the "
        f"benchmark is positive in {int((rd['Alpha (ann.)'] > 0).sum())} of {len(rd)}.")
show(rd, PERF_FMT, "One assumption changed at a time, all others at the default",
     bold=list(variants)[0])"""),

    md(sec("study", "Parameter study (design research)") + f"""
Before launching a systematic fund, a manager tests how sensitive the rule is to its design choices. This section
runs **every combination** of: share of capital in miners (20%-100%), number of miners N (5, 8, 10, 12, 15), equal
vs market-cap weighting, developed-market HQs only vs all, silver miners in or out, and royalty companies in or out:
**720 backtests**, all with the default bond ETF, rebalancing, costs and fee.

Designs are compared on the **Sharpe ratio**, so a higher miner share does not win simply by taking more risk. To
check for **selection bias**, they are ranked **in-sample on 2010-2017** (the period the study was first set up on,
with the API data from 2010) and evaluated on two **out-of-sample periods**: **2018-{END_YEAR}** and **2000-2009** (added
with the Morningstar data). A robust design ranks well in every period; a lucky one does not. Each period is only
8-10 years and roughly one phase of the gold cycle (2000-2009 bull market, 2011-2015 bust, 2018-{END_YEAR} recovery), so
single-period rankings are noisy.

**How our design was chosen.** The core rule (40% in miners, the 10 largest, equal weight, IEF) was the group's
first choice, made before any backtest. Royalty companies were in the universe from the start; silver miners were
added after checking GDX's holdings, so that the universe matches the benchmark's; the developed-market HQ filter
formalises the group's original "no high-risk countries" rule (MSCI classification); quarterly rebalancing was
argued for before testing and confirmed when a first test showed high turnover with monthly rebalancing. These
refinements were made while a 2010-{END_YEAR} backtest was available (the developed-HQ and rebalancing variants were
backtested), but the group did not choose any of them on returns. The years **2000-2009** were not seen until the
design was fixed: the cleanest out-of-sample test of the whole design ({ref("checks")}). The parameter study itself was
run after the design was fixed and was not used to choose it."""),
    code("""study = param_study(data)        # in = STUDY_IN_START..STUDY_SPLIT; out = after STUDY_SPLIT; pre = before STUDY_IN_START
for p in ["out", "pre"]:
    study[f"rank_{p}"] = study[f"sharpe_{p}"].rank(ascending=False, method="first").astype(int)
params = ["miner_weight", "n", "weighting", "markets", "include_silver", "include_royalty"]
is_default = ((study["weighting"] == "equal") & (study["markets"] == "developed")
              & study["include_silver"] & study["include_royalty"])
d = study[is_default & (study["miner_weight"].round(2) == 0.4) & (study["n"] == 10)].iloc[0]     # our design
rho = lambda a, b: study[f"sharpe_{a}"].corr(study[f"sharpe_{b}"], method="spearman")
t_bonf = t_critical(len(strat), 0.05, tests=len(study), two_sided=False)   # one-sided 5%, Bonferroni, exact t
finding(f"Design rankings are unstable across periods: the Sharpe-ratio rank correlation is {rho('in', 'out'):+.2f} "
        f"between {P_IN} and {P_OUT} and {rho('in', 'pre'):+.2f} between {P_IN} and {P_PRE}. Our design ranks "
        f"{int(d['rank_in'])}, {int(d['rank_out'])} and {int(d['rank_pre'])} of {len(study)} in {P_IN}, {P_OUT} and "
        f"{P_PRE}. The best full-sample alpha t-stat of any design is {study['tstat_full'].max():.2f}, below the "
        f"multiple-testing bar of {t_bonf:.2f}.")
panels = [("sharpe_full", "Full sample"), ("sharpe_in", f"In-sample {P_IN}"),
          ("sharpe_out", f"Out-of-sample {P_OUT}"), ("sharpe_pre", P_PRE)]
heats = {col: study[is_default].pivot(index="n", columns="miner_weight", values=col) for col, _ in panels}
vmin, vmax = min(np.nanmin(h.values) for h in heats.values()), max(np.nanmax(h.values) for h in heats.values())
cmap = mpl.colors.LinearSegmentedColormap.from_list("seq", SEQUENTIAL)
fig, axes = plt.subplots(1, 4, figsize=(11, 3.3), sharey=True)
for ax, (col, lab) in zip(axes, panels):
    h = heats[col]
    im = ax.imshow(h.values, cmap=cmap, aspect="auto", vmin=vmin, vmax=vmax)     # one colour scale for all periods
    ax.set_xticks(range(h.shape[1]), [f"{x * 100:.0f}" for x in h.columns], fontsize=7.5)
    ax.set_yticks(range(h.shape[0]), h.index); ax.grid(False); ax.set_title(lab)
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            ax.text(j, i, minus(f"{h.values[i, j]:.2f}"), ha="center", va="center", fontsize=6.5,
                    color="white" if h.values[i, j] > (vmin + vmax) / 2 else "#1B1B19")
    i0, j0 = list(h.index).index(10), [round(x, 2) for x in h.columns].index(0.4)
    ax.add_patch(plt.Rectangle((j0 - 0.5, i0 - 0.5), 1, 1, fill=False, lw=1.8, ec="#1B1B19"))
    ax.set_xlabel("Share of capital in miners, %")
axes[0].set_ylabel("Number of miners (N)")
best_w = {col: heats[col].stack().idxmax()[1] for col, _ in panels}
titled(fig, f"The best share in miners is {best_w['sharpe_in']:.0%} in {P_IN}, {best_w['sharpe_out']:.0%} in {P_OUT} and "
            f"{best_w['sharpe_pre']:.0%} in {P_PRE} (our design outlined)")
fig.colorbar(im, ax=axes, shrink=0.8, pad=0.01); plt.show()
small("Sharpe ratio of every design with equal weight, developed HQ, silver and royalty included, in four periods. "
      "The colour scale is the same in every panel.")

# readable labels for the study tables
DIM = {"miner_weight": "Share of capital in miners", "n": "Number of miners (N)", "weighting": "Weighting",
       "markets": "HQ markets", "include_silver": "Silver miners", "include_royalty": "Royalty companies"}
CHOICE = {"weighting": {"equal": "Equal", "mcap": "Market cap"}, "markets": {"developed": "Developed only", "all": "All markets"},
          "include_silver": {True: "Included", False: "Excluded"}, "include_royalty": {True: "Included", False: "Excluded"}}
DESIGN_NAMES = {"miner_weight": "Miners", "n": "N", "weighting": "Weighting", "markets": "HQ", "include_silver": "Silver",
                "include_royalty": "Royalty", "rank_in": f"Rank {P_IN}", "rank_out": f"Rank {P_OUT}",
                "rank_pre": f"Rank {P_PRE}", "sharpe_in": f"Sharpe {P_IN}", "sharpe_out": f"Sharpe {P_OUT}",
                "sharpe_pre": f"Sharpe {P_PRE}", "sharpe_full": "Sharpe full", "tstat_in": f"t-stat {P_IN}",
                "tstat_out": f"t-stat {P_OUT}", "tstat_pre": f"t-stat {P_PRE}", "tstat_full": "t-stat full"}
DESIGN_FMT = {"Miners": num(0, pct=True), "N": INT0, **{n: INT0 for n in DESIGN_NAMES.values() if n.startswith("Rank")},
              **{n: RATIO2 for n in DESIGN_NAMES.values() if n.startswith(("Sharpe", "t-stat"))}}


def choice(p, k):
    return f"{k:.0%}" if p == "miner_weight" else str(CHOICE[p][k]) if p in CHOICE else str(k)


def design_view(df):
    v = df.copy()
    v["weighting"] = v["weighting"].map(CHOICE["weighting"])
    v["markets"] = v["markets"].map(CHOICE["markets"])
    for c in ("include_silver", "include_royalty"):
        v[c] = np.where(v[c], "Yes", "No")
    return v.rename(columns=DESIGN_NAMES)"""),
    code("""PERIOD_NAMES = {"sharpe_full": "Full sample", "sharpe_in": f"In-sample {P_IN}",
                "sharpe_out": f"Out-of-sample {P_OUT}", "sharpe_pre": P_PRE}
marg = [{"Dimension": DIM[p], "Choice": choice(p, k), **dict(zip(PERIOD_NAMES.values(), v))}
        for p in params for k, v in study.groupby(p)[list(PERIOD_NAMES)].mean().iterrows()]
show(pd.DataFrame(marg).set_index(["Dimension", "Choice"]), {n: RATIO2 for n in PERIOD_NAMES.values()},
     "Average Sharpe ratio by design choice", bold=None)"""),
    code("""top = study.sort_values("rank_in").head(10)
show(design_view(top[params + ["rank_in", "sharpe_in", "rank_out", "sharpe_out", "rank_pre", "sharpe_pre", "sharpe_full"]]),
     DESIGN_FMT, f"The ten designs with the highest in-sample Sharpe ratio ({P_IN}) and their ranks out of sample",
     bold=None, hide_index=True)
small(f"<b>Rank correlation of the Sharpe ratio across {len(study)} designs (Spearman):</b> {P_IN} vs {P_OUT} "
      f"{rho('in', 'out'):+.2f}; {P_IN} vs {P_PRE} {rho('in', 'pre'):+.2f}; {P_OUT} vs {P_PRE} {rho('out', 'pre'):+.2f}. "
      f"<b>Our design</b> (40%, N = 10, equal weight, developed HQ, silver and royalty included) ranks "
      f"{int(d['rank_in'])} in {P_IN}, {int(d['rank_out'])} in {P_OUT} and {int(d['rank_pre'])} in {P_PRE}, "
      f"of {len(study)}.")"""),
    md("""**Ranking by alpha t-stat instead of Sharpe.** The Sharpe ratio rewards a higher miner share in good gold
years; the alpha t-stat (from the regression on 40% GDX / 60% IEF) measures return beyond that exposure, scaled by
its noise. Below: how persistent each ranking is, where our design ranks, and the designs that rank in the
**better half in all three periods** under each measure, sorted by their worst rank."""),
    code("""ours = study[is_default & (study["miner_weight"].round(2) == 0.4) & (study["n"] == 10)].index[0]
PERIODS3 = ("in", "out", "pre")
summary = {}
for metric, label in [("sharpe", "Sharpe ratio"), ("tstat", "Alpha t-stat")]:
    rk = {p: study[f"{metric}_{p}"].rank(ascending=False, method="first") for p in PERIODS3}
    summary[label] = {f"Spearman in vs out ({P_OUT})": study[f"{metric}_in"].corr(study[f"{metric}_out"], method="spearman"),
                      f"Spearman in vs pre ({P_PRE})": study[f"{metric}_in"].corr(study[f"{metric}_pre"], method="spearman"),
                      "Designs above median in all three": len(above_median_both(study, metric, PERIODS3)),
                      **{f"Our design: rank {p}": int(rk[p][ours]) for p in PERIODS3},
                      **{f"Our design: {label} {p}": study.loc[ours, f"{metric}_{p}"] for p in PERIODS3}}
small(f"<b>Multiple testing.</b> Highest full-sample alpha t-stat among {len(study)} designs: "
      f"{study['tstat_full'].max():.2f}. With {len(study)} designs tested, a t-stat must exceed {t_bonf:.2f} "
      f"(Bonferroni, 5% one-sided, exact t with {len(strat) - 2} degrees of freedom) before the best design can be called significant; designs above that: "
      f"{(study['tstat_full'] > t_bonf).sum()}.")
summ = pd.DataFrame(summary)
summ = summ.apply(lambda r: r.map(INT0 if r.name.startswith(("Designs", "Our design: rank")) else RATIO2), axis=1)
show(summ, None, "How persistent each ranking is, and where our design ranks (Sharpe ratio and alpha t-stat)",
     bold=None, text=[])"""),
    code("""cols = (params + ["rank_in", "rank_out", "rank_pre"]
        + [f"{m}_{p}" for m in ("sharpe", "tstat") for p in ("in", "out", "pre", "full")])
for metric, label in [("sharpe", "Sharpe ratio"), ("tstat", "alpha t-stat")]:
    both = above_median_both(study, metric, PERIODS3)
    shares = "; ".join(f"{DIM[p]}: " + ", ".join(f"{choice(p, k)} {v:.0%}"
                                                 for k, v in both[p].value_counts(normalize=True).items())
                       for p in params)
    small(f"<b>Ranked by {label}:</b> {len(both)} designs are in the better half in all three periods. "
          f"Share of them with each choice: {shares}.")
    show(design_view(both[cols].head(10)), DESIGN_FMT,
         f"Top 10 of the designs in the better half in all three periods, ranked by {label} (worst of the three ranks)",
         bold=None, hide_index=True, highlight=[ours])"""),
    md(f"""**Disclosure.** The strategy's design choices were studied on historical data. Choosing the best of many
backtested variants overstates expected performance (selection bias / backtest overfitting), so the prospectus
reports the chosen design's in- and out-of-sample results and the full grid rather than only the best case. A
t-stat of 2 is the bar for ONE test; across many designs some pass it by luck, so the best of the grid is judged
against the stricter multiple-testing bar printed above. Picking a design from the "better half in all three
periods" tables would also use 2018-{END_YEAR} and 2000-2009, so they would then no longer be out-of-sample."""),

    md(sec("checks", "Data and checks") + f"""
Checks on the data behind the result: what the universe contains, the stand-ins used before some ETFs existed,
the cleaning rules, later start dates, and a replication on free APIs only. The replication shows the method can
be rebuilt without the licensed Morningstar data; its results differ for reasons explained below, so the headline
stays on Morningstar.

### {NUM["checks"]}.1 Data
| Item | Choice |
|---|---|
| Source | Morningstar Direct export (`MORNINGSTAR_FILES`): monthly total returns and month-end market caps, USD |
| Universe | Every stock Morningstar classes as a gold or silver miner (plus listed gold/silver names from "Other Precious Metals & Mining"), **active and delisted**, any country (the number of candidates is printed in {ref("key")}) |
| Sample | First decision at the end of January 2000; monthly returns from February 2000 to the export's last month (exact months in {ref("key")}) |
| Market cap | Company market cap at each month-end as published by Morningstar (point in time) |
| Benchmarks | iShares/SPDR/VanEck ETFs from their launch; before launch a stand-in (see below) |
| Risk-free rate | 3-month T-bill index from the export when present, else the 13-week T-bill yield (`^IRX`, Yahoo Finance) at the end of month *t*, ÷12, applied to month *t+1* (see the data note in {ref("key")}) |

**Survivorship bias: much reduced, not zero.** Delisted and acquired miners are in the data (Placer Dome,
Homestake, Goldcorp, Randgold, Yamana, Newcrest, Kirkland Lake, ...), so each quarter's top 10 is chosen from the
companies that existed at that time, not from today's survivors. The candidate list is built from the data; the only
hand-made inputs are listed in the core code with their reasons (royalty companies, HQ corrections, duplicate share
lines, database errors; printed below).
* **Acquisitions:** a company counts as trading only in months with a real return (Morningstar often keeps a market
  cap, or a frozen 0% return, after a takeover). A holding with no return until the next rebalance earns the T-bill
  rate (its value treated as cash).
* **Polyus** (Russia) is written down to zero in February 2022, when foreign investors lost access.
* **Gaps in 2000-03:** some large miners of that time are missing or incomplete in the export (Normandy Mining, TVX
  Gold, the pre-2002 Franco-Nevada Mining Corp, Sons of Gwalia; Kinross has market caps only from Dec-2003), so the
  earliest years are not fully free of survivorship bias; small companies' market caps in 2000-01 are less reliable."""),
    code("""# Miners that were ever among the 15 largest developed-HQ candidates at a quarter-end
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
    "Royalty": np.where(uni.loc[top15, "royalty"].astype(bool), "yes", ""),
    "In top 15 from": [qd[t][rank[t] <= 15].index.min().strftime("%Y-%m") for t in top15],
    "to": [qd[t][rank[t] <= 15].index.max().strftime("%Y-%m") for t in top15],
    "Max mcap ($bn)": mcap[top15].max() / 1e9,
}).sort_values("In top 15 from")
ever = mcap.notna().any()
gone = int((ever & mcap.iloc[-1].isna()).sum())
finding(f"The candidate list holds {int(ever.sum()):,} miners, {gone:,} of which have no usable market cap in the "
        f"final month ({mcap.index[-1]:%b %Y}; mostly companies acquired or delisted earlier): each quarter's top 10 is "
        "chosen from the companies that existed then, not from today's survivors.")
show(coverage, {"Max mcap ($bn)": num(1)}, f"The {len(coverage)} miners that were among the 15 largest developed-HQ "
     "candidates at some quarter-end", bold=None)"""),
    md(f"""### {NUM["checks"]}.2 Stand-ins, cleaning, later start dates and an API-only replication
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
show(rules[["Rule", "Reason"]], None, "Hand-made exclusions and market-cap corrections (reasons are in the core code)",
     bold=None)
show(pd.Series({k: (f"until {v:%b %Y}" if v is not None else "whole sample") for k, v in data["proxy_until"].items()},
               name="Stand-in used").to_frame(), None, "Stand-in series used before each benchmark ETF existed", bold=None)"""),
    md(f"""**Out-of-sample years and later start dates.** First, the main run split into **2000-2009**, years not seen
until the design was fixed (the cleanest out-of-sample test), and **2010-{END_YEAR}**, the years whose backtest was
available while the universe and rebalancing were refined ({ref("study")} explains how; none was chosen on returns).
Then the same strategy launched in the **first full month of GDX's own data** (June 2006, so the benchmark uses no
stand-in; the date is read from the data below) or in **2010**, each run from scratch on the same data.
2000-{END_YEAR} covers a full gold cycle: the 2001-2011 bull market, the 2008 crash and the 2011-2015 bust."""),
    code("""split_rows = {}
for label, lo, hi in [(f"{REGIMES[0][0]} (unseen before design was fixed)", REGIMES[0][1], REGIMES[0][2]),
                      (f"{Y_IN}-{Y_END} (backtest available during design)", STUDY_IN_START, END)]:
    m_ = (strat.index >= lo) & (strat.index <= hi)
    split_rows[f"Strategy, {label}"] = metrics(strat[m_], bench[PRIMARY_BENCH][m_], rf[m_])
    split_rows[f"{PRIMARY_BENCH}, {label}"] = metrics(bench[PRIMARY_BENCH][m_], bench[PRIMARY_BENCH][m_], rf[m_])
show(pd.DataFrame(split_rows).T, PERF_FMT, "The main run split into the years before and after the design was fixed",
     bold=lambda r: str(r).startswith("Strategy"))"""),
    code("""def from_date(d, start):
    first = pd.Timestamp(start) - pd.offsets.MonthEnd(1)          # first decision date
    return {k: (v.loc[first:] if isinstance(getattr(v, "index", None), pd.DatetimeIndex) else v) for k, v in d.items()}

sub_rows, sub_runs = {}, {}
gdx_first = data["proxy_until"].get("GDX")                    # first month with GDX's own return
gdx_start = gdx_first.replace(day=1) if gdx_first is not None else pd.Timestamp(START)
for label, start in [(f"{pd.Timestamp(START):%Y}", START), (f"{gdx_start:%b %Y} (GDX data)", gdx_start),
                     ("2010", "2010-01-01")]:
    d_s = from_date(data, start)
    r_s = backtest(d_s)["returns"]
    b_s = benchmarks(d_s, r_s.index)
    rf_s = d_s["rf"].reindex(r_s.index)
    sub_rows[f"Strategy, from {label}"] = metrics(r_s, b_s[PRIMARY_BENCH], rf_s)
    sub_rows[f"{PRIMARY_BENCH}, from {label}"] = metrics(b_s[PRIMARY_BENCH], b_s[PRIMARY_BENCH], rf_s)
    sub_runs[label] = r_s
show(pd.DataFrame(sub_rows).T, PERF_FMT, "The same strategy launched later (each run from scratch on the same data)",
     bold=lambda r: str(r).startswith("Strategy"))"""),
    md("""**API-only replication (Yahoo Finance, from 2010).** The same strategy built only from free APIs: prices and
FX from `yfinance`, share counts from Yahoo and the SEC EDGAR API (dated by filing date, restated for splits), market
cap = close × shares. Each month's counts are checked with past information only: a Yahoo count must be within
0.5-2 times the latest SEC count filed so far (or its own recent median before any filing), and an SEC count 10 times
away from recent counts is rejected as a units error. For companies already trading in 2010, the earliest known count
is back-filled to earlier months: a disclosed look-ahead, needed because Yahoo's share history starts only in 2015-17
for many companies. A company that lists later becomes selectable once its first count is known, as in the
Morningstar data. It starts in 2010 because earlier share counts and several ETFs are not available, and its universe is our
own list of miners with Yahoo price history, so **it cannot hold miners that were acquired** (Goldcorp, Yamana,
Kirkland Lake, Newcrest, Randgold, ...). Comparing it with the Morningstar run over the same months is a
**data-source comparison, not a clean estimate of survivorship bias**: the gap mixes those missing companies, the
back-filled share counts, and errors in the free data (early Yahoo market caps differ from Morningstar's by more than
1.5 times in a large share of company-months, mostly for smaller companies). A second table therefore compares the two
from the first rebalance at which no Yahoo holding rests on a back-filled count, where the free data are cleaner."""),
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
    show(performance_table(cmp, b_10[PRIMARY_BENCH], d_10["rf"].reindex(cmp.index)), PERF_FMT,
         "Morningstar (complete data) against Yahoo API-only, same months", bold=None)
    same = [len(set(res_10["holdings"][t]) & set(res_y["holdings"].get(t, []))) for t in res_10["holdings"]]

    only_ms = pd.Series([x for t in res_10["holdings"] for x in res_10["holdings"][t]
                         if x not in res_y["holdings"].get(t, [])]).value_counts()
    only_ms.index = [uni.loc[x, "name"] for x in only_ms.index]
    small(f"On average {np.mean(same):.1f} of the 10 miners held are the same in both runs.")
    show(only_ms.head(10).to_frame("Rebalances"), {"Rebalances": INT0},
         "Miners held only in the Morningstar run (acquired companies the free data lack, and companies the two "
         "sources rank differently), by number of rebalances", bold=None)

    # The clean window: from the first rebalance after the last one that held a back-filled share count
    bf = data_y["backfilled"]
    dec = sorted(res_y["holdings"])
    uses_bf = [any(bool(bf.loc[t, x]) for x in res_y["holdings"][t] if x in bf.columns) for t in dec]
    n_bf = sum(bool(bf.loc[t, x]) for t in dec for x in res_y["holdings"][t] if x in bf.columns)
    n_all = sum(len(res_y["holdings"][t]) for t in dec)
    last_bf = max((i for i, u in enumerate(uses_bf) if u), default=-1)
    if 0 <= last_bf < len(dec) - 4:
        clean = dec[last_bf + 1] + pd.Timedelta(days=1)          # first return month of the clean window
        d_y, d_m = from_date(data_y, clean), from_date(data, clean)
        r_y, r_m = backtest(d_y)["returns"], backtest(d_m)["returns"]
        cmp2 = pd.DataFrame({f"Morningstar (main data), from {clean:%b %Y}": r_m,
                             f"Yahoo API-only, from {clean:%b %Y}": r_y}).dropna()
        small(f"{n_bf} of the Yahoo run's {n_all} holdings ({n_bf / n_all:.0%}) rest on back-filled share counts, all "
              f"before {clean:%b %Y}; from then on none do.")
        show(performance_table(cmp2, benchmarks(d_m, cmp2.index)[PRIMARY_BENCH], d_m["rf"].reindex(cmp2.index)),
             PERF_FMT, f"Morningstar against Yahoo API-only from {clean:%b %Y}, when no Yahoo holding rests on a "
             "back-filled share count", bold=None)
        # How much of this gap is the universe alone (survivorship): the Morningstar run restricted to the
        # companies in the Yahoo list, everything else unchanged
        ylist = list(UNIVERSE.index[UNIVERSE["yahoo"].astype(bool)])
        res_m = backtest(d_m)
        d_u = {**d_m, "mcap": d_m["mcap"].copy()}
        d_u["mcap"][[c for c in d_u["mcap"].columns if c not in ylist]] = np.nan
        cagr = lambda r: (1 + r.dropna()).prod() ** (12 / r.dropna().size) - 1
        gap, univ = (cagr(r_y) - cagr(r_m)) * 100, (cagr(backtest(d_u)["returns"]) - cagr(r_m)) * 100
        missing = pd.Series([x for h in res_m["holdings"].values() for x in h if x not in ylist]).value_counts()
        names = ", ".join(uni.loc[x, "name"] for x in missing.index[:5])
        small(f"<b>Survivorship.</b> Of the {gap:+.1f} pt a year between the two in this window, {univ:+.1f} pt comes "
              f"from the universe alone: restricting the Morningstar run to the companies in the Yahoo list raises its "
              f"return by that much. The Morningstar run holds companies the list lacks ({names}), mostly acquired since, "
              f"so this step is close to a measure of survivorship bias for the period; the rest comes from differences "
              f"in market caps and returns between the two sources.")
fig, ax = plt.subplots(figsize=(10, 4))
blues = [SEQUENTIAL[4], SEQUENTIAL[3], SEQUENTIAL[2]]
for k, (label, r) in enumerate(runs.items()):
    w = cumulative(r.to_frame(label))
    ax.plot(w.index, w[label], label=label, color=blues[min(k, 2)] if "Yahoo" not in label else SERIES[PRIMARY_BENCH][0],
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

    md(sec("app", "Interactive app") + f"""
The Streamlit app runs the same code as this notebook. In the sidebar the user can change the share of capital in
miners, the number of miners, equal or market-cap weighting, developed or all markets, the silver and royalty
switches, the Treasury ETF (or a mix of two), the rebalancing frequency, the share class and fees, the trading costs,
the benchmark for alpha and beta, and the data source (Morningstar, or Yahoo API-only from 2010). A period bar sets
the window (1 to 20 years, or since inception, with an ending month). The tabs are Overview, Returns, Risk &
drawdowns, Benchmarks & peers, Portfolio, Design research (the parameter study of {ref("study")}) and Methodology.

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
