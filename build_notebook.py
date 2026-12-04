"""Build FM_backtest.ipynb with core.py copied verbatim into it (four consecutive cells, one per section).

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
        # A table row looks like:  | 12 | Area | short sentence | ...   (the number may be a range such as 3-5)
        match = re.match(r"^\| ([0-9]+(?:-[0-9]+)?) \| ([^|]+) \| ([^|]+) \|", line)
        if match:
            rows.append((match.group(1), match.group(2).strip(), match.group(3).strip()))
    return rows


# a markdown table: header, separator line, then one line per assumption
ASSUMPTIONS_TABLE = "| # | Area | In short |\n|---|---|---|\n" + "\n".join(
    f"| {n} | {area} | {short} |" for n, area, short in assumptions_rows())

APP_URL = "https://goldminers.streamlit.app/"
REPO_URL = "https://github.com/Matos3001/2270-FM-2627T2-GroupBA"

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell   # short names for "markdown cell" and "code cell"

# Section numbers come from this one list, so inserting a section renumbers every heading and cross-reference.
ORDER = ["setup", "code", "key", "assumptions", "portfolio", "growth", "perf", "regime", "risk", "robust", "study",
         "checks", "app"]
NUM = {k: i + 1 for i, k in enumerate(ORDER)}


TITLES = {}   # section key -> title, filled by sec(); the "Where each section's code lives" table reads it


def sec(key, title):
    """The heading line of a section, for example '## 5. Portfolio'."""
    TITLES[key] = title
    return f"## {NUM[key]}. {title}"


def ref(key):
    """The words 'Section n' for a cross-reference; they follow any renumbering."""
    return f"Section {NUM[key]}"


# core.py is shown in four consecutive code cells, cut just before its "Data", "Strategy" and "Performance measures"
# banners, each after a short plain-English introduction. Joined together the four cells are exactly core.py
# (tests/test_core.py checks this), so the notebook and the app still run the same code.
CORE_PARTS = re.split(r"^(?=# -+\n# (?:Data|Strategy|Performance measures)\n# -+\n)", core_src, flags=re.M)
assert len(CORE_PARTS) == 4 and "".join(CORE_PARTS) == core_src, "core.py banners changed: update CORE_PARTS"
CORE_INTROS = [
    f"""### {NUM["code"]}.1 Settings and tables
Fixed inputs; nothing is calculated here. The sample dates, the candidate gold and silver miners and their
headquarters, which countries count as developed markets, currencies, the Treasury ETFs and benchmarks, trading costs
and fees, and the colours used in the charts. The reasoning behind these values is in {ref("assumptions")}.""",
    f"""### {NUM["code"]}.2 Getting the data
Functions that read the data and put it into one shape: a table of monthly returns and a table of month-end market
caps, one column per security. The main source is the Morningstar export; the free-data replication in
{ref("checks")} uses Yahoo Finance and the SEC instead. This block also holds the hand-made correction lists (each
with its reason) and the stand-in series used for the months before an ETF existed. Entry point: `load_data`.""",
    f"""### {NUM["code"]}.3 The strategy
The rules. At each rebalance date (quarter-ends in the fund's design), `backtest` keeps the miners that are allowed,
picks the largest by market cap using only figures known on that date, sets the weights, charges trading costs and the
fund fee, and earns the following month's returns. `benchmarks` builds the passive mixes the strategy is compared
with, and `param_study` runs every design of the parameter study ({ref("study")}).""",
    f"""### {NUM["code"]}.4 Performance measures
Turn a series of monthly returns into the numbers in the tables: compound annual growth (CAGR), volatility, Sharpe
ratio, alpha and its t-statistic, beta, drawdowns and more (`metrics`, `performance_table`).
Four functions here are used only by the Streamlit app, not by this notebook: `trailing_returns`, `calendar_returns`,
`drawdown_episodes` and `extra_metrics` (the notebook never asks `performance_table` for its extended measures).""",
]
GLOSSARY = f"""### {NUM["setup"]}.1 Glossary
**Finance terms**
* **Miner (gold miner)**: a listed company that digs gold or silver out of the ground. **Royalty / streaming company**:
  pays miners up front for a share of their future gold or silver, so it owns no mines.
* **GDX**: an exchange-traded fund (ETF) that holds many gold miners. **IEF**: an ETF that holds US government bonds
  with 7 to 10 years left (**Treasuries**). **ETF**: a fund that is bought and sold on a stock exchange like a share.
* **Market cap (market capitalisation)**: the price of one share times the number of shares: the size of the company.
* **Equal weight**: every miner chosen gets the same share of the money.
* **Rebalance**: on fixed dates, buy and sell so that the portfolio goes back to its target shares.
  **Turnover**: how much was bought and sold in a year, as a share of the portfolio.
* **Basis point (bp)**: one hundredth of one percent (0.01%). **Trading cost**: what it costs to buy or sell.
* **Total return**: the price change plus dividends. **Net of costs and fees**: after trading costs and fees were
  taken off.
* **CAGR**: the single yearly growth rate that would give the same final wealth (compound annual growth rate).
* **Volatility**: how much monthly returns jump around (their standard deviation), scaled to a year.
* **Sharpe ratio**: return above the safe rate, per unit of volatility; higher is better. **Risk-free rate**: what a
  safe 3-month US Treasury bill pays.
* **Drawdown**: the fall from the previous peak to a later low. **Maximum drawdown** is the worst such fall.
* **Benchmark**: a simple passive mix that the strategy has to beat to justify itself (here 40% GDX / 60% IEF, see
  {ref("key")}).
* **Alpha**: yearly return left over after removing what the benchmark explains. **Beta**: how strongly the strategy
  moves with the benchmark. **t-stat (t-statistic)**: how large alpha is compared with its noise; above about 2 means
  "unlikely to be luck".
* **Point-in-time**: only information that was known on that date is used. **Look-ahead**: the error of using
  information from the future.
* **In-sample / out-of-sample**: the years used to choose or tune the design / the years kept aside to test it.
* **Stand-in (proxy)**: a similar series used for the months before an ETF existed.
* **Survivorship bias**: using a past list that holds only the companies that still exist today, which flatters
  results. This notebook keeps delisted companies for that reason.

**Reading the code**
* A **function** (`def name(...)`) is a named recipe: you give it inputs and it returns a result.
* **DataFrame / Series**: a table / one column of a table (from the `pandas` library). `.loc[...]` picks rows or
  cells by label.
* A **dictionary** (`{{"a": 1}}`) is a list of label and value pairs. A name in `CAPITALS` is a fixed setting.
* A name that starts with `_` is an internal helper that you can skip. A `#` starts a comment: text for people,
  ignored by the computer.
* **f-string** (`f"... {{x}} ..."`): text with a computed value filled in.
* A few small helpers used only by the notebook (`from_date`, `choice`, `design_view`) are defined in the cell where
  they are first used."""
FOLDED = {"cellView": "form"}   # Colab shows these cells folded under their "#@title" line; one click opens them


WHERE_CODE_LIVES = md("")   # filled in after the list is built, when every section title is known

cells = [
    md(f"""# NovaSBE Bullion & Bond: Strategy Backtest
**2270 Financial Modeling: Group Assignment**

Moodle group: BA · Members: Gonçalo Lopes Vieira (80036), João Miguel Matos (78048), Joana Trindade (78091), Mariana Silva (78419), Philippa Sauer (84984)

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
and market caps (every gold and silver miner since 2000, including delisted ones), kept in the project's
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

**The two kinds of boxes**
* White text boxes (like this one) explain. Grey boxes are *code*: the instructions the computer follows. You do not
  need to understand the code to follow the results. Every result appears just below the code that produced it, and
  a highlighted **Finding** line states it in plain words.
* Some code boxes are folded in Colab and show only a title line; click the title to see the code. The long code
  blocks in {ref("code")} are the "engine room"; the sections after it are the "dashboard".
* To look up a word, use the glossary at the end of {ref("setup")}. To find which code feeds a section, use the table
  "Where each section's code lives" at the end of {ref("code")}.
* Press *Runtime → Run all* once. Do not run cells out of order: later cells use results made by earlier ones.

Interactive app: {APP_URL} · Source code: {REPO_URL}"""),

    md(sec("setup", "Setup") + f"""
**Access to the data.** The data file is downloaded from the project's GitHub repository. The Morningstar data are
licensed for this course project only. If the repository is private, add the read-only token as a Colab secret
before *Run all*: key icon in the left sidebar → *Add new secret* → name `GITHUB_TOKEN`, value = the token →
enable *Notebook access*. The token is never written into the notebook.

**What the next cell does.** It only prepares the session, and you only have to press run; nothing needs changing. It
installs the `yfinance` library. The notebook uses it for the replication on free data ({ref("checks")}), and for the
T-bill rate if that rate is missing from the Morningstar export. It also copies the token from the Colab secret, so
that the data file can be downloaded if the repository is private. When it finishes it prints one line starting
"Environment ready", which gives the `yfinance` version and says whether the token was found. The data file is
always looked for on disk first (in the current folder); only if it is not there is it downloaded from the
repository, and if the repository is private, without the token that download, in {ref("key")}, stops with the message "The repository is private:
set the GITHUB_TOKEN secret"."""),
    code("""#@title Setup: install `yfinance` and read the data token (click to show the code)
import os, subprocess, sys
# Install the yfinance library (pip is Python's installer; -U fetches the newest version). It runs quietly and the
# error text is printed only if the installation failed.
install_result = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-U",
                                 "yfinance>=1.0"], capture_output=True, text=True)
if install_result.returncode:
    print(install_result.stderr)
# The token is a read-only password for the data repository (needed only if it is private). In Colab it is kept in the "Secrets" panel;
# copy it into the environment so the data loader can use it.
if not os.environ.get("GITHUB_TOKEN"):
    try:
        from google.colab import userdata          # Colab secret, see above
        os.environ["GITHUB_TOKEN"] = userdata.get("GITHUB_TOKEN")
    except Exception:
        pass                                        # not in Colab (no Secrets panel): the data file is read from disk
import importlib.metadata as metadata
print(f"Environment ready: yfinance {metadata.version('yfinance')}; data access token "
      f"{'found' if os.environ.get('GITHUB_TOKEN') else 'not set (the data file is read from disk if present)'}.")""",
         metadata=FOLDED),

    md(GLOSSARY),

    md(sec("code", "Strategy and data code") + f"""
The next four code cells, read one after another, are identical to `core.py` in the GitHub repository, which the
Streamlit app imports, so the app and this notebook compute the same numbers. They hold the universe, data loaders,
point-in-time market-cap ranking, backtest and performance measures, in four blocks ({NUM["code"]}.1 to
{NUM["code"]}.4). **You do not need to read them to follow the results:** every function opens with a short
description in plain words (the text in triple quotes under its name). Running them prints nothing. The sample dates
are `START` and `END`."""),
    *[cell for intro, part in zip(CORE_INTROS, CORE_PARTS) for cell in (md(intro), code(part))],
    WHERE_CODE_LIVES,
    md("""**Figure and table style.** One style for every figure, matching the app: each series keeps the same colour
(`SERIES` in the code above), titles state the finding with numbers computed from the results, and figures and
tables are numbered so the prospectus can cite them.

The next cell is presentation only: it sets colours, number formats and table styling, and contains no finance. It is
folded in Colab; you can skip it. Helper names you will see in later cells: `table` and `show` display a numbered,
captioned table (`show` can also add a small note under it); `finding` prints the highlighted line, with a blue bar
at its left, that opens a section; `titled` gives a figure its numbered title and the source line; `num` builds a
number formatter, and `PCT1` (percentage with one decimal) and `RATIO2` (number with two decimals) are ready-made
ones."""),
    code("""#@title Figure and table style: colours, number formats, numbered captions (click to show the code)
import logging
import re
import matplotlib as mpl
import matplotlib.pyplot as plt
from cycler import cycler
from IPython.display import HTML, display
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)    # no "findfont" notices in the output
mpl.rcParams.update(MPL_RC)                  # fonts, grid and axis style shared by every figure (from the code above)
# Lines are drawn in the order and colours of SERIES, so each series always has the same colour.
mpl.rcParams["axes.prop_cycle"] = cycler(color=[SERIES[n][0] for n in SERIES_ORDER])
SOURCE = ("Source: Morningstar Direct, Yahoo Finance; group calculations. Simulated, net of fees and trading costs; "
          "USD, monthly.")                        # the note printed under every figure
# Running numbers for "Figure n." and "Table n.". One-item lists so the functions below can add 1 to them.
_fig_n, _tab_n = [0], [0]

# --- number formats: percentages 1 decimal, ratios and t-stats 2, a real minus sign, an en dash for "missing"
# A hyphen in front of a digit becomes a real minus sign. The pattern finds a "-" directly before a digit when the
# "-" does not follow a letter or a digit, so "-3.2" is changed but a range such as "2010-2017" is not.
_NEG = re.compile("(?<![0-9A-Za-z])-(?=[0-9])")


def minus(text):
    \"\"\"Real minus sign (U+2212) for negative numbers in a text; hyphens in ranges such as 2010-2017 stay.\"\"\"
    return _NEG.sub("\\u2212", str(text))


def cname(name, width=30):
    \"\"\"A shorter company name for charts and tables.

    Drops a 'Shs ... Settlement' tail and an Inc / Ltd / Corp / Co suffix, and cuts names longer than `width`.\"\"\"
    name = re.sub(r"\\s+Shs\\b.*$", "", name)
    for _ in range(3):                                         # up to three times: a name can end "... Co Ltd Inc"
        name = re.sub(r"\\s+(Inc|Ltd|Corp|Limited|Co)\\.?$", "", name)
    return name if len(name) <= width else name[:width - 1] + "…"


def num(dp=2, pct=False, scale=1.0, suffix=""):
    \"\"\"Number formatter with `dp` decimals.

    pct=True shows a fraction as a percentage; scale and suffix serve other units.\"\"\"
    factor = 100 if pct else scale

    def format_value(value):
        if pd.isna(value):
            return "\\u2013"
        text = f"{value * factor:.{dp}f}"
        if float(text) == 0:
            text = text.lstrip("-")                                # no "-0.0"
        return minus(text) + ("%" if pct else suffix)
    return format_value


# Years of: the sample start, the in-sample start, the in-sample end and the sample end.
YEAR_START, YEAR_IN_START, YEAR_IN_END, YEAR_END = (int(date[:4]) for date in (START, STUDY_IN_START, STUDY_SPLIT, END))
# The three periods of the parameter study as (label, first day, last day): before the in-sample period,
# the in-sample period, and after it.
REGIMES = [(f"{YEAR_START}-{YEAR_IN_START - 1}", f"{YEAR_START}-01-01", f"{YEAR_IN_START - 1}-12-31"),
           (f"{YEAR_IN_START}-{YEAR_IN_END}", STUDY_IN_START, STUDY_SPLIT),
           (f"{YEAR_IN_END + 1}-{YEAR_END}", f"{YEAR_IN_END + 1}-01-01", END)]
# Short labels of the same three periods (before, in-sample, after), for example "2000-09", "2010-17", "2018-26".
LABEL_PRE, LABEL_IN, LABEL_OUT = (
    f"{first}-{last % 100:02d}" for first, last in ((YEAR_START, YEAR_IN_START - 1), (YEAR_IN_START, YEAR_IN_END),
                                                    (YEAR_IN_END + 1, YEAR_END)))
# Ready-made formatters: PCT1 = percentage with 1 decimal, RATIO2 = number with 2 decimals, INT0 = whole number.
PCT1, RATIO2, INT0 = num(1, pct=True), num(2), num(0)
BP1 = num(1, scale=1e4, suffix=" bp")                              # a fraction of capital shown in basis points
# How each column of the performance table is shown.
PERF_FMT = {"CAGR": PCT1, "Mean return (ann.)": PCT1, "Ann. volatility": PCT1, "Sharpe ratio": RATIO2,
            "Alpha (ann.)": PCT1, "Alpha t-stat": RATIO2, "Beta": RATIO2, "Tracking error": PCT1,
            "Information ratio": RATIO2, "Max drawdown": PCT1, "Months": INT0}


def sstyle(name):
    \"\"\"Line colour, width, dash style and label of a series for matplotlib; names not in SERIES are grey.\"\"\"
    # SERIES[name] = (light colour, dark colour, dash name, line width, short label)
    light, _, dash, width, short_label = SERIES.get(name, OTHER_SERIES)
    line_style = {"solid": "-", "dash": "--", "dot": ":", "longdash": (0, (8, 3)), "dashdot": "-."}[dash]
    return dict(color=light, lw=width, ls=line_style, label=short_label or name)


def titled(fig, headline, subtitle=None):
    \"\"\"'Figure n. <headline>' as the title, the measure and period as a subtitle, the source underneath.\"\"\"
    _fig_n[0] += 1
    fig.suptitle(minus(f"Figure {_fig_n[0]}. {headline}"), x=0.01, ha="left")
    if subtitle:
        fig.axes[0].set_title(minus(subtitle))
    fig.supxlabel(SOURCE, x=0.01, ha="left", fontsize=7.5, color="#6F6D66")


def end_labels(ax, frame, log=False, values=False):
    \"\"\"Short labels at the right end of each line, pushed apart so they do not overlap.\"\"\"
    final_values = frame.ffill().iloc[-1].sort_values()           # last value of every series, lowest first
    axis_bottom, axis_top = ax.get_ylim()

    def to_axis_scale(value):
        return np.log(value) if log else value                     # on a log axis the gap is measured on the log scale

    # Each label sits at its line's end, or higher if it would be closer than 3.5% of the axis height to the one below.
    min_gap = (to_axis_scale(axis_top) - to_axis_scale(axis_bottom)) * 0.035
    previous_y = -np.inf
    label_y = {}
    for name, value in final_values.items():
        y = max(to_axis_scale(value), previous_y + min_gap)
        label_y[name] = y
        previous_y = y
    for name, y in label_y.items():
        text = sstyle(name)["label"]
        if values:
            text += f"  ${final_values[name]:.1f}"
        y_in_data_units = np.exp(y) if log else y
        weight = "semibold" if name == "Strategy" else "normal"
        ax.annotate(text, xy=(frame.index[-1], y_in_data_units), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color="#1B1B19",
                    fontweight=weight, annotation_clip=False)


# RULE: the thin grey line under table headers. TINT: pale blue background that marks highlighted rows.
# Both are semi-transparent, so they look right in light and dark mode.
RULE = "1px solid rgba(128,128,128,.55)"
TINT = "background-color:rgba(42,120,214,.13)"


def _fmt_for(col, fmt_spec):
    \"\"\"How to show one table column: the formatter given for it (a function or a '{:.1f}' template), otherwise
    whole numbers for integer columns, two decimals for decimal columns and text as it is.\"\"\"
    if fmt_spec is None:                                           # column not listed
        if pd.api.types.is_integer_dtype(col):
            return INT0
        if pd.api.types.is_float_dtype(col):
            return RATIO2
        return None
    if isinstance(fmt_spec, str):                                  # a template such as "{:.1f}"
        def from_template(value):
            return "\\u2013" if pd.isna(value) else minus(fmt_spec.format(value))
        return from_template
    return fmt_spec


def table(df, fmt=None, caption="", bold="Strategy", highlight=(), hide_index=False, text=None):
    \"\"\"A styled table numbered 'Table n.'.
    fmt: maps columns to formatters (num(), PCT1, ...) or format strings.
    bold: the rows to print in bold: one label, a list of labels, or a function that returns True or False.
    highlight: the rows to tint light blue.
    hide_index: leave out the row labels.
    text: the left-aligned columns (default: every text column).\"\"\"
    _tab_n[0] += 1
    df = df.copy()
    df.index = df.index.set_names([None] * df.index.nlevels)      # no stray index-name row
    fmt = fmt or {}
    formatters = {c: _fmt_for(df[c], fmt.get(c)) for c in df.columns}
    # Look of the table: caption on top, small right-aligned numbers, a thin line under the column headers.
    table_look = [
        {"selector": "caption", "props": "caption-side:top;text-align:left;font-weight:600;font-size:12px;"
                                         "padding:0 0 6px 0;white-space:nowrap"},
        {"selector": "th", "props": f"font-size:11.5px;font-weight:600;text-align:right;vertical-align:bottom;"
                                    f"padding:3px 10px;border-bottom:{RULE}"},
        {"selector": "th.row_heading", "props": "text-align:left;font-weight:400;border-bottom:none;"
                                                "vertical-align:top"},
        {"selector": "td", "props": "text-align:right;font-variant-numeric:tabular-nums;font-size:12px;"
                                    "padding:3px 10px;border-bottom:1px solid rgba(128,128,128,.14)"}]
    styled = (df.style.format({c: formatter for c, formatter in formatters.items() if formatter is not None},
                              na_rep="\\u2013")
              .set_caption(f"Table {_tab_n[0]}. {caption}")
              .set_table_styles(table_look))
    if text is None:
        # text columns: Python objects or the pandas string type
        text = [c for c in df.columns if df[c].dtype == object or str(df[c].dtype).startswith(("str", "string"))]

    def header_left_aligned(labels):
        return ["text-align:left !important" if label in text else "" for label in labels]

    if text:
        styled = styled.set_properties(subset=text, **{"text-align": "left !important",
                                                       "font-variant-numeric": "normal"})
        styled = styled.apply_index(header_left_aligned, axis=1)

    def is_bold(label):
        if callable(bold):
            return bold(label)
        if isinstance(bold, (list, set)):
            return label in bold
        return label == bold

    def row_label_weight(labels):
        return ["font-weight:600 !important" if is_bold(label) else "" for label in labels]

    def row_style(row):
        css = ("font-weight:600;" if is_bold(row.name) else "") + (TINT if row.name in highlight else "")
        return [css] * len(row)

    if hide_index:
        styled = styled.hide(axis="index")
    else:
        styled = styled.apply_index(row_label_weight, axis=0)
    return styled.apply(row_style, axis=1)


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
                 f'background:rgba(42,120,214,.09)"><b>Finding.</b> {minus(text)}</div>'))""", metadata=FOLDED),

    md(sec("key", "Key results") + """
The strategy against its benchmark, **40% GDX / 60% IEF**, rebalanced quarterly on the same dates as the strategy.
Strategy results are net of trading costs and the institutional fee; the benchmark is a no-cost reference mix."""),
    code("""# Load the data, run the strategy (40% miners, 10 largest, equal weight, 60% IEF, quarterly) and run the
# benchmarks.
data = load_data(START, END, source=DATA_SOURCE, morningstar_files=MORNINGSTAR_FILES)
uni = data["universe"]                  # one row per candidate company: name, country, metal, royalty flag, ...
mcap = data["mcap"]                     # month-end market caps, one column per company
res = backtest(data, miner_weight=0.40, n=10, bond="IEF", freq="Q", weighting="equal", include_royalty=True)
strat = res["returns"]                  # res is the full result (returns, holdings, weights, turnover, costs)
bench = benchmarks(data, strat.index)   # monthly returns of the comparison mixes and ETFs
rf = data["rf"].reindex(strat.index)    # monthly T-bill (risk-free) return
series = pd.concat([strat, bench], axis=1)
perf = performance_table(series, bench[PRIMARY_BENCH], rf)      # one row of measures per series

# STRATEGY and BENCHMARK: the names of our strategy and of the primary benchmark, used throughout the notebook.
STRATEGY, BENCHMARK = "Strategy", PRIMARY_BENCH
# perf_value("CAGR", STRATEGY) is the strategy's CAGR, read from the performance table.
def perf_value(measure, name):
    return perf.loc[name, measure]
n_years = len(strat) / 12               # length of the sample in years
# turnover: buys + sells in all assets, share of capital a year (the first month only builds the starting portfolio
# and is left out); cost_pa: trading costs a year, share of capital
turnover = res["turnover"].iloc[1:].sum() / n_years
cost_pa = res["cost"].sum() / n_years
finding(f"The strategy compounded at {PCT1(perf_value('CAGR', STRATEGY))} a year against "
        f"{PCT1(perf_value('CAGR', BENCHMARK))} for the benchmark, with "
        f"volatility of {PCT1(perf_value('Ann. volatility', STRATEGY))} against "
        f"{PCT1(perf_value('Ann. volatility', BENCHMARK))}. Sharpe ratio "
        f"{RATIO2(perf_value('Sharpe ratio', STRATEGY))} against {RATIO2(perf_value('Sharpe ratio', BENCHMARK))}; "
        f"alpha {PCT1(perf_value('Alpha (ann.)', STRATEGY))} a "
        f"year (t = {RATIO2(perf_value('Alpha t-stat', STRATEGY))}); "
        f"maximum drawdown {PCT1(perf_value('Max drawdown', STRATEGY))} against "
        f"{PCT1(perf_value('Max drawdown', BENCHMARK))}.")
# Each row: (label, strategy value, benchmark value). The benchmark has no alpha, turnover or costs to show.
key_rows = [
    ("CAGR (compound annual growth)", PCT1(perf_value("CAGR", STRATEGY)), PCT1(perf_value("CAGR", BENCHMARK))),
    ("Volatility (annualized)", PCT1(perf_value("Ann. volatility", STRATEGY)),
     PCT1(perf_value("Ann. volatility", BENCHMARK))),
    ("Sharpe ratio", RATIO2(perf_value("Sharpe ratio", STRATEGY)), RATIO2(perf_value("Sharpe ratio", BENCHMARK))),
    ("Alpha vs benchmark (t-stat)",
     f"{PCT1(perf_value('Alpha (ann.)', STRATEGY))} (t {RATIO2(perf_value('Alpha t-stat', STRATEGY))})", "\\u2013"),
    ("Maximum drawdown", PCT1(perf_value("Max drawdown", STRATEGY)), PCT1(perf_value("Max drawdown", BENCHMARK))),
    ("Turnover (buys + sells, share of capital a year)", PCT1(turnover), "\\u2013"),
    ("Trading costs a year", BP1(cost_pa), "\\u2013")]
key = pd.DataFrame({STRATEGY: [row[1] for row in key_rows], BENCHMARK: [row[2] for row in key_rows]},
                   index=[row[0] for row in key_rows])
# table(): no per-column formats (the values are already text), no bold row, no left-aligned text columns
display(table(key, None, f"Key results, {strat.index[0]:%b %Y} \\u2013 {strat.index[-1]:%b %Y}", bold=None, text=[])
        .set_properties(subset=[STRATEGY], **{"font-weight": "600"}))
small("Strategy: net of trading costs and the 0.08% fund fee (0.20% all-in with the bond ETF's own fee). "
      "Benchmark: investable ETFs (stand-ins before their launch), rebalanced quarterly, no costs modelled, so it has no turnover or cost figure. Alpha: regression of monthly "
      "excess returns on the benchmark's, annualized; t-statistic in brackets.")
# data notes (for example about back-filled values), shown as a bullet list under the table
notes = "".join(f"<li>{v}</li>" for v in data.get("notes", {}).values())
small(f"<b>Data.</b> {data['source'].capitalize()} export, {mcap.notna().any().sum():,} candidate miners; "
      f"monthly returns {strat.index[0]:%b %Y} \\u2013 {strat.index[-1]:%b %Y} ({len(strat)} months), first decision "
      f"at the end of {strat.index[0] - pd.offsets.MonthEnd(1):%b %Y}.<ul style='margin:2px 0'>{notes}</ul>")"""),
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
    code("""# held: one row per quarterly rebalance date, one column per company (1 = held after it, 0 = not).
tickers_by_date = {date: pd.Series(1, index=tickers) for date, tickers in res["holdings"].items()}
held = pd.DataFrame(tickers_by_date).T.reindex(columns=uni.index).fillna(0)
held = held.loc[:, held.sum() > 0]
first_entry = held.apply(lambda column: column[column > 0].index.min())
held = held[first_entry.sort_values().index]                   # columns in order of first entry
fig, ax = plt.subplots(figsize=(10, 0.2 * held.shape[1] + 1.4))
is_royalty = np.array([bool(uni.loc[t, "royalty"]) for t in held.columns])
grid = held.T.values
shading = np.where(is_royalty[:, None] & (grid > 0), 2, grid)  # 0 not held, 1 held, 2 royalty held
ax.imshow(shading, aspect="auto", interpolation="nearest", vmin=0, vmax=2,
          cmap=mpl.colors.ListedColormap(["#F0EFEC", SERIES["Strategy"][0], SEQUENTIAL[-1]]))
ax.legend(handles=[mpl.patches.Patch(color=SERIES["Strategy"][0], label="Mining company"),
                   mpl.patches.Patch(color=SEQUENTIAL[-1], label="Royalty / streaming")], loc="lower left", fontsize=8)
ax.set_yticks(range(held.shape[1]), [cname(uni.loc[t, "name"]) for t in held.columns], fontsize=7.5)
# x-axis ticks: December of every fifth year
tick_positions = [i for i, date in enumerate(held.index) if date.month == 12 and date.year % 5 == 0]
ax.set_xticks(tick_positions, [held.index[i].year for i in tick_positions])
ax.grid(False)
# Companies held in over 90% of quarters, most often held first (ties keep the order of first entry)
share_held = held.mean().sort_values(ascending=False, kind="stable")
almost_always_held = [uni.loc[t, "name"] for t in share_held.index if share_held[t] > 0.9]
top_two_always = len(almost_always_held) >= 2 and (share_held.iloc[:2] == 1).all()
how_often = "in every quarter" if top_two_always else "in almost every quarter"
finding(f"{held.shape[1]} different miners entered the top 10 over {len(held)} quarterly rebalances" +
        (f"; {' and '.join(almost_always_held[:2])} were held {how_often}." if almost_always_held else "."))
titled(fig, f"{held.shape[1]} miners were in the top 10 at some point" +
       (f"; {' and '.join(almost_always_held[:2])} {'throughout' if top_two_always else 'almost throughout'}"
        if almost_always_held else ""),
       "Holdings after each quarterly rebalance (coloured = held), in order of first entry")
plt.show()
quarters_held = held.sum()
# one row per miner ever held
most_held = pd.DataFrame({"HQ": [uni.loc[t, "country"] for t in held.columns],
                          "Quarters held": quarters_held.astype(int).values,
                          "Share of quarters": (quarters_held / len(held)).values,
                          "First held": [held.index[held[t] > 0][0].strftime("%b %Y") for t in held.columns],
                          "Last held": [held.index[held[t] > 0][-1].strftime("%b %Y") for t in held.columns]},
                         index=[cname(uni.loc[t, "name"]) for t in held.columns])
show(most_held.sort_values("Quarters held", ascending=False).head(10), {"Share of quarters": PCT1},
     f"The ten miners held in the most quarters (of {len(held)} rebalances)", bold=None)"""),

    md(f"### {NUM['portfolio']}.2 Current holdings"),
    code("""# last_rebalance: date of the last rebalance; held_now: the miners bought then;
# weights_now: the weights that take effect after it
last_rebalance = max(res["holdings"])
held_now = res["holdings"][last_rebalance]
monthly_weights = res["weights"]
first_month_after = monthly_weights.index[monthly_weights.index > last_rebalance][0]
weights_now = monthly_weights.loc[first_month_after]
now = pd.DataFrame({
    "Company": [uni.loc[t, "name"] for t in held_now], "HQ": [uni.loc[t, "country"] for t in held_now],
    "Metal": [uni.loc[t, "metal"] for t in held_now],
    "Type": ["Royalty / streaming" if uni.loc[t, "royalty"] else "Mining company" for t in held_now],
    "Market cap ($bn)": [mcap.loc[last_rebalance, t] / 1e9 for t in held_now],
    "Weight": [weights_now[t] for t in held_now]}).sort_values("Market cap ($bn)", ascending=False)
now.index = range(1, len(now) + 1)
# the two rows below list: Company, HQ, Metal, Type, Market cap, Weight (the column order of the table)
now.loc["IEF"] = ["iShares 7-10 Year Treasury ETF", "United States", "", "Treasury ETF", np.nan, weights_now["IEF"]]
now.loc["Total"] = ["", "", "", "", np.nan, now["Weight"].sum()]
finding(f"After the {last_rebalance:%d %b %Y} rebalance the simulated portfolio holds the {len(held_now)} largest "
        f"developed-market miners at {PCT1(weights_now[held_now].mean())} each "
        f"({PCT1(weights_now[held_now].sum())} in total) and {PCT1(weights_now['IEF'])} in IEF. "
        f"Together they are worth ${now['Market cap ($bn)'].sum():,.0f}bn; the largest is {now['Company'].iloc[0]}.")
show(now, {"Market cap ($bn)": num(1), "Weight": PCT1}, f"Portfolio after the {last_rebalance:%d %b %Y} rebalance "
     f"(simulated)", bold="Total")
small("Weights are those set at the rebalance; they drift with returns until the next one. Market cap: Morningstar, "
      "USD, at the rebalance date.")"""),

    md(f"### {NUM['portfolio']}.3 Concentration"),
    code("""weights_by_month = res["weights"]
# miner_weights: each month's weight of every miner as a share of total capital (bonds excluded)
miner_weights = weights_by_month[[c for c in weights_by_month.columns if c in uni.index]]
miner_sleeve = miner_weights.sum(axis=1)                           # the total miner weight that month (about 40%)
# each month's miner weights, largest first (negating before and after sorting reverses the order)
sorted_weights = -np.sort(-miner_weights.to_numpy(), axis=1)
top5 = sorted_weights[:, :5].sum(axis=1)
conc = pd.DataFrame({"Largest miner": sorted_weights[:, 0], "Top 5 holdings": top5,
                     "Top 5, share of miner sleeve": top5 / miner_sleeve.to_numpy(),
                     # inverse of the sum of squared shares: 10 when 10 miners are equally weighted
                     "Effective number of miners":
                         1 / (miner_weights.div(miner_sleeve, axis=0) ** 2).sum(axis=1).to_numpy(),
                     "Miners held": (miner_weights > 0).sum(axis=1).to_numpy()}, index=weights_by_month.index)
target = miner_weights.iloc[0].max()                                 # equal weight at a rebalance
# average / maximum of each concentration measure inside each period, plus the full sample
by_period = {}
for label, start, end in REGIMES + [("Full sample", conc.index[0], END)]:
    period = conc.loc[start:end]
    by_period[label] = {"Largest miner, average": period["Largest miner"].mean(),
                        "Largest miner, maximum": period["Largest miner"].max(),
                        "Top 5, share of miner sleeve": period["Top 5, share of miner sleeve"].mean(),
                        "Effective number of miners": period["Effective number of miners"].mean(),
                        "Miners held": period["Miners held"].mean()}
finding(f"The largest miner position averaged {PCT1(conc['Largest miner'].mean())} of capital and peaked at "
        f"{PCT1(conc['Largest miner'].max())}; the equal-weight target is {PCT1(target)}. The five largest holdings "
        f"averaged {PCT1(conc['Top 5, share of miner sleeve'].mean())} of the miner sleeve "
        f"(equal weight would give 50.0%), and the portfolio behaved like "
        f"{conc['Effective number of miners'].mean():.1f} equally weighted miners.")
show(pd.DataFrame(by_period).T, {"Largest miner, average": PCT1, "Largest miner, maximum": PCT1,
                                 "Top 5, share of miner sleeve": PCT1, "Effective number of miners": num(1),
                                 "Miners held": num(1)},
     "Portfolio concentration by period (month-start weights, after any rebalance)", bold="Full sample")
small("Largest miner and top-5 holdings are shares of total capital except where stated; the 60% Treasury sleeve is a "
      "separate, diversified position (many bond issues). Effective number of miners = "
      "1 / sum of squared weights within the miner sleeve (10 for equal weights); weights drift between rebalances.")
fig, ax = plt.subplots(figsize=(10, 3.4))
line_style = sstyle("Strategy")
line_style["lw"] = 1.3                                              # thinner line than the default
ax.plot(conc.index, conc["Largest miner"], **line_style)
ax.axhline(target, color="#6F6D66", lw=1, ls="--")
ax.annotate(f"equal-weight target {PCT1(target)}", (conc.index[-1], target), xytext=(6, 0), textcoords="offset points",
            va="center", fontsize=8.5, color="#52514E", annotation_clip=False)
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0, decimals=0))
ax.set_ylim(0, 0.08)                                                # fixed scale from 0% to 8% of capital
ax.set_xlim(conc.index[0], conc.index[-1])
ax.margins(x=0)
titled(fig, f"Drift between rebalances lifts the largest miner position to at most "
            f"{PCT1(conc['Largest miner'].max())} of capital",
       "Largest miner position, share of total capital (month-start weights)")
plt.show()"""),

    md(sec("growth", "Cumulative performance (all series start at 1)")),
    code("""wealth = cumulative(series)           # value of 1 invested at the start (every series starts at 1)
fig, ax = plt.subplots(figsize=(10, 4.6))
# Faint bands: the three periods of the parameter study, alternating light grey and white, each labelled at its centre.
for band_number, (label, first_day, last_day) in enumerate(REGIMES):
    start, end = pd.Timestamp(first_day), pd.Timestamp(last_day)
    ax.axvspan(start, end, color="#F0EFEC" if band_number % 2 == 0 else "white", zorder=0, lw=0)
    ax.text(start + (end - start) / 2, 0.985, label, transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=8, color="#6F6D66")
for column in reversed(wealth.columns):               # Strategy drawn last, on top
    ax.plot(wealth.index, wealth[column], **sstyle(column))
ax.set_yscale("log")                                  # equal vertical distances mean equal percentage changes
ax.yaxis.set_major_locator(mpl.ticker.FixedLocator([0.5, 1, 2, 4, 8, 16, 32]))


def dollar_label(value, position):
    return f"${value:g}"


ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(dollar_label))
ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
ax.tick_params(axis="y", which="minor", length=0)
ax.set_xlim(wealth.index[0], wealth.index[-1])
ax.margins(x=0)
end_labels(ax, wealth, log=True, values=True)
final_values = wealth.ffill().iloc[-1]
# the series names below are the ones in SERIES
finding(f"$1 invested at the end of {wealth.index[0]:%b %Y} grew to ${final_values['Strategy']:.2f} in the strategy, against "
        f"${final_values[PRIMARY_BENCH]:.2f} in the benchmark, ${final_values['GDX (VanEck Gold Miners)']:.2f} in GDX "
        f"and ${final_values['Gold (GLD; LBMA gold before 2004)']:.2f} in gold.")
titled(fig, f"$1 grew to ${wealth['Strategy'].iloc[-1]:.2f} in the strategy and "
            f"${wealth[PRIMARY_BENCH].iloc[-1]:.2f} in its benchmark",
       f"Growth of $1, log scale, {wealth.index[0]:%b %Y} – {wealth.index[-1]:%b %Y} (the peer fund from its launch)")
plt.show()
ends = pd.DataFrame({"Starts": [series[c].first_valid_index().strftime("%b %Y") for c in series.columns],
                     "Value of $1 at end ($)": final_values.values}, index=series.columns)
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
    code("""cagr_gap = perf.loc[STRATEGY, "CAGR"] - perf.loc[BENCHMARK, "CAGR"]
strategy_sharpe = perf.loc[STRATEGY, "Sharpe ratio"]
# series whose Sharpe ratio is higher than the strategy's (sstyle(...)["label"] is the short chart label)
higher_sharpe = [sstyle(name)["label"] for name in perf.index if perf.loc[name, "Sharpe ratio"] > strategy_sharpe]
direction = "above" if cagr_gap > 0 else "below"
sharpe_note = f" Higher Sharpe ratios in this sample: {', '.join(higher_sharpe)}." if higher_sharpe else ""
finding(f"Compound return was {PCT1(abs(cagr_gap))} a year {direction} the benchmark's "
        f"({PCT1(perf.loc[STRATEGY, 'CAGR'])} against {PCT1(perf.loc[BENCHMARK, 'CAGR'])}); Sharpe ratio "
        f"{RATIO2(perf.loc[STRATEGY, 'Sharpe ratio'])} against {RATIO2(perf.loc[BENCHMARK, 'Sharpe ratio'])}, "
        f"information ratio {RATIO2(perf.loc[STRATEGY, 'Information ratio'])}." + sharpe_note)
show(perf, PERF_FMT, f"Performance measures, {strat.index[0]:%b %Y} – {strat.index[-1]:%b %Y} "
                     f"(relative measures against {PRIMARY_BENCH})")"""),
    code("""# Four small charts side by side, one per measure; each series is a dot on its own row with its value.
fig, axes = plt.subplots(1, 4, figsize=(11, 3.4), sharey=True)
order = list(perf.index)[::-1]                          # reversed so the first series is drawn at the top
measures = [("CAGR", PCT1), ("Ann. volatility", PCT1), ("Sharpe ratio", RATIO2), ("Max drawdown", PCT1)]
for ax, (measure, show_value) in zip(axes, measures):
    for row, name in enumerate(order):
        value = perf.loc[name, measure]
        # the strategy and its benchmark keep their colours; all other series are grey
        dot_colour = SERIES[name][0] if name in ("Strategy", PRIMARY_BENCH) else "#B9B7AF"
        dot_size = 46 if name == "Strategy" else 30
        label_offset = 6 if value >= 0 else -6
        label_side = "left" if value >= 0 else "right"
        ax.plot([0, value], [row, row], color="#ECEBE5", lw=1, zorder=1)
        ax.scatter(value, row, s=dot_size, color=dot_colour, zorder=2)
        ax.annotate(show_value(value), (value, row), xytext=(label_offset, 0), textcoords="offset points",
                    va="center", ha=label_side, fontsize=7.5, color="#52514E")
    ax.set_title(measure)
    ax.grid(False)
    ax.set_xticks([])
    left, right = ax.get_xlim()
    room = 0.12 * (right - left) if measure == "Max drawdown" else 0     # room on the left for the longer labels
    ax.set_xlim(left - room, right)
axes[0].set_yticks(range(len(order)), [sstyle(name)["label"] for name in order])
titled(fig, f"Strategy against benchmark: CAGR {PCT1(perf.loc[STRATEGY, 'CAGR'])} vs "
            f"{PCT1(perf.loc[BENCHMARK, 'CAGR'])}, volatility "
            f"{PCT1(perf.loc[STRATEGY, 'Ann. volatility'])} vs {PCT1(perf.loc[BENCHMARK, 'Ann. volatility'])}, Sharpe "
            f"{RATIO2(perf.loc[STRATEGY, 'Sharpe ratio'])} vs {RATIO2(perf.loc[BENCHMARK, 'Sharpe ratio'])}")
plt.show()"""),

    md(sec("regime", "Returns by regime") + f"""
The three periods are those of the parameter study ({ref("study")}): 2000-2009 was not seen until the design was
fixed, 2010-2017 is the study's in-sample period and 2018-{END_YEAR} its second out-of-sample period. Alpha and its
t-statistic are measured against 40% GDX / 60% IEF inside each period."""),
    code("""# For each period (the three study periods plus the full sample) keep only the months inside it, then
# work out the usual statistics for the strategy and for the benchmark.
periods = REGIMES + [("Full sample", START, END)]
results_by_period = {}
for period, first_day, last_day in periods:
    in_period = (strat.index >= first_day) & (strat.index <= last_day)       # True for the months inside the period
    for name, returns in [(STRATEGY, strat), (BENCHMARK, bench[BENCHMARK])]:
        results_by_period[(period, name)] = metrics(returns[in_period], bench[BENCHMARK][in_period], rf[in_period])
regime = pd.DataFrame(results_by_period).T[["CAGR", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat",
                                            "Max drawdown", "Months"]]
for row in regime.index:                                         # a row label is a pair: (period, series name)
    if row[1] == BENCHMARK:                                      # the benchmark has no alpha against itself
        regime.loc[row, ["Alpha (ann.)", "Alpha t-stat"]] = np.nan
cagr_texts, tstat_texts, cagr_gaps = [], [], []
for period, _, _ in REGIMES:
    strategy_cagr = regime.loc[(period, STRATEGY), "CAGR"]
    benchmark_cagr = regime.loc[(period, BENCHMARK), "CAGR"]
    cagr_texts.append(f"{period} {PCT1(strategy_cagr)} against {PCT1(benchmark_cagr)}")
    tstat_texts.append(f"{RATIO2(regime.loc[(period, STRATEGY), 'Alpha t-stat'])} in {period}")
    cagr_gaps.append(strategy_cagr - benchmark_cagr)
finding("Compound return, strategy against benchmark: " + "; ".join(cagr_texts) +
        ". Alpha t-statistic: " + ", ".join(tstat_texts) + ".")
show(regime, PERF_FMT, "Strategy and benchmark by period",
     bold=lambda r: r == STRATEGY or (isinstance(r, tuple) and r[1] == STRATEGY))
fig, ax = plt.subplots(figsize=(10, 3.6))
show_series = [STRATEGY, BENCHMARK, "GDX (VanEck Gold Miners)", "Gold (GLD; LBMA gold before 2004)"]
period_names = [period for period, _, _ in periods]
bar_width = 0.2
for position, name in enumerate(show_series):
    cagrs = []
    for period, first_day, last_day in periods:
        in_period = (series.index >= first_day) & (series.index <= last_day)
        cagrs.append(metrics(series[name][in_period], bench[BENCHMARK][in_period], rf[in_period])["CAGR"])
    bar_x = np.arange(len(period_names)) + (position - 1.5) * bar_width    # the four bars of a period sit side by side
    ax.bar(bar_x, cagrs, bar_width * 0.92, color=sstyle(name)["color"], label=sstyle(name)["label"])
    for x, cagr in zip(bar_x, cagrs):
        ax.annotate(minus(f"{cagr * 100:.1f}"), (x, cagr), xytext=(0, 3 if cagr >= 0 else -9),
                    textcoords="offset points", ha="center", fontsize=7.5, color="#52514E")
ax.axhline(0, color="#C3C2B7", lw=0.8)
y_low, y_high = ax.get_ylim()
ax.set_ylim(y_low, y_high + 0.05)                                # room for the legend
ax.set_xticks(range(len(period_names)), period_names); ax.grid(False)
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0, decimals=0)); ax.legend(ncol=4)
titled(fig, "Strategy minus benchmark compound return: " + ", ".join(
    f"{gap * 100:+.1f} pt in {period}" for gap, (period, _, _) in zip(cagr_gaps, REGIMES)),
    "Compound annual growth rate by period")
plt.show()"""),

    md(sec("risk", "Drawdowns, turnover and transaction costs")),
    code("""# Drawdown: how far each series stands below its highest value so far (0% = at a new high).
drawdown = drawdown_series(series)
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.fill_between(drawdown.index, drawdown["Strategy"], 0, color=SERIES["Strategy"][0], alpha=0.16, lw=0)
for column in [PRIMARY_BENCH, "GDX (VanEck Gold Miners)", "Strategy"]:   # the legend gives each series' deepest fall
    style = sstyle(column)
    deepest_fall = drawdown[column].min()
    trough = drawdown[column].idxmin()
    legend_text = f"{style['label']}: {PCT1(deepest_fall)} in {trough:%b %Y}"
    ax.plot(drawdown.index, drawdown[column], **{**style, "label": legend_text})
    ax.scatter([trough], [deepest_fall], s=20, color=style["color"], zorder=3)
ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0)); ax.legend(loc="lower left", title="Deepest fall",
                                                                         alignment="left")
ax.set_xlim(drawdown.index[0], drawdown.index[-1]); ax.margins(x=0)
finding(f"The strategy's deepest fall was {PCT1(drawdown['Strategy'].min())} "
        f"(trough {drawdown['Strategy'].idxmin():%b %Y}), against "
        f"{PCT1(drawdown[PRIMARY_BENCH].min())} for the benchmark and "
        f"{PCT1(drawdown['GDX (VanEck Gold Miners)'].min())} for GDX. "
        f"Trading costs average {BP1(cost_pa)} a year; the fund fee is {BP1(MGMT_FEE)} a year "
        "(0.20% all-in with the bond ETF's fee and trading).")
titled(fig, f"The deepest fall was {drawdown['Strategy'].min():.1%}, against {drawdown[PRIMARY_BENCH].min():.1%} "
            f"for the benchmark and {drawdown['GDX (VanEck Gold Miners)'].min():.1%} for GDX",
       "Drawdown from the previous peak")
plt.show()
# Turnover and trading cost a year, as a share of capital: `turnover` and `cost_pa` come from the main-run cell above.
small(f"<b>Turnover</b> (buys + sells in all assets, including the bond ETF): {PCT1(turnover)} of "
      f"capital a year (one-way about {PCT1(turnover / 2)}). <b>Average trading cost:</b> "
      f"{BP1(cost_pa)} of capital a year.")"""),
    code("""# Fund fee a year for each share class; every other setting stays at the base case.
fee_labels = {0.0: "No fund fee", 0.0008: "0.08% (institutional, 0.20% all-in, base case)",
              0.0018: "0.18% (standard, 0.30% all-in)", 0.0033: "0.33% (retail, 0.45% all-in)",
              0.0051: "0.51% (GDX's expense ratio)"}
fee_rows = {}
for fee, label in fee_labels.items():
    stats = metrics(backtest(data, fee_pa=fee)["returns"], bench[PRIMARY_BENCH], rf)
    fee_rows[label] = {stat: stats[stat] for stat in ["CAGR", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat"]}
show(pd.DataFrame(fee_rows).T, PERF_FMT, "Sensitivity to the fund fee (trading costs at the base case)",
     bold=fee_labels[0.0008])"""),
    code("""# Trading cost per trade in basis points (1 bp = 0.01%) for (US shares, non-US shares, Treasury ETF).
cost_cases = {"No costs": (0, 0, 0), "Institutional (base)": (5, 15, 1),
              "2x institutional": (10, 30, 2), "Retail-style": (20, 60, 5)}
FREQ_NAMES = {"M": "Monthly", "Q": "Quarterly", "A": "Annual"}
cost_rows = {}
for name, (us_bp, intl_bp, etf_bp) in cost_cases.items():
    for freq in ["M", "Q", "A"]:
        out = backtest(data, freq=freq, cost_us_bps=us_bp, cost_intl_bps=intl_bp, cost_etf_bps=etf_bp)
        bench_same_schedule = benchmarks(data, out["returns"].index, freq)[PRIMARY_BENCH]
        stats = metrics(out["returns"], bench_same_schedule, rf)
        cost_rows[(name, FREQ_NAMES[freq])] = {
            "CAGR": stats["CAGR"], "Sharpe ratio": stats["Sharpe ratio"], "Alpha (ann.)": stats["Alpha (ann.)"],
            "Information ratio": stats["Information ratio"], "Trading cost a year": out["cost"].sum() / n_years}
show(pd.DataFrame(cost_rows).T, {**PERF_FMT, "Trading cost a year": BP1},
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
    code("""# Each entry changes ONE setting of the default strategy. Left: the row label in the table.
# Right: the changed settings (options of backtest()); an empty {} means no change, the default strategy itself.
variants = {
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
robust_rows = {}
for name, settings in variants.items():
    returns = backtest(data, **settings)["returns"]
    # the benchmark mix is rebalanced on the variant's schedule
    if "freq" in settings:
        bench_variant = benchmarks(data, returns.index, settings["freq"])[PRIMARY_BENCH]
    else:
        bench_variant = bench[PRIMARY_BENCH]
    stats = metrics(returns, bench_variant, rf)
    robust_rows[name] = {stat: stats[stat] for stat in ["CAGR", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)",
                                                        "Beta", "Information ratio", "Max drawdown"]}
robust_table = pd.DataFrame(robust_rows).T
finding(f"Across the {len(robust_table)} variants CAGR ranges from {PCT1(robust_table['CAGR'].min())} to "
        f"{PCT1(robust_table['CAGR'].max())} and the "
        f"Sharpe ratio from {RATIO2(robust_table['Sharpe ratio'].min())} to "
        f"{RATIO2(robust_table['Sharpe ratio'].max())}; alpha against the "
        f"benchmark is positive in {int((robust_table['Alpha (ann.)'] > 0).sum())} of {len(robust_table)}.")
show(robust_table, PERF_FMT, "One assumption changed at a time, all others at the default",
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
    code("""# One row per design (720 in all): Sharpe ratio, alpha t-stat and rank in each period.
# in = STUDY_IN_START..STUDY_SPLIT; out = after STUDY_SPLIT; pre = before STUDY_IN_START
study = param_study(data)
for period in ["out", "pre"]:       # param_study already gives rank_in; here 1 = highest Sharpe ratio in that period
    study[f"rank_{period}"] = study[f"sharpe_{period}"].rank(ascending=False, method="first").astype(int)
params = ["miner_weight", "n", "weighting", "markets", "include_silver", "include_royalty"]
is_default = ((study["weighting"] == "equal") & (study["markets"] == "developed")
              & study["include_silver"] & study["include_royalty"])
our_design = study[is_default & (study["miner_weight"].round(2) == 0.4) & (study["n"] == 10)].iloc[0]


def rank_correlation(period_a, period_b):
    \"\"\"How alike two periods rank the designs by Sharpe ratio: +1 same order, 0 unrelated, -1 reversed.\"\"\"
    return study[f"sharpe_{period_a}"].corr(study[f"sharpe_{period_b}"], method="spearman")


# The t-statistic the best design must beat when 720 designs are tested (one-sided 5% test, Bonferroni, exact t).
bonferroni_t_bar = t_critical(len(strat), 0.05, tests=len(study), two_sided=False)
finding(f"Design rankings are unstable across periods: the Sharpe-ratio rank correlation is "
        f"{rank_correlation('in', 'out'):+.2f} between {LABEL_IN} and {LABEL_OUT} and "
        f"{rank_correlation('in', 'pre'):+.2f} between {LABEL_IN} and {LABEL_PRE}. "
        f"Our design ranks {int(our_design['rank_in'])}, {int(our_design['rank_out'])} and "
        f"{int(our_design['rank_pre'])} of {len(study)} in {LABEL_IN}, {LABEL_OUT} and {LABEL_PRE}. "
        f"The best full-sample alpha t-stat of any design is {study['tstat_full'].max():.2f}, below the "
        f"multiple-testing bar of {bonferroni_t_bar:.2f}.")
# Heat maps: one panel per period, showing the Sharpe ratio of every design with equal weight, developed HQ,
# silver and royalty included (rows = number of miners N, columns = share of capital in miners).
panels = [("sharpe_full", "Full sample"), ("sharpe_in", f"In-sample {LABEL_IN}"),
          ("sharpe_out", f"Out-of-sample {LABEL_OUT}"), ("sharpe_pre", LABEL_PRE)]
grids = {column: study[is_default].pivot(index="n", columns="miner_weight", values=column) for column, _ in panels}
scale_min = min(np.nanmin(grid.values) for grid in grids.values())
scale_max = max(np.nanmax(grid.values) for grid in grids.values())
cmap = mpl.colors.LinearSegmentedColormap.from_list("seq", SEQUENTIAL)
fig, axes = plt.subplots(1, 4, figsize=(11, 3.3), sharey=True)
for ax, (column, title) in zip(axes, panels):
    grid = grids[column]
    # one colour scale for all periods
    image = ax.imshow(grid.values, cmap=cmap, aspect="auto", vmin=scale_min, vmax=scale_max)
    ax.set_xticks(range(grid.shape[1]), [f"{share * 100:.0f}" for share in grid.columns], fontsize=7.5)
    ax.set_yticks(range(grid.shape[0]), grid.index); ax.grid(False); ax.set_title(title)
    for grid_row in range(grid.shape[0]):                      # write each Sharpe ratio in its square
        for grid_col in range(grid.shape[1]):
            ax.text(grid_col, grid_row, minus(f"{grid.values[grid_row, grid_col]:.2f}"), ha="center", va="center",
                    fontsize=6.5,
                    color="white" if grid.values[grid_row, grid_col] > (scale_min + scale_max) / 2 else "#1B1B19")
    # outline our design (N = 10, 40%): its row and column position in the grid
    our_row = list(grid.index).index(10)
    our_col = [round(share, 2) for share in grid.columns].index(0.4)
    ax.add_patch(plt.Rectangle((our_col - 0.5, our_row - 0.5), 1, 1, fill=False, lw=1.8, ec="#1B1B19"))
    ax.set_xlabel("Share of capital in miners, %")
axes[0].set_ylabel("Number of miners (N)")
# stack() turns a grid into one list of (N, share) pairs; idxmax()[1] is the share of the highest Sharpe ratio
best_share = {column: grids[column].stack().idxmax()[1] for column, _ in panels}
titled(fig, f"The best share in miners is {best_share['sharpe_in']:.0%} in {LABEL_IN}, "
            f"{best_share['sharpe_out']:.0%} in {LABEL_OUT} and "
            f"{best_share['sharpe_pre']:.0%} in {LABEL_PRE} (our design outlined)")
fig.colorbar(image, ax=axes, shrink=0.8, pad=0.01); plt.show()
small("Sharpe ratio of every design with equal weight, developed HQ, silver and royalty included, in four periods. "
      "The colour scale is the same in every panel.")

# Plain-English names for the six design choices, used as row headings in the study tables.
DIMENSION_LABELS = {"miner_weight": "Share of capital in miners", "n": "Number of miners (N)",
                    "weighting": "Weighting", "markets": "HQ markets", "include_silver": "Silver miners",
                    "include_royalty": "Royalty companies"}
# Plain-English names for the values of each choice (the miner share and N are shown as numbers instead).
CHOICE_LABELS = {"weighting": {"equal": "Equal", "mcap": "Market cap"},
                 "markets": {"developed": "Developed only", "all": "All markets"},
                 "include_silver": {True: "Included", False: "Excluded"},
                 "include_royalty": {True: "Included", False: "Excluded"}}
# Short column headings for the tables that list individual designs (e.g. "rank_in" is shown as "Rank <period>").
DESIGN_COLUMN_NAMES = {"miner_weight": "Miners", "n": "N", "weighting": "Weighting", "markets": "HQ",
                       "include_silver": "Silver", "include_royalty": "Royalty", "rank_in": f"Rank {LABEL_IN}",
                       "rank_out": f"Rank {LABEL_OUT}", "rank_pre": f"Rank {LABEL_PRE}",
                       "sharpe_in": f"Sharpe {LABEL_IN}", "sharpe_out": f"Sharpe {LABEL_OUT}",
                       "sharpe_pre": f"Sharpe {LABEL_PRE}", "sharpe_full": "Sharpe full",
                       "tstat_in": f"t-stat {LABEL_IN}", "tstat_out": f"t-stat {LABEL_OUT}",
                       "tstat_pre": f"t-stat {LABEL_PRE}", "tstat_full": "t-stat full"}
# How each of those columns is printed: miner share as a percentage, ranks as whole numbers, Sharpe ratios and
# t-stats with two decimals.
rank_columns = [name for name in DESIGN_COLUMN_NAMES.values() if name.startswith("Rank")]
score_columns = [name for name in DESIGN_COLUMN_NAMES.values() if name.startswith(("Sharpe", "t-stat"))]
DESIGN_COLUMN_FORMATS = {"Miners": num(0, pct=True), "N": INT0,
                         **{name: INT0 for name in rank_columns}, **{name: RATIO2 for name in score_columns}}


def choice(dimension, value):
    \"\"\"Return the text shown for one value of one design choice.

    The miner share is shown as a percentage (0.4 -> "40%"). Words such as "equal" or True are translated with
    CHOICE_LABELS. Any other value (such as N = 10) is simply printed.\"\"\"
    if dimension == "miner_weight":
        return f"{value:.0%}"
    if dimension in CHOICE_LABELS:
        return str(CHOICE_LABELS[dimension][value])
    return str(value)


def design_view(designs):
    \"\"\"Return a copy of a table of designs with readable words instead of codes, ready to display.

    "equal" becomes "Equal", True becomes "Yes", and the columns get their short headings.\"\"\"
    view = designs.copy()
    view["weighting"] = view["weighting"].map(CHOICE_LABELS["weighting"])
    view["markets"] = view["markets"].map(CHOICE_LABELS["markets"])
    for column in ("include_silver", "include_royalty"):
        view[column] = np.where(view[column], "Yes", "No")      # True/False -> Yes/No
    return view.rename(columns=DESIGN_COLUMN_NAMES)"""),
    code("""PERIOD_NAMES = {"sharpe_full": "Full sample", "sharpe_in": f"In-sample {LABEL_IN}",
                "sharpe_out": f"Out-of-sample {LABEL_OUT}", "sharpe_pre": LABEL_PRE}
# Average Sharpe ratio of all the designs that share one choice (e.g. all designs with N = 10), in each period.
average_sharpe_rows = []
for param in params:
    averages_by_choice = study.groupby(param)[list(PERIOD_NAMES)].mean()
    for choice_value, averages in averages_by_choice.iterrows():
        average_sharpe_rows.append({"Dimension": DIMENSION_LABELS[param], "Choice": choice(param, choice_value),
                                    **dict(zip(PERIOD_NAMES.values(), averages))})
show(pd.DataFrame(average_sharpe_rows).set_index(["Dimension", "Choice"]),
     {name: RATIO2 for name in PERIOD_NAMES.values()}, "Average Sharpe ratio by design choice", bold=None)"""),
    code("""top = study.sort_values("rank_in").head(10)
show(design_view(top[params + ["rank_in", "sharpe_in", "rank_out", "sharpe_out", "rank_pre", "sharpe_pre",
                               "sharpe_full"]]),
     DESIGN_COLUMN_FORMATS,
     f"The ten designs with the highest in-sample Sharpe ratio ({LABEL_IN}) and their ranks out of sample",
     bold=None, hide_index=True)
small(f"<b>Rank correlation of the Sharpe ratio across {len(study)} designs (Spearman):</b> {LABEL_IN} vs {LABEL_OUT} "
      f"{rank_correlation('in', 'out'):+.2f}; {LABEL_IN} vs {LABEL_PRE} {rank_correlation('in', 'pre'):+.2f}; "
      f"{LABEL_OUT} vs {LABEL_PRE} {rank_correlation('out', 'pre'):+.2f}. "
      f"<b>Our design</b> (40%, N = 10, equal weight, developed HQ, silver and royalty included) ranks "
      f"{int(our_design['rank_in'])} in {LABEL_IN}, {int(our_design['rank_out'])} in {LABEL_OUT} and "
      f"{int(our_design['rank_pre'])} in {LABEL_PRE}, "
      f"of {len(study)}.")"""),
    md("""**Ranking by alpha t-stat instead of Sharpe.** The Sharpe ratio rewards a higher miner share in good gold
years; the alpha t-stat (from the regression on 40% GDX / 60% IEF) measures return beyond that exposure, scaled by
its noise. Below: how persistent each ranking is, where our design ranks, and the designs that rank in the
**better half in all three periods** under each measure, sorted by their worst rank."""),
    code("""ours = our_design.name                 # the row label of our design in the study table
THREE_PERIODS = ("in", "out", "pre")
persistence = {}
for metric, label in [("sharpe", "Sharpe ratio"), ("tstat", "Alpha t-stat")]:
    ranks = {period: study[f"{metric}_{period}"].rank(ascending=False, method="first") for period in THREE_PERIODS}
    persistence[label] = {
        f"Spearman in vs out ({LABEL_OUT})": study[f"{metric}_in"].corr(study[f"{metric}_out"], method="spearman"),
        f"Spearman in vs pre ({LABEL_PRE})": study[f"{metric}_in"].corr(study[f"{metric}_pre"], method="spearman"),
        "Designs above median in all three": len(above_median_both(study, metric, THREE_PERIODS)),
        **{f"Our design: rank {period}": int(ranks[period][ours]) for period in THREE_PERIODS},
        **{f"Our design: {label} {period}": study.loc[ours, f"{metric}_{period}"] for period in THREE_PERIODS}}
# Text note first, then the table (the order of the output).
small(f"<b>Multiple testing.</b> Highest full-sample alpha t-stat among {len(study)} designs: "
      f"{study['tstat_full'].max():.2f}. With {len(study)} designs tested, a t-stat must exceed "
      f"{bonferroni_t_bar:.2f} (Bonferroni, 5% one-sided, exact t with {len(strat) - 2} degrees of freedom) "
      f"before the best design can be called significant; designs above that: "
      f"{(study['tstat_full'] > bonferroni_t_bar).sum()}.")
persistence_table = pd.DataFrame(persistence)
# Show whole numbers for the counts and ranks, two decimals for everything else.
formatted_rows = {}
for row_name in persistence_table.index:
    formatter = INT0 if row_name.startswith(("Designs", "Our design: rank")) else RATIO2
    formatted_rows[row_name] = persistence_table.loc[row_name].map(formatter)
persistence_table = pd.DataFrame(formatted_rows).T
show(persistence_table, None,
     "How persistent each ranking is, and where our design ranks (Sharpe ratio and alpha t-stat)",
     bold=None, text=[])"""),
    code("""table_columns = (params + ["rank_in", "rank_out", "rank_pre"]
                 + [f"{measure}_{period}" for measure in ("sharpe", "tstat")
                    for period in ("in", "out", "pre", "full")])
for metric, label in [("sharpe", "Sharpe ratio"), ("tstat", "alpha t-stat")]:
    better_half = above_median_both(study, metric, THREE_PERIODS)
    shares_by_dimension = []
    for param in params:
        counts = better_half[param].value_counts(normalize=True)
        shares_text = ", ".join(f"{choice(param, value)} {share:.0%}" for value, share in counts.items())
        shares_by_dimension.append(f"{DIMENSION_LABELS[param]}: " + shares_text)
    choice_shares = "; ".join(shares_by_dimension)
    small(f"<b>Ranked by {label}:</b> {len(better_half)} designs are in the better half in all three periods. "
          f"Share of them with each choice: {choice_shares}.")
    show(design_view(better_half[table_columns].head(10)), DESIGN_COLUMN_FORMATS,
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
quarter_ends = mcap[mcap.index.month.isin([3, 6, 9, 12])]          # only the quarter-end months
developed_names = [company for company in quarter_ends.columns
                   if uni.loc[company, "developed"] or company in DEVELOPED_FROM]
quarter_caps = quarter_ends[developed_names].copy()
for company, developed_from in DEVELOPED_FROM.items():
    if company in quarter_caps:                                    # before its HQ counted as developed, ignore its cap
        quarter_caps.loc[quarter_caps.index < developed_from, company] = np.nan
rank_by_cap = quarter_caps.rank(axis=1, ascending=False)            # 1 = largest market cap at that quarter-end
top15 = rank_by_cap.columns[(rank_by_cap <= 15).any()]              # in the top 15 in at least one quarter
months_in_top15 = {company: quarter_caps[company][rank_by_cap[company] <= 15].index for company in top15}
coverage = pd.DataFrame({
    "Name": uni.loc[top15, "name"], "HQ": uni.loc[top15, "country"], "Metal": uni.loc[top15, "metal"],
    "Royalty": np.where(uni.loc[top15, "royalty"].astype(bool), "yes", ""),
    "In top 15 from": [months_in_top15[company].min().strftime("%Y-%m") for company in top15],
    "to": [months_in_top15[company].max().strftime("%Y-%m") for company in top15],
    "Max mcap ($bn)": mcap[top15].max() / 1e9,
}).sort_values("In top 15 from")
ever_listed = mcap.notna().any()                                    # had a market cap at some date
no_cap_now = int((ever_listed & mcap.iloc[-1].isna()).sum())        # ... but none in the last month
finding(f"The candidate list holds {int(ever_listed.sum()):,} miners, {no_cap_now:,} of which have no usable market "
        f"cap in the final month ({mcap.index[-1]:%b %Y}; mostly companies acquired or delisted earlier): "
        "each quarter's top 10 is chosen from the companies that existed then, not from today's survivors.")
show(coverage, {"Max mcap ($bn)": num(1)}, f"The {len(coverage)} miners that were among the 15 largest developed-HQ "
     "candidates at some quarter-end", bold=None)"""),
    md(f"""### {NUM["checks"]}.2 Stand-ins, cleaning, later start dates and an API-only replication
**Benchmark stand-ins.** Before each benchmark ETF existed, a stand-in is used, and the real ETF from its first
month: Vanguard Treasury / Total Bond funds for the bond ETFs (net of their own fees), except IEF, which uses the
Bloomberg US Treasury 7-10 Year index it tracks; the LBMA gold price, the MSCI ACWI index and the FTSE Gold Mines index
for GLD, ACWI and GDX (each index net of the ETF's expense ratio).

**Cleaning the Morningstar universe.** The export is used as delivered except for the hand-made tables in the
core code, each with its reason: duplicate share lines that carry a parent's whole market cap, non-precious
businesses (platinum, diamonds, titanium, copper; only listed gold/silver names are kept from Morningstar's
"Other Precious Metals & Mining"), shells, and database errors in some market caps (found by comparing each
month-end market cap with the previous one grown by the month's return). Where Morningstar kept a secondary
listing (e.g. Frankfurt or OTC) for a delisted company, the primary listing was exported too and takes precedence."""),
    code("""excluded = pd.Series(MS_EXCLUDE, name="Reason").to_frame().assign(Rule="Excluded")
limit_reasons = [f"market cap above ${limit:,}m blanked" + (f" until {until}" if until else "")
                 for limit, until in MS_MCAP_LIMIT.values()]
cap_errors = pd.DataFrame({"Reason": limit_reasons}, index=list(MS_MCAP_LIMIT)).assign(Rule="Market cap error")
rules = pd.concat([excluded, cap_errors])
show(rules[["Rule", "Reason"]], None, "Hand-made exclusions and market-cap corrections (reasons are in the core code)",
     bold=None)
standin_text = {name: (f"until {date:%b %Y}" if date is not None else "whole sample")
                for name, date in data["proxy_until"].items()}
show(pd.Series(standin_text, name="Stand-in used").to_frame(), None,
     "Stand-in series used before each benchmark ETF existed", bold=None)"""),
    md(f"""**Out-of-sample years and later start dates.** First, the main run split into **2000-2009**, years not seen
until the design was fixed (the cleanest out-of-sample test), and **2010-{END_YEAR}**, the years whose backtest was
available while the universe and rebalancing were refined ({ref("study")} explains how; none was chosen on returns).
Then the same strategy launched in the **first full month of GDX's own data** (June 2006, so the benchmark uses no
stand-in; the date is read from the data below) or in **2010**, each run from scratch on the same data.
2000-{END_YEAR} covers a full gold cycle: the 2001-2011 bull market, the 2008 crash and the 2011-2015 bust."""),
    code("""split_rows = {}
first_name, first_start, first_end = REGIMES[0]
for label, first_day, last_day in [(f"{first_name} (unseen before design was fixed)", first_start, first_end),
                                   (f"{YEAR_IN_START}-{YEAR_END} (backtest available during design)",
                                    STUDY_IN_START, END)]:
    in_window = (strat.index >= first_day) & (strat.index <= last_day)
    split_rows[f"Strategy, {label}"] = metrics(strat[in_window], bench[PRIMARY_BENCH][in_window], rf[in_window])
    split_rows[f"{PRIMARY_BENCH}, {label}"] = metrics(bench[PRIMARY_BENCH][in_window],
                                                      bench[PRIMARY_BENCH][in_window], rf[in_window])
show(pd.DataFrame(split_rows).T, PERF_FMT, "The main run split into the years before and after the design was fixed",
     bold=lambda r: str(r).startswith("Strategy"))"""),
    code("""def from_date(data_dict, start):
    \"\"\"Cut the whole data set so that the strategy starts later.

    The first decision is taken at the month-end before `start`; everything dated earlier is removed.
    Items that are not tables over time (e.g. the candidate list, the source name) are kept unchanged.\"\"\"
    first_decision = pd.Timestamp(start) - pd.offsets.MonthEnd(1)
    cut = {}
    for name, item in data_dict.items():
        if isinstance(getattr(item, "index", None), pd.DatetimeIndex):     # a table or series over time
            cut[name] = item.loc[first_decision:]
        else:
            cut[name] = item
    return cut


later_start_rows, later_start_runs = {}, {}
gdx_first = data["proxy_until"].get("GDX")                    # first month with GDX's own return
gdx_start = gdx_first.replace(day=1) if gdx_first is not None else pd.Timestamp(START)
for label, start in [(f"{pd.Timestamp(START):%Y}", START), (f"{gdx_start:%b %Y} (GDX data)", gdx_start),
                     ("2010", "2010-01-01")]:
    data_later = from_date(data, start)
    returns_later = backtest(data_later)["returns"]
    bench_later = benchmarks(data_later, returns_later.index)
    rf_later = data_later["rf"].reindex(returns_later.index)
    later_start_rows[f"Strategy, from {label}"] = metrics(returns_later, bench_later[PRIMARY_BENCH], rf_later)
    later_start_rows[f"{PRIMARY_BENCH}, from {label}"] = metrics(bench_later[PRIMARY_BENCH],
                                                                 bench_later[PRIMARY_BENCH], rf_later)
    later_start_runs[label] = returns_later
show(pd.DataFrame(later_start_rows).T, PERF_FMT,
     "The same strategy launched later (each run from scratch on the same data)",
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
    code("""try:                                       # live download: skip, rather than stop, if Yahoo fails
    data_yahoo = load_data(YAHOO_START, END, source="yahoo")
except Exception as err:
    data_yahoo = None
    print(f"Yahoo replication skipped (download failed: {err}). The main results above do not depend on it.")
data_from_2010 = from_date(data, YAHOO_START)
result_ms_2010 = backtest(data_from_2010)
curves = {f"Morningstar from {label}": returns for label, returns in later_start_runs.items()}   # for the chart below
if data_yahoo is not None:
    result_yahoo = backtest(data_yahoo)
    curves["Yahoo API-only from 2010"] = result_yahoo["returns"]
    comparison = pd.DataFrame({"Morningstar (main data), from 2010": result_ms_2010["returns"],
                               "Yahoo API-only, from 2010": result_yahoo["returns"]})
    bench_2010 = benchmarks(data_from_2010, comparison.index)
    show(performance_table(comparison, bench_2010[PRIMARY_BENCH], data_from_2010["rf"].reindex(comparison.index)),
         PERF_FMT, "Morningstar (complete data) against Yahoo API-only, same months", bold=None)
    # holdings = {decision date: list of company ids}
    shared_counts = []                         # miners held in both runs, at each decision date
    only_ms_list = []                          # miners held in the Morningstar run only (one entry per rebalance)
    for date, ms_holdings in result_ms_2010["holdings"].items():
        yahoo_holdings = result_yahoo["holdings"].get(date, [])
        shared_counts.append(len(set(ms_holdings) & set(yahoo_holdings)))
        for company in ms_holdings:
            if company not in yahoo_holdings:
                only_ms_list.append(company)
    only_ms = pd.Series(only_ms_list).value_counts()
    only_ms.index = [uni.loc[company, "name"] for company in only_ms.index]
    small(f"On average {np.mean(shared_counts):.1f} of the 10 miners held are the same in both runs.")
    show(only_ms.head(10).to_frame("Rebalances"), {"Rebalances": INT0},
         "Miners held only in the Morningstar run (acquired companies the free data lack, and companies the two "
         "sources rank differently), by number of rebalances", bold=None)"""),
    code("""# The clean window: from the first rebalance after the last one that held a back-filled share count
# (a back-filled count is the earliest known share count, copied back to earlier months).
if data_yahoo is not None:
    backfilled = data_yahoo["backfilled"]                 # True where a month's share count was back-filled
    yahoo_holdings = result_yahoo["holdings"]
    decision_dates = sorted(yahoo_holdings)
    holds_backfilled = []                                 # for each decision date: does a held company use one?
    for date in decision_dates:
        held_backfilled = [bool(backfilled.loc[date, company]) for company in yahoo_holdings[date]
                           if company in backfilled.columns]
        holds_backfilled.append(any(held_backfilled))
    n_backfilled = 0                                      # holdings that rest on a back-filled count
    for date in decision_dates:
        for company in yahoo_holdings[date]:
            if company in backfilled.columns and bool(backfilled.loc[date, company]):
                n_backfilled += 1
    n_holdings = sum(len(yahoo_holdings[date]) for date in decision_dates)
    last_backfilled = -1                                  # position of the last decision date that held one
    for position, flag in enumerate(holds_backfilled):
        if flag:
            last_backfilled = position
    # Show the clean-window comparison only if at least four rebalances (a year of quarter-ends) remain after the
    # last one that held a back-filled count, so that the window is long enough to compare.
    if 0 <= last_backfilled < len(decision_dates) - 4:
        clean_start = decision_dates[last_backfilled + 1] + pd.Timedelta(days=1)     # first return month, clean window
        data_yahoo_clean, data_ms_clean = from_date(data_yahoo, clean_start), from_date(data, clean_start)
        returns_yahoo_clean = backtest(data_yahoo_clean)["returns"]
        returns_ms_clean = backtest(data_ms_clean)["returns"]
        comparison_clean = pd.DataFrame({f"Morningstar (main data), from {clean_start:%b %Y}": returns_ms_clean,
                                         f"Yahoo API-only, from {clean_start:%b %Y}": returns_yahoo_clean}).dropna()
        small(f"{n_backfilled} of the Yahoo run's {n_holdings} holdings ({n_backfilled / n_holdings:.0%}) rest on "
              f"back-filled share counts, all before {clean_start:%b %Y}; from then on none do.")
        show(performance_table(comparison_clean, benchmarks(data_ms_clean, comparison_clean.index)[PRIMARY_BENCH],
                               data_ms_clean["rf"].reindex(comparison_clean.index)),
             PERF_FMT, f"Morningstar against Yahoo API-only from {clean_start:%b %Y}, when no Yahoo holding rests on a "
             "back-filled share count", bold=None)
        # How much of this gap is the universe alone (survivorship): the Morningstar run restricted to the
        # companies in the Yahoo list, everything else unchanged
        yahoo_companies = list(UNIVERSE.index[UNIVERSE["yahoo"].astype(bool)])
        result_ms_clean = backtest(data_ms_clean)
        # Blank the market cap of every company outside the Yahoo list, so the run can only pick Yahoo's companies.
        data_ms_yahoo_list = {**data_ms_clean, "mcap": data_ms_clean["mcap"].copy()}
        outside_yahoo = [c for c in data_ms_yahoo_list["mcap"].columns if c not in yahoo_companies]
        data_ms_yahoo_list["mcap"][outside_yahoo] = np.nan

        def annual_growth(returns):
            \"\"\"Compound annual growth rate of monthly returns (months without a return are skipped).\"\"\"
            return (1 + returns.dropna()).prod() ** (12 / returns.dropna().size) - 1

        gap_pt = (annual_growth(returns_yahoo_clean) - annual_growth(returns_ms_clean)) * 100
        universe_pt = (annual_growth(backtest(data_ms_yahoo_list)["returns"])
                       - annual_growth(returns_ms_clean)) * 100
        missing_holdings = []                             # Morningstar holdings that are not in the Yahoo list
        for holdings in result_ms_clean["holdings"].values():
            for company in holdings:
                if company not in yahoo_companies:
                    missing_holdings.append(company)
        missing_companies = pd.Series(missing_holdings).value_counts()
        missing_names = ", ".join(uni.loc[company, "name"] for company in missing_companies.index[:5])
        small(f"<b>Survivorship.</b> Of the {gap_pt:+.1f} pt a year between the two in this window, "
              f"{universe_pt:+.1f} pt comes from the universe alone: restricting the Morningstar run to the "
              f"companies in the Yahoo list raises its return by that much. The Morningstar run holds companies "
              f"the list lacks ({missing_names}), mostly acquired since, so this step is close to a measure of "
              f"survivorship bias for the period; the rest comes from differences in market caps and returns "
              f"between the two sources.")"""),
    code("""fig, ax = plt.subplots(figsize=(10, 4))
# Three shades of blue for the Morningstar runs; the Yahoo run is drawn dashed in the benchmark's colour.
blues = [SEQUENTIAL[4], SEQUENTIAL[3], SEQUENTIAL[2]]
for position, (label, returns) in enumerate(curves.items()):
    growth = cumulative(returns.to_frame(label))
    is_yahoo = "Yahoo" in label
    colour = SERIES[PRIMARY_BENCH][0] if is_yahoo else blues[min(position, 2)]
    ax.plot(growth.index, growth[label], label=label, color=colour, ls="--" if is_yahoo else "-")
ax.set_yscale("log")
ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"${v:g}"))      # axis labels like $1, $10, $100
ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter()); ax.legend()
gap_txt = ""
if data_yahoo is not None:
    yahoo_rate = comparison.iloc[:, 1].add(1).prod() ** (12 / len(comparison)) - 1
    morningstar_rate = comparison.iloc[:, 0].add(1).prod() ** (12 / len(comparison)) - 1
    gap_txt = (f"; from 2010 the Yahoo-only version shows {yahoo_rate:.1%} "
               f"a year against {morningstar_rate:.1%} with complete data")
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

# "Where each section's code lives": section numbers and titles come from NUM and sec(); the functions are those the
# cells of each section call (all are defined in the code cells of the strategy-and-data-code section).
CODE_MAP = [
    ("key", "`load_data`, `backtest`, `benchmarks`, `performance_table`",
     "read the data, run the strategy, build the benchmark, work out the headline measures"),
    ("portfolio", "`backtest` (its result holds the holdings and weights)", "who was held and how concentrated"),
    ("growth", "`cumulative`", "growth of 1 invested"),
    ("perf", f"none new: it shows the table made in {ref('key')} by `performance_table` (which calls `metrics` for "
             "each series)",
     "CAGR, volatility, Sharpe ratio, alpha, drawdown and more"),
    ("regime", "`metrics`", "the same measures inside each period"),
    ("risk", "`drawdown_series`, `backtest`, `benchmarks`, `metrics`",
     "falls from the previous peak; what other fees, trading costs and rebalancing dates change"),
    ("robust", "`backtest`, `benchmarks`, `metrics`", "one setting changed at a time"),
    ("study", "`param_study`, `above_median_both`, `t_critical`",
     "all the designs, ranked in and out of sample; the t-statistic bar after testing many designs"),
    ("checks", "`load_data` (also with `source=\"yahoo\"`), `backtest`, `benchmarks`, `metrics`, `performance_table`, "
               "`cumulative`, and the notebook helper `from_date`",
     "data coverage, later start dates and the replication on free data; the data loading itself is in `load_data`"),
    ("app", "the whole of `core.py`", "the same code runs behind the Streamlit app"),
]
WHERE_CODE_LIVES.source = (
    "### Where each section's code lives\n"
    "Every function named here is defined in the code cells of "
    f"{ref('code')}. Sections that are not listed only explain or tabulate and call no new function.\n\n"
    "| Notebook section | Main functions it calls | What they do |\n|---|---|---|\n"
    + "\n".join(f"| {NUM[key]}. {TITLES[key]} | {functions} | {what} |" for key, functions, what in CODE_MAP))

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"},
    "colab": {"provenance": []},
})
nbf.write(nb, HERE / "FM_backtest.ipynb")
print("wrote", HERE / "FM_backtest.ipynb")
