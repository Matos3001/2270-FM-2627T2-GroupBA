# Slice H: the notebook as a whole (structure and guidance)

Note on numbering: in the current notebook the `core.py` paste is cell 4 (not cell 3); the cell list is
0 title, 1 setup text, 2 pip/token, 3 "Section 2" text, 4 core.py, 5 style text, 6 style helpers, 7+ results.
Notebook section numbers: 1 Setup, 2 Strategy and data code, 3 Key results ... 12 Data and checks, 13 App.

## What a non-programmer experiences (summary)

1. Cell 0 is good: "Model at a glance" and "How to read this notebook" already exist. They lack a plain
   explanation of what the *code* cells are, of the finance terms, and of which code feeds which section.
2. Section 1: a pip install cell with `subprocess`, `os.environ`, `try/except` before anything is explained.
   Output is one calm line, so the cell is only intimidating as source.
3. Section 2: one 1,556-line cell: ~260 lines of tables (company list, Morningstar IDs, colours), ~750 lines of
   data loading (Yahoo, SEC, Morningstar, proxies), ~300 lines of strategy, ~215 lines of measures. No hint
   inside the notebook of which part matters. A reader scrolls past it with no landmarks. This is the biggest problem.
4. Cell 6 (style helpers, ~145 lines of CSS/matplotlib/regex) comes before the first result and is pure presentation.
5. From Section 3 on, every code cell mixes three jobs: compute, format, draw. Variable names are short
   (`S`, `B`, `p`, `W`, `mw`, `dd`, `d`, `rk`, `m_`, `f_`, `col_`, `nme`) and several are reused with different
   meanings: `p` is a lambda in cell 8 and a loop variable in cells 31/32/35/36 (never used as a lambda afterwards,
   but a trap); `years` is a number in cell 8 and a list of x-ticks in cell 12; `d` is a Series in cell 31 and a
   date in cell 12; `W`/`mw`/`srt` in cell 16.
6. No glossary: CAGR, Sharpe, alpha, t-stat, drawdown, turnover, basis point, point-in-time, in/out-of-sample,
   rebalance, equal weight, market cap, total return, look-ahead, stand-in/proxy are explained only in Section 7
   (some) and in cell comments. Cell 0 and Section 3 use them before Section 7 defines them.

## Findings

| ID | Where (file:line) | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| H-01 | build_notebook.py:109-112; core.py banners at 27, 286, 1043, 1339 | notebook-layout | restructure | One code cell `code(core_src)` of 1,556 lines | Split `core_src` at its four banner comments into 4-5 consecutive code cells, each preceded by a short markdown intro (drafts below): (a) imports + Parameters (lines 1-285), (b) Data (286-1042), (c) Strategy (1043-1338), (d) Performance measures (1339-end). Optionally split (a) again at line 217 "Presentation: one fixed style" and (b) at line 538 "Morningstar export" and line 929 (proxies). Split only at blank lines between top-level blocks. | Each cell is 200-750 lines instead of 1,556; each gets a heading and a "what this part does / you can skip it" note; Colab's table of contents shows the parts. | The same text runs in the same order in one Python session: cells share one namespace, so nothing about execution changes. `from __future__ import annotations` stays in the first cell (it must be first in the first cell only). Chunks must be cut exactly on line boundaries so their concatenation is byte-identical to `core.py`. | build_notebook.py (split helper); tests/test_core.py:855-859 `test_notebook_contains_current_core` currently asserts `src in cells`: change to "join the consecutive code cells that follow the heading cell 'Strategy and data code' (up to the 'Figure and table style' markdown) with `\"\\n\"` and compare with `core.py`" (cut with `core_src.split("\n# " + "-"*86 + "\n# ")`-style logic and re-join the same way, or keep a marker list in build_notebook.py and import it in the test). tests/test_notebook.py:17 execution-count test is unaffected (counts stay 1..n, there are just more cells). `test_code_cells_compile` (test_notebook.py:35): each chunk must compile on its own: a cut inside a `def`/dict would fail, banner cuts are safe. Notebook must be re-executed after the change. |
| H-02 | build_notebook.py:109-112 | notebook-layout | adds-text | Section 2 intro is 3 lines | Replace/extend by the intro in "Text to add" T-2 plus one intro per chunk (T-2a..T-2d) | Tells the reader what each block is and that they may skip it | Markdown only | none |
| H-03 | build_notebook.py:50-98 (cell 0) | explain | adds-text | "How to read this notebook" lists sections only | Add one bullet group "The grey code boxes" and a "Glossary" cell right after cell 0 (T-1, T-3) | A reader meets definitions before the first number | Markdown only; existing text of cell 0 untouched | none |
| H-04 | build_notebook.py (new cell after cell 3 text) | explain | adds-text | No map from sections to functions | Add the section to function map (T-4) as a markdown table after the core.py cells | A reader who sees `performance_table(...)` in Section 3 can find its definition and plain-English meaning | Markdown only | none; the table lists function names, so it must be kept in sync if functions are renamed (a rename by another slice means editing T-4) |
| H-05 | build_notebook.py:69-97 (cell 2, Section 1) | explain | adds-text | Setup text explains only the token | Add 3 plain sentences (T-5) saying what the cell does and that the reader only has to press run. Hiding: because this cell is owned by build_notebook.py (not core.py), its first line may be `#@title Set-up (installs yfinance, reads the data token). Press run; nothing to change.` with cell metadata `{"cellView": "form"}`: Colab then shows only the title bar, code folded. Output line is unchanged. | The only truly intimidating "install" cell is folded in Colab | Only a comment line and metadata change; same statements execute. (Locally in Jupyter the `#@title` is an ordinary comment.) | tests: none (they only `ast.parse` the code; a comment is fine). Check that Colab still shows the printed "Environment ready" line when folded: it does (outputs are not folded). |
| H-06 | build_notebook.py:125-260 (cell 6, style helpers) | explain / notebook-layout | adds-text + text-only | 145 lines of CSS and matplotlib set-up directly before Section 3 | (a) Same `#@title Table and figure style (presentation only; no need to read)` + `cellView: form` fold as H-05. (b) Move the existing markdown "Figure and table style" cell (cell 5) text to say so (T-6). Do NOT move the cell: the later cells need `minus`, `num`, `table`, etc. defined before use. | The reader goes straight from "strategy code" to "results"; the fold hides CSS strings and regexes | Same code runs in the same order | tests: `test_tables_go_through_the_table_helper` (test_notebook.py:40) looks for the text `def table(` in the cell source: still true when a `#@title` line is added at the top. |
| H-07 | cells 8, 31, 35, 36 | names | rename | `p = lambda measure, name: perf.loc[name, measure]` then `for p in params` / `for p in ["out","pre"]` | Rename the lambda to `perf_of` (or `metric_of(measure, name)`) and the loop variables to `period` (the `["out","pre"]` loop) and `param` (the `params` loops) | One meaning per name | Pure rename; `p` the lambda is not used after cell 8 (grep of cell text above) | build_notebook.py lines 270-300 (cell 8) and the cells at ~660-760 (study cells) and tests that read cell text: none found. Output strings are not touched. |
| H-08 | cells 8, 12 | names | rename | `years = len(strat)/12` (number) and later `years = [i for i, d in ...]` (list of x positions) | `years_in_sample` and `tick_positions` | Two meanings of `years` in the same notebook | Rename only. `years` is not used after cell 12 for anything else (cells after 8 do not reuse the number; check at edit time with a text search for `years`) | build_notebook.py near lines 270 and 340 |
| H-09 | cells 6, 8, 14, 16, 20, 21, 23, 25 | names | rename | `S, B`, `W`, `mw`, `srt`, `dd`, `reg`, `d_cagr`, `m_`, `f_`, `col_`, `nme`, `rk`, `ax`, `fig` | `S, B` -> keep but define once in plain words: `S, B = "Strategy", PRIMARY_BENCH  # S = our strategy, B = the benchmark`; `W` -> `weights`; `mw` -> `miner_weights`; `srt` -> `sorted_weights`; `dd` -> `drawdown`; `m_` -> `in_period`; `nme` -> `name`. Detailed per-cell renames belong to the cell reviewers; I only ask for a consistent convention (see H-10). | Consistency | Rename only | build_notebook.py cell strings only; tests reading cells: tests/test_notebook.py only checks `def table(` and `.style.` |
| H-10 | whole notebook | names | text-only | Mixed conventions: `_fig_n`, `_tab_n`, `_fmt_for` have leading underscores in cell 6, but `minus`, `cname`, `num`, `sstyle`, `small`, `show`, `finding`, `titled`, `table`, `end_labels` are not underscored; in core.py the underscore means "internal helper". `from_date`, `choice`, `design_view` are defined in the middle of result cells. | State the convention in the glossary (T-3): "a name starting with `_` is an internal helper that you never need to read"; move `from_date` (cell 44), `choice` and `design_view` (cell 32/33 area) into the style-helper cell so that every helper is in one place | Reader knows where helpers live; no function is "discovered" halfway down | Moving a `def` earlier in the same session changes nothing as long as it only depends on names defined before the cell (check `DIM`, `DESIGN_FMT`, `rho` definitions in build_notebook.py:688-700 when moving) | build_notebook.py:688-700, 840 |
| H-11 | cell 25 (build_notebook.py ~line 450) | duplication | restructure | `dd = wealth / wealth.cummax() - 1` | `dd = drawdown_series(series)` (core.py:1504-1507 computes `cumulative(series)` then `wealth / wealth.cummax() - 1`) | Uses the named function that the app already uses; `drawdown_series` is otherwise never called from the notebook | Identical operations in identical order on the same input (`wealth = cumulative(series)` already computed in cell 18). Verify with the venv on the real data before applying. | none |
| H-12 | tests/ + build_notebook.py | notebook-layout | adds-text | no check that the new guide text exists | Optional: a test that markdown contains "Glossary" and "Where each section's code lives" so the guide is not silently dropped | Keeps the guide | none | tests/test_notebook.py |
| H-13 | cell 2 | explain | text-only | `import os, subprocess, sys` ... `capture_output=True, text=True` | Add three short comments (draft in T-5b): what pip is, why `-U`, what the token is. Existing comments stay. | A non-programmer sees why each line is there | Comments only | none |
| H-14 | build_notebook.py:150-160 | explain | text-only | `SOURCE`, `_NEG` regex, `RULE`, `TINT` magic strings | One comment line each: what the regex does in words ("finds a minus sign in front of a digit so it can be swapped for a proper minus sign"), "RULE = the thin grey line under headers", "TINT = pale blue background for highlighted rows" | Magic constants named in plain words | Comments only | none |

Constraint note for H-01: `app.py` imports `core` as a module, so it is unaffected by splitting the notebook cell.

## Text to add (all `adds-text`)

### T-1 (insert in cell 0 under "How to read this notebook", as a new bullet group)

**The two kinds of boxes.** White text boxes (like this one) explain; grey boxes with `In [ ]` next to them are
*code*. You do not need to understand the code to follow the results: every result appears just below the code that
produced it, with a bold **Finding** line in plain words. If you want to know what a name in the code means, look
it up in the glossary (next cell) or in "Where each section's code lives" (end of Section 2). The long code blocks
in Section 2 are the "engine room"; the sections after it are the "dashboard". Press *Runtime → Run all* once, and
do not run cells out of order: later cells use results made by earlier ones.

### T-3 (new markdown cell right after cell 0, or at the end of Section 1): Glossary

**Glossary (finance terms)**
* **Miner / gold miner**: a listed company that digs gold or silver out of the ground. **Royalty / streaming
  company**: pays miners up front for a share of future gold or silver, so it owns no mines.
* **GDX**: an exchange-traded fund (ETF) that holds many gold miners; it is our yardstick for "gold miners".
  **IEF**: an ETF that holds US government bonds with 7-10 years left (**Treasuries**); it stands in for the bond part.
* **Market cap (market capitalisation)**: the price of one share times the number of shares: the company's size.
* **Equal weight**: every miner gets the same share of the money (here 4% each, 10 miners = 40%).
* **Rebalance**: at fixed dates (here every quarter-end) sell and buy so the portfolio goes back to its target
  shares. **Turnover**: how much was bought and sold in a year, as a share of the portfolio.
* **Basis point (bp)**: one hundredth of one percent (0.01%). **Trading cost**: what it costs to buy or sell.
* **Total return**: the price change plus dividends. **Net of fees**: after costs and fees were taken off.
* **CAGR**: the single yearly growth rate that would give the same final wealth (compound annual growth).
* **Volatility**: how much monthly returns jump around (standard deviation), scaled to a year.
* **Sharpe ratio**: return above the safe rate per unit of volatility; higher is better. **Risk-free rate**: what a
  safe 3-month US Treasury bill pays.
* **Drawdown**: the fall from the previous peak to a later low; **maximum drawdown** is the worst such fall.
* **Benchmark**: a simple passive mix (40% GDX, 60% IEF) that our strategy has to beat to justify itself.
* **Alpha**: yearly return left over after removing what the benchmark explains. **Beta**: how strongly the strategy
  moves with the benchmark. **t-stat (t-statistic)**: how large alpha is compared with its noise; above about 2 means
  "unlikely to be luck".
* **Point-in-time**: only information that was known on that date is used (no peeking at the future).
  **Look-ahead**: the error of using future information.
* **In-sample / out-of-sample**: the years used to choose or tune the design / the years kept aside to test it.
* **Stand-in (proxy)**: a similar series used before an ETF existed.
* **Survivorship bias**: a past list that contains only the companies that still exist today, which flatters results.
  This notebook keeps delisted companies for that reason.

**Glossary (reading the code)**
* A **function** (`def name(...)`) is a named recipe: you give it inputs and it returns a result.
* **DataFrame / Series**: a table / one column of a table (from the `pandas` library). `.loc[...]` picks rows or cells by label.
* A **dictionary** (`{"a": 1}`) is a list of label-value pairs. A name in `CAPITALS` is a fixed setting.
* A name starting with `_` is an internal helper: you can skip it. A `#` starts a comment: text for people, ignored by the computer.
* **f-string** (`f"... {x} ..."`): text with a computed value filled in.

### T-2 (replace the 3-line Section 2 intro; keep the original sentences and add)

The next cells are identical to `core.py` in the GitHub repository (the Streamlit app imports the same file), so the
app and this notebook compute the same numbers. They are the "engine room", about 1,550 lines in four blocks. **You do
not have to read them to follow the results**; read the first docstring of any function you are curious about
(the sentence in triple quotes just under its name). Run each block once; nothing is printed. The sample dates are
`START` and `END`.

Block T-2a (before the first code chunk): **2a. Settings and tables.** Fixed inputs: the sample dates, the list of
candidate gold and silver miners, which countries count as developed markets, the costs and fees, which files to read, and the
colours used by the charts. Every number here is an assumption stated in Section 4.

Block T-2b: **2b. Getting the data.** Functions that read the Morningstar export (or, for the replication, Yahoo
Finance and the SEC), clean it, and put it in one shape: a monthly table of returns and one of market caps. Also the
hand-made cleaning lists (each with its reason) and the stand-ins used before some ETFs existed. Main entry point: `load_data`.

Block T-2c: **2c. The strategy.** The rules: pick the 10 largest eligible miners at each quarter-end using only
information known on that date (`select_top_n`), set the weights, charge costs and fees, and earn the *next* month's
return (`backtest`); build the benchmark mixes (`benchmarks`); run all 720 designs (`param_study`).

Block T-2d: **2d. Performance measures.** Turn a series of monthly returns into the numbers in the tables: CAGR,
volatility, Sharpe ratio, alpha, drawdown and so on (`metrics`, `performance_table`).

### T-4 (new markdown cell at the end of Section 2 or start of Section 3): Where each section's code lives

| Notebook section | Main functions it calls (all defined in Section 2) | What they do |
|---|---|---|
| 3 Key results | `load_data`, `backtest`, `benchmarks`, `performance_table` | read the data, run the strategy, build the benchmark, compute the headline measures |
| 5 Portfolio | `backtest` (holdings and weights it returns) | who was held and how concentrated |
| 6 Cumulative performance | `cumulative` | growth of 1 invested |
| 7 Performance measures | `performance_table`, `metrics` | CAGR, volatility, Sharpe, alpha, drawdown |
| 8 Returns by regime | `metrics` | the same measures inside three periods |
| 9 Drawdowns, turnover, costs | `drawdown_series` (or inline), `backtest` with other fees and costs, `benchmarks` | falls from peak; what fees and costs change |
| 10 Robustness | `backtest` with one setting changed at a time | one-change-at-a-time table |
| 11 Parameter study | `param_study`, `above_median_both` | 720 designs, ranked in and out of sample |
| 12 Data and checks | `load_data`, `load_morningstar`, `splice_proxies`, `backtest` (from a later start), `load_data(source="yahoo")` | data coverage, cleaning rules, stand-ins, free-API replication |
| 13 App | the whole file `core.py` | same code behind the Streamlit app |

(To be re-checked against the final function names after the other slices' renames.)

### T-5 (Section 1 text, after the token paragraph)

The cell below only prepares the session: it installs the `yfinance` library (used to download the T-bill rate and
for the free-data check) and reads the token from the Colab secret so the data file can be downloaded. Press run;
you do not need to change anything. If it prints "Environment ready", you are set. If the token says "not set",
the data file is looked up on disk, and the download in Section 3 will stop with a message about the missing token.

(T-5b, comments inside the cell, `text-only`: `# install the yfinance library (pip is Python's installer)`;
`# -U: use the newest version`; `# the token is a read-only password for the private data repository`.)

### T-6 (replace the "Figure and table style" markdown; keep its sentences)

**Figure and table style (presentation only).** The next cell sets colours, number formats and table styling so every
figure and table looks the same as in the app. It contains no finance. Helper names you will see later: `table` and
`show` print a numbered table, `finding` prints the blue summary line that opens each section, `titled` adds a
numbered title to a figure, `num` and `PCT1`/`RATIO2` format numbers (percentage with one decimal / ratio with two
decimals).

## Cross-slice notes

* The `p` lambda / `p` loop-variable clash (H-07) crosses cells 8, 31, 35, 36; whoever reviews those cells must use the
  same new names.
* Cell 6 uses `SERIES`, `SERIES_ORDER`, `OTHER_SERIES`, `MPL_RC`, `START`, `END`, `STUDY_*` from core.py: a rename of
  any of them in core.py needs updating in build_notebook.py:125-170 as well as app.py.
* `core.py` contains presentation constants (`SERIES`, `SEMANTIC`, `DIVERGING`, `SEQUENTIAL`, `MPL_RC`, `log_ticks`,
  `spread_labels`, lines 217-285) that only the app and figures use: they sit in the "Parameters" block. A reader of
  Section 2a hits colour hex codes before any finance. If the cell is split (H-01), these 70 lines could be their own
  sub-cell "2a-ii Chart colours (skip)". `log_ticks`/`spread_labels` appear unused by the notebook (grep shows no use
  in build_notebook.py); the slice owner of core.py lines 217-285 should confirm usage in app.py before calling them dead.
* `drawdown_series`, `trailing_returns`, `calendar_returns`, `drawdown_episodes` are not used by the notebook
  (app only?); an app-only function in the notebook's engine room is fine, but T-2d should say so.
* Section 13 (cell 47) calls the app "the same code": consistent with H-01.
* Section number in Cell 0 ("Section 4, #21") are generated by `sec()`/`ref()`; new markdown that mentions a
  section number must use `ref(...)` in build_notebook.py so numbering cannot drift. If cells are added, no section
  *heading* numbers change (the new text uses "2a-2d" sub-headings, not new numbered sections).

## Decisions for the group

1. **Split the core.py cell (H-01)?** Recommended yes. Cost: change one test (`test_notebook_contains_current_core`)
   and teach `build_notebook.py` to cut at banners. Risk: the "pasted verbatim" promise becomes "pasted verbatim, in
   four consecutive cells"; the test must still prove byte-equality by joining them. Alternative: keep one cell and
   add only the guide text (H-02..H-04): cheaper but the 1,550-line wall stays.
2. **Fold the setup and style cells with `#@title` / `cellView: form` (H-05, H-06)?** Works in Colab only; adds one
   comment line to those two cells. Cannot be applied to the `core.py` cells (would break "verbatim"; a `#@title` line is
   not in `core.py`). Is it acceptable that Colab shows two folded cells and Jupyter shows them normally?
3. **Move helper definitions (`from_date`, `choice`, `design_view`) into the style cell (H-10)?** Small change, but it
   moves code away from where it is used. Alternative: leave them and just document the convention in the glossary.
4. **Glossary placement:** after cell 0 (reader sees it first, lengthens the opening) or at the end of Section 1
   (recommended: short, before any numbers, after the token instructions).
5. **Glossary text mentions "4% each / 10 miners = 40%"**: that restates the design, which is already in cell 0; fine, but
   it must be updated if the group changes the design.
