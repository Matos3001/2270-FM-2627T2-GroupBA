# Slice G review: build_notebook.py lines 489-966

Line numbers are those of `build_notebook.py`. All names below are notebook-only: grep over `app.py`, `core.py`
and `tests/` finds no use of `DIM`, `CHOICE`, `DESIGN_NAMES`, `DESIGN_FMT`, `choice`, `design_view`, `from_date`,
`PERIODS3`, `rho`, `marg`, `summ`, `ylist` (the only hits for `cagr`/`rho`-like words are unrelated local
variables in core.py:1428, app.py:823 and the tests). So every rename in this slice is "Also touches: none",
except that `tests/test_notebook.py` should be checked for any string match on cell source (I did not find one
for these names).

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| G-01 | 493-502 | explain | text-only | `reg = {}` ... `m = (...)` with no comment | Add a 3-line comment above the cell code (text below, "Regime cell") and rename `reg`->`results_by_period`, `m`->`in_period`, `r`->`returns` | A beginner learns that a "mask" is a True/False list picking the months of one period | Comments/local names only | none |
| G-02 | 503 | names | rename | `cg = lambda lab, name: regime.loc[(lab, name), "CAGR"]` | `def cagr_in_period(period, series_name):` with a one-line docstring, or inline `regime.loc[...]`; rename `lab`->`period` | Lambdas with two-letter names are hard to read; used at 505, 527 | Same lookup | none |
| G-03 | 500-502 | structure | restructure | `for k in regime.index: if k[1] == B: regime.loc[k, [...]] = np.nan` | Keep, but rename `k`->`row` and explain "k[1] is the series name (second part of the row label)". Optional: `regime.loc[regime.index.get_level_values(1) == B, [...]] = np.nan` is shorter but less obvious: keep the loop | Row label is a (period, name) pair; say so | Comment only | none |
| G-04 | 494, 515 | duplication | restructure | `REGIMES + [("Full sample", START, END)]` written twice, plus `labels = [lab for lab,_,_ in REGIMES] + ["Full sample"]` | Define once: `periods = REGIMES + [("Full sample", START, END)]` and `period_names = [name for name, _, _ in periods]` | One list, used by the table and the chart | Same list, same order | none |
| G-05 | 509-530 (chart) | names / structure | rename | `lo_, hi_ = ax.get_ylim(); ax.set_ylim(lo_, hi_ + 0.05)`; `d_`, `xs`, `j`, `x`, `v`, `0.2`, `(j - 1.5)` | `y_low, y_high = ax.get_ylim()`; `diff_by_period` for `d_`; `bar_x` for `xs`; replace `1.5` by `(len(show_series) - 1) / 2` only if result is bit-identical (3 - 1)/2 = 1.5 exactly, so safe; comment "bars of one period sit side by side, centred on the tick" | Explains the bar offset arithmetic | `(4-1)/2` is exactly 1.5 in floating point | none |
| G-06 | 504-507 | structure | restructure | One `finding(...)` with two nested generator expressions inside `+` concatenation | Build `cagr_text = "; ".join(...)` and `tstat_text = ", ".join(...)` on separate lines, then `finding("..." + cagr_text + "..." + tstat_text + ".")` | Each sentence part gets a name | String is the same | none |
| G-07 | 533 | explain / names | text-only + rename | `dd = wealth / wealth.cummax() - 1` | `drawdown = wealth / wealth.cummax() - 1   # how far each series is below its highest value so far` (`dd` is used 10 times in 533-546, nowhere else; a later cell 884+ does not use it) | "Drawdown" is the finance term; `dd` is not | Same expression | none (check `dd` not used in cells outside 533-547: confirmed in notebook_view and slice) |
| G-08 | 536-538 | structure | restructure | `**{**sstyle(c), "label": f"..."}` double dict unpack with a nested f-string, one 130-character line | `style = sstyle(c); deepest = drawdown[c].min(); when = drawdown[c].idxmin()` then `ax.plot(x, y, **{**style, "label": f"{style['label']}: {PCT1(deepest)} in {when:%b %Y}"})`, or use `ax.plot(..., color=style["color"], ls=style["ls"] ...)` only if sstyle keys are known (not checked: keep the dict unpack) | Names for "deepest fall" and "its date"; line under 120 | Same values, same call | none |
| G-09 | 548-551 | duplication | restructure | `to.sum() / (len(strat) / 12)` three times, `res['cost'].sum() / (len(strat) / 12)` again at 571 | `years = len(strat) / 12` in the cell, then `to.sum() / years`, `res['cost'].sum() / years` | "Per year" is stated once. `a / (n/12)` is computed identically, `years` is the same float | Same operands, same order. Keep `/ 2` after the division exactly as now: `to.sum() / years / 2` | none (cell 561 is a separate cell: it needs its own `years = ...` line, or use `len(strat) / 12` unchanged there) |
| G-10 | 548 | names | rename | `to = res["turnover"].iloc[1:]` | `turnover = res["turnover"].iloc[1:]   # drop month 1: the first purchase of the portfolio is not a rebalance` (check wording against core.py before using) | `to` reads like the word "to" | local | none |
| G-11 | 552-560, 561-577 | explain | text-only | Fee and cost cases with no comment | One-line comments: "fund fee per year in each share class, then the full table of results", and for the tuple: `# (US shares, non-US shares, Treasury ETF) trading cost in basis points; 1 bp = 0.01%` | The meaning of `(5, 15, 1)` is only in the note, after the code | Comments only | none |
| G-12 | 563-571 | names | rename | `rows`, `us, intl, etf`, `b_f`, `m` | `results`, `us_bp, intl_bp, etf_bp`, `bench_same_schedule`, `stats` | Clear names; `m` is also used as a mask in 497 and 516 with a different meaning (a True/False list), which confuses | locals | none |
| G-13 | 569 | structure | restructure | `{"M": "Monthly", ...}[freq]` built inside the loop as a dict literal then indexed | Define `FREQ_NAMES = {"M": "Monthly", "Q": "Quarterly", "A": "Annual"}` above the loop and use `FREQ_NAMES[freq]` | Row key is no longer hidden inside a long expression | Same key | none |
| G-14 | 584-597 | explain | text-only | `variants` dict | Comment: `# each entry = a name shown in the table : the settings that differ from the default (an empty {} = the default itself)`. Name keywords: `"fee_pa"`, `"miner_weight"` are core.py backtest arguments | The reader knows `kw` are options of `backtest()` | none | none |
| G-15 | 599-608 | names / explain | rename | `kw`, `r`, `b_v`, `m`, `rob`, `rd`, `k` | `settings`, `returns`, `bench_variant`, `stats`, `robust_rows`, `robust_table`, `stat` | `rd` is not "robust table" at first sight; `kw` is jargon | locals; the finding text uses `rd`: rename consistently in 605-610 | none |
| G-16 | 601 | structure | restructure | `... if "freq" in kw else bench[PRIMARY_BENCH]` inside an assignment | Four-line `if/else`: `if "freq" in settings: bench_variant = benchmarks(...)[PRIMARY_BENCH] else: bench_variant = bench[PRIMARY_BENCH]`, with the existing comment above | Removes a conditional expression packed in an assignment | Same branches | none |
| G-17 | 634-642 | duplication / names | restructure | `d = study[is_default & ... 0.4 & n == 10].iloc[0]` (640) and again `ours = study[is_default & ...].index[0]` (718) | Compute once in the first cell: `our_design = study[is_default & (study["miner_weight"].round(2) == 0.4) & (study["n"] == 10)].iloc[0]` and `ours = our_design.name`; then `d` -> `our_design` (used 640-712) | The same row selected twice with copy-pasted filter; `d` is also the name of an unrelated loop variable in 787 (`for t, d in DEVELOPED_FROM`) and in `from_date(d, ...)` | `.iloc[0].name` equals `.index[0]` (same selection) | none |
| G-18 | 636 | explain | text-only | `study[f"rank_{p}"] = ...rank(...)` loop for "out","pre" only | Comment: `# "in" ranks already come from param_study; add 1 = best Sharpe ratio for out-of-sample and pre-sample` (confirm `rank_in` exists in core.py param_study before using) | A reader asks why only two periods | comment | none |
| G-19 | 641 | names | rename | `rho = lambda a, b: ...corr(..., method="spearman")` | `def rank_correlation(period_a, period_b):` with docstring "How similarly two periods rank the 720 designs by Sharpe ratio: +1 same order, 0 unrelated, -1 reversed (Spearman)." Used 643-644, 710 | Lambda + cryptic name; the docstring explains Spearman once | Same call | none |
| G-20 | 642 | names | rename | `t_bonf` | `bonferroni_t_bar` and a comment "the t-statistic a design must beat when 720 designs are tested (one-sided 5% test, Bonferroni correction)" | Plain words | local; used 647, 729-731 | none |
| G-21 | 648-670 (heat maps) | structure / names | rename | `heats`, `vmin`, `vmax`, `h`, `im`, `i0, j0`, `i`, `j`, `lab`, `best_w`, `cmap` and a 10-line loop | Rename: `grids` (one table of Sharpe ratios per period), `scale_min`, `scale_max`, `grid`, `row`/`col`, `our_row, our_col`, `best_share`; add comments: "one panel per period", "write each Sharpe ratio in its square", "outline our design (N=10, 40%)" | Heat-map code is the densest in the notebook for a beginner | locals | none |
| G-22 | 663 | structure | restructure | `i0, j0 = list(h.index).index(10), [round(x, 2) for x in h.columns].index(0.4)` | Two lines: `our_row = list(grid.index).index(10)` and `our_col = [round(share, 2) for share in grid.columns].index(0.4)` with comment "position of N = 10 and 40%" | One tuple-assignment line packing two lookups | same | none |
| G-23 | 667 | structure | restructure | `{col: heats[col].stack().idxmax()[1] for col, _ in panels}` | Comment: `# stack() turns the grid into one list of (N, share) pairs; idxmax()[1] is the share of the highest Sharpe ratio`. Do not change code | Unlocks the trick | comment | none |
| G-24 | 675-698 | explain / names | text-only + rename | `DIM`, `CHOICE`, `DESIGN_NAMES`, `DESIGN_FMT` with the comment "readable labels for the study tables" | Rename to `DIMENSION_LABELS`, `CHOICE_LABELS`, `DESIGN_COLUMN_NAMES`, `DESIGN_COLUMN_FORMATS`; better comments (see below). Uses: 701, 703, 706-707, 740, 745 and the three functions; all in this slice | `DIM`/`CHOICE` could be anything | Labels (strings) are unchanged | none (cells 699-747 only) |
| G-25 | 684-685 | structure | restructure | `DESIGN_FMT = {"Miners": num(0, pct=True), "N": INT0, **{n: INT0 for n in ... startswith("Rank")}, **{n: RATIO2 for ... startswith(("Sharpe","t-stat"))}}` | Spell the formats in three clear lines: `rank_columns = [n for n in DESIGN_NAMES.values() if n.startswith("Rank")]`, `score_columns = [...startswith(("Sharpe","t-stat"))]`, then the dict | One-liner with two comprehensions and a tuple startswith | Same dict, same order of keys | none |
| G-26 | 688-689 | structure | restructure | `return f"{k:.0%}" if p == "miner_weight" else str(CHOICE[p][k]) if p in CHOICE else str(k)` (nested conditional expression) | `if p == "miner_weight": return f"{k:.0%}"` / `if p in CHOICE: return str(CHOICE[p][k])` / `return str(k)`; rename `p, k` -> `dimension, value`; docstring below | Chained conditional expression is the hardest line in the slice for a beginner | Same three branches in the same order | none |
| G-27 | 692-698 | explain / names | text-only + rename | `design_view(df)`, `v`, `c` | `design_view(designs)`, `view`, `column`; docstring below | clear | local | none |
| G-28 | 696-697 | structure | text-only | `np.where(v[c], "Yes", "No")` | Comment "True/False -> Yes/No". Note it differs from `CHOICE` ("Included"/"Excluded"): both are output, so do not unify | Avoids a reader "fixing" the inconsistency | comment | none |
| G-29 | 699-704 | names / structure | rename | `marg`, `v`, `k`, `p`, a list comprehension with a nested `for` and `dict(zip(...))` | `average_sharpe_rows` built with an explicit double loop: `for dimension in params: for choice_value, averages in study.groupby(dimension)[list(PERIOD_NAMES)].mean().iterrows(): rows.append({"Dimension": ..., "Choice": ..., **dict(zip(PERIOD_NAMES.values(), averages))})`; comment "average Sharpe ratio of all designs that share one choice" | Nested comprehension with a dict unpack becomes a visible loop | Same rows, same order (groupby sorts as before) | none |
| G-30 | 718-727 | duplication / names | restructure | `ours`, `PERIODS3`, `summary`, `rk`, nested dict-unpack comprehensions; `study[f"{metric}_in"].corr(...)` repeated | Use `rank_correlation`-like helper on column names only if it keeps the same arithmetic; otherwise add comments. Rename `rk`->`ranks`, `summary`->`persistence`, `PERIODS3`->`THREE_PERIODS`, `label` clash: the loop variable `label` is also used inside f-string keys (727) | Explains the five kinds of rows | Dict keys (output) must stay | none |
| G-31 | 733 | structure | restructure | `summ.apply(lambda r: r.map(INT0 if r.name.startswith(("Designs","Our design: rank")) else RATIO2), axis=1)` | Plain loop over `summ.index`: `formatted = summ.copy(); for row_name in summ.index: ... ` with `formatter = INT0 if row_name.startswith(...) else RATIO2; formatted.loc[row_name] = summ.loc[row_name].map(formatter)` | Lambda + `.apply(axis=1)` + `.map` is hard to follow. Dtype risk: `apply` may return object dtype, the loop version must also end as object: test offline before proposing | Must verify with a small frame | none |
| G-32 | 728-731 | structure | restructure | `finding`-style `small(...)` placed between the data cell and the `summ` table in the middle of the cell | Move `summ = pd.DataFrame(summary)` block above the `small(...)`? **No**: order of output matters. Leave order; only add a comment separating "text note" from "table" | Output order unchanged | comment | none |
| G-33 | 736-747 | names | rename | `cols`, `both`, `shares`, `k`, `v`, `p`, `m` (as `metric` in the loop but `m` in other cells) | `table_columns`, `better_half`, `choice_shares`, with the nested join split in two named steps (the inner `", ".join(... value_counts(normalize=True).items())` per dimension) | The nested join with f-string is a 3-line expression | Same strings | none |
| G-34 | 783-798 | explain / names | text-only + rename | `q`, `dev`, `qd`, `d`, `rank`, `top15`, `ever`, `gone` | `quarter_ends`, `developed_names`, `quarter_caps`, `rank_by_cap`, `top15`, `ever_listed`, `no_cap_now`; add comments: "only quarter-end months", "before a company was classed as developed its cap is ignored", "company is in the top 15 if its rank is 15 or better in any quarter" | `rank <= 15).any()` with a boolean DataFrame is a trick for beginners | Same operations | none |
| G-35 | 795-796 | structure | restructure | Two list comprehensions with the same sub-expression `qd[t][rank[t] <= 15].index.min()/.max()` | `in_top = {t: qd[t][rank[t] <= 15].index for t in top15}` then `.min().strftime(...)` / `.max().strftime(...)` | Names "the months a company was in the top 15" once | Same data | none |
| G-36 | 799-800 | explain | text-only | `ever = mcap.notna().any(); gone = int((ever & mcap.iloc[-1].isna()).sum())` | Comment: "ever = has a market cap at some date; gone = ever had one but none in the last month" | clear | comment | none |
| G-37 | 818-821 | structure | restructure | `pd.concat([pd.Series(...).to_frame().assign(Rule="Excluded"), pd.DataFrame({...list comprehension with a conditional inside f-string...}, index=list(...)).assign(...)])` | Two named tables: `excluded = pd.Series(MS_EXCLUDE, name="Reason").to_frame().assign(Rule="Excluded")`; `limit_text = {t: f"market cap above ${limit:,}m blanked" + (f" until {until}" if until else "") for t, (limit, until) in MS_MCAP_LIMIT.items()}`; `errors = pd.Series(limit_text, name="Reason").to_frame().assign(Rule="Market cap error")`; `rules = pd.concat([excluded, errors])` | Four short lines instead of a 4-line nest | Same values and row order (dict order = `.values()` order) | none |
| G-38 | 824-825 | structure | restructure | One call mixing dict comprehension with an f-string conditional | `standin_text = {name: (f"until {date:%b %Y}" if date is not None else "whole sample") for name, date in data["proxy_until"].items()}` on its own line; then `show(pd.Series(standin_text, name="Stand-in used").to_frame(), ...)` | readable | same | none |
| G-39 | 832-839 | names | rename | `split_rows`, `m_`, `lo, hi` | `in_window` for the mask. The first loop element builds `f"{REGIMES[0][0]} (unseen ...)"` with `REGIMES[0][1], REGIMES[0][2]`: unpack first: `first_name, first_start, first_end = REGIMES[0]` | Indexing `[0][1]` is cryptic | same | none |
| G-40 | 840-842 | explain / names | text-only + rename | `from_date(d, start)`; `first`; the dict comprehension with `getattr(v, "index", None)` and `isinstance(..., pd.DatetimeIndex)` | Docstring (below), rename `d`->`data_dict`, `v`->`item`; split into a loop: `for name, item in data_dict.items(): if isinstance(getattr(item, "index", None), pd.DatetimeIndex): cut[name] = item.loc[first:] else: cut[name] = item` | `getattr(v, "index", None)` is a trick to ask "does this have a date index?" | Same keys, same order, same slice | none (`from_date` is used again at 877, 907 only) |
| G-41 | 844-856 | names | rename | `sub_rows, sub_runs`, `d_s, r_s, b_s, rf_s`, `gdx_first/gdx_start` | `later_start_rows, later_start_runs`, `data_later`, `returns_later`, `bench_later`, `rf_later`. `sub_runs` is read at 879 (rename there as well) | "sub" and "_s" mean nothing | locals | none |
| G-42 | 845-846 | explain | text-only | `gdx_first = data["proxy_until"].get("GDX")` | Comment: "proxy_until holds, for each benchmark, the last month that still uses a stand-in; None = the ETF has data for the whole sample" (check wording against core.py) | Explains why `.replace(day=1)` | comment | none |
| G-43 | 872-946 (Yahoo cell) | structure | notebook-layout | One cell of 75 lines mixing download, two comparison tables, the survivorship note and a chart | Split into 3 cells: (a) download + replication tables (872-896), (b) clean-window comparison and survivorship note (898-930), (c) chart (931-946). Needs `data_y`, `res_y`, `cmp`, `runs`, `d_10` shared through the kernel (they are) | Shorter cells with one purpose each; execution order and outputs are unchanged, but **cell boundaries change, the notebook JSON changes**: group decision | Output order identical (print/small/show/figure in the same sequence) | `build_notebook.py` only; check `tests/test_notebook.py` for cell counts |
| G-44 | 872-876 | explain | text-only | `try ... except Exception as err:` | Keep; add comment explaining that Colab may block downloads (already partly there). Fine as is | - | - | none |
| G-45 | 877-879, 883, 885 | names | rename | `d_10`, `res_10`, `b_10`, `cmp`, `runs` | `data_from_2010`, `result_ms_2010`, `bench_2010`, `comparison`, `curves` (the dict used by the chart, label -> monthly returns) | `cmp` is a Python-2 built-in name; `runs` unclear | locals | none |
| G-46 | 888-893 | structure | restructure | `same = [len(set(...) & set(...)) for t in ...]` and `only_ms = pd.Series([x for t in ... for x in ... if x not in ...]).value_counts()` (comprehension with 2 `for` and an `if`) | Explicit loops with names: `shared_counts = []`; `for rebalance_date in result_ms_2010["holdings"]: ms = set(...); yahoo = set(...); shared_counts.append(len(ms & yahoo))`; and `only_ms_list = []`; two nested `for` + `if` appending. Comment "holdings = {decision date: list of company ids}" | Double comprehension with filter is the classic hard-to-read case | Same elements in the same order (outer loop over dict, inner over list). `value_counts()` ties keep that order, so keep the order | none |
| G-47 | 898-915 | names / explain | rename + text-only | `bf`, `dec`, `uses_bf`, `n_bf`, `n_all`, `last_bf`, `clean` | `backfilled`, `decision_dates`, `holds_backfilled`, `n_backfilled`, `n_holdings`, `last_backfilled`, `clean_start`; comment block: "backfilled[t, company] is True when that month's share count was copied back from the earliest known count" | Explains the whole idea in words | locals. `clean` is used in f-strings at 911-915: rename consistently | none |
| G-48 | 904 | structure | restructure | `last_bf = max((i for i, u in enumerate(uses_bf) if u), default=-1)` | `last_backfilled = -1` then `for i, flag in enumerate(holds_backfilled): if flag: last_backfilled = i`. Same result (max of increasing indexes = last True) | Generator + `max(..., default=)` is advanced | Identical integer | none |
| G-49 | 905-906 | explain | text-only | `if 0 <= last_bf < len(dec) - 4:` and `dec[last_bf + 1] + pd.Timedelta(days=1)` | Comments: "only compare if some back-filled holdings exist and at least 4 rebalances follow them; the clean window starts the month after the next decision date" (confirm the `- 4` meaning with the author: it is not explained anywhere) | The magic number 4 is unexplained | comment | none |
| G-50 | 907-908, 913 | names | rename | `d_y, d_m, r_y, r_m, cmp2` | `data_yahoo_clean, data_ms_clean, returns_yahoo_clean, returns_ms_clean, comparison_clean` | clear | locals | none |
| G-51 | 918-930 | explain / names | text-only + rename | `ylist`, `res_m`, `d_u`, `cagr` lambda, `gap, univ`, `missing`, `names` | `yahoo_companies`, `result_ms_clean`, `data_yahoo_universe_only`, `def annual_growth(returns)` with docstring, `gap_pt`, `universe_pt`, `missing_companies`, `missing_names`. Comment: "blank the market caps of every company not in the Yahoo list, so the Morningstar run can only pick from Yahoo's companies" for line 921 | The survivorship step is a clever use of NaN masking: explain it | Same operations, same order; the `cagr` formula untouched (`(1 + r.dropna()).prod() ** (12 / r.dropna().size) - 1`) | none |
| G-52 | 922 vs 942-943 | duplication | arithmetic | The compound annual rate is written twice: `cagr` lambda (922) and `.add(1).prod() ** (12 / len(cmp)) - 1` (942) | Use the same helper in both: `annual_growth(cmp.iloc[:, 1])`. `1 + r` and `r.add(1)` are the same floats, `dropna()` is a no-op only if `cmp` has no NaN (not verified: `cmp` is built from two return series over the same index, could contain NaN in the first month). **Do not apply** unless a check shows no NaN: flagged `arithmetic` | Removes a second copy of the formula | Not guaranteed | none |
| G-53 | 931-946 (chart) | names / structure | rename | `blues`, `w`, `k`, `ls="--" if "Yahoo" in label else "-"`, `color=blues[min(k, 2)] if "Yahoo" not in label else SERIES[...]` | Compute `is_yahoo = "Yahoo" in label` once; `colour = SERIES[PRIMARY_BENCH][0] if is_yahoo else blues[min(k, 2)]`; `growth = cumulative(returns.to_frame(label))`. Comment: "three shades of blue for the Morningstar runs; dashed red-ish line for Yahoo" (check colour name from `SERIES`) | Two conditional expressions packed in call arguments | Same values | none |
| G-54 | 938 | explain | text-only | `FuncFormatter(lambda v, _: f"${v:g}")` | Comment "label the vertical axis as $1, $10, $100" | lambda with unused `_` | comment | none |
| G-55 | 940-943 | structure | restructure | `gap_txt` built with two long inline compounding formulas | Compute `yahoo_rate` and `morningstar_rate` as named lines first; then the f-string | Same arithmetic expressions, only assigned to names first: **not** arithmetic risk since the expressions are unchanged | Same | none |
| G-56 | 948-957 (app markdown) | explain | adds-text | List of app features OK | Leave. Optionally add one sentence: "You do not need the app to read the results; everything in it is also in this notebook." Only if group likes | - | adds-text | none |
| G-57 | 489-492, 579-583, 612-633, 755-782, 806-817, 826-831, 858-871 (markdown) | explain | text-only | Long markdown paragraphs mixing definitions with results | Do not change (output text). One possible `adds-text` addition before the parameter study code: a 3-line "how to read the heat map" paragraph (rows = number of miners, columns = share in miners, darker = higher Sharpe ratio, outline = our design). Text for it below | The chart's code is the hardest for a reader and the caption is only below the chart | adds-text only | none |

## Proposed docstrings and comments

Style: British English, short sentences, each finance term explained once.

**Regime cell (493)**
```python
# Compare strategy and benchmark in each period (the three study periods plus the full sample).
# For each period we keep only the months that fall inside it, then compute the usual statistics.
# "Alpha" is the return the strategy earned beyond what 40% GDX / 60% IEF would have earned;
# a benchmark cannot have alpha against itself, so those two cells are left empty.
```

**Drawdown cell (533)**
```python
# Drawdown = how far a series stands below its previous highest value, as a percentage.
# 0% means "at a new high"; -30% means "30% below the best value so far".
drawdown = wealth / wealth.cummax() - 1
```

**Turnover (548)**
```python
# Turnover = the value bought plus the value sold at each rebalance, as a share of the portfolio.
# The first month is dropped because it is only the first purchase of the portfolio, not a rebalance.
```
(Check the second sentence against `core.backtest` before using it.)

**Fee table (552)**
```python
# Fund fee per year for each share class. The label shows the all-in cost for an investor
# (fund fee + bond ETF fee + trading). Everything else is held at the base case.
```

**Cost table (561)**
```python
# Trading cost per trade in basis points (1 bp = 0.01%) for: US shares, non-US shares, Treasury ETF.
# Each case is run with monthly, quarterly and annual rebalancing.
```

**Robustness (584)**
```python
# Each entry changes ONE setting of the default strategy; the others stay as they are.
# The text on the left is the table's row label; the dictionary on the right holds the changed settings
# (they are the options of backtest()). An empty {} means "no change": the default strategy itself.
```

**Parameter study (634)**
```python
# The study runs every combination of the six design choices (720 in total).
# Each design gets a Sharpe ratio (return per unit of risk) in four periods:
#   in  = 2010-2017 (used to rank the designs)   out = 2018 onward   pre = 2000-2009   full = all months.
# rank_* = 1 for the highest Sharpe ratio in that period.
```

**`rho` / `rank_correlation`**
```python
def rank_correlation(period_a, period_b):
    """How similarly two periods rank the designs by Sharpe ratio.
    +1 means the same order, 0 means unrelated, -1 means opposite order (Spearman rank correlation)."""
```

**`DIM` -> `DIMENSION_LABELS`**
```python
# Plain-English names for the six design choices, used as row headings in the study tables.
```
**`CHOICE` -> `CHOICE_LABELS`**
```python
# Plain-English names for the values of each choice (the miner share and N are shown as numbers instead).
```
**`DESIGN_NAMES` -> `DESIGN_COLUMN_NAMES`**
```python
# Short column headings for the tables that list individual designs
# (e.g. "rank_in" is shown as "Rank 2010-2017").
```
**`DESIGN_FMT` -> `DESIGN_COLUMN_FORMATS`**
```python
# How each of those columns is printed: miner share as a percentage, ranks as whole numbers,
# Sharpe ratios and t-stats with two decimals.
```

**`choice`**
```python
def choice(dimension, value):
    """Return the text shown for one value of one design choice.
    The miner share is shown as a percentage (0.4 -> "40%"); words such as "equal" or True
    are translated with the table above; any other value (such as N = 10) is simply printed."""
```

**`design_view`**
```python
def design_view(designs):
    """Return a copy of a table of designs with readable words instead of codes,
    ready to display: "equal" -> "Equal", True -> "Yes", and short column headings."""
```

**Coverage cell (783)**
```python
# A miner is listed if it was among the 15 largest developed-market miners by market cap at any quarter-end.
# Before a company's HQ counted as developed (DEVELOPED_FROM), its market cap is ignored here.
```

**`from_date`**
```python
def from_date(data_dict, start):
    """Cut the whole data set so that the strategy starts later.
    The first decision is taken at the month-end before `start`; everything dated earlier is removed.
    Items that are not tables over time (e.g. lists of settings) are kept unchanged."""
```

**Yahoo clean-window block (898)**
```python
# Some Yahoo share counts were copied back to earlier months ("back-filled"). We find the last rebalance
# that held such a company and compare the two data sources only from the month after it,
# when no Yahoo holding depends on a back-filled count.
```

**Survivorship block (916)**
```python
# Question: how much of the gap between Yahoo and Morningstar is only because Yahoo's list of companies is
# shorter (it lacks acquired companies)? To see it, we run Morningstar again, but with the market cap of every
# company outside the Yahoo list blanked out, so it can only choose from the Yahoo companies.
```

**`annual_growth` (the `cagr` lambda at 922)**
```python
def annual_growth(returns):
    """Compound annual growth rate: the yearly rate that turns 1 into the final value of the monthly returns."""
```

**Proposed new markdown (adds-text) before the heat-map cell (G-57)**
> **Reading the heat maps.** Each square is one design: rows are the number of miners (N), columns the share of
> capital held in miners. Darker squares have a higher Sharpe ratio. All four panels use the same colour scale, so
> they can be compared. The black outline marks the group's design (N = 10, 40%).

## Cross-slice notes

* `finding`, `small`, `show`, `titled`, `sstyle`, `minus`, `num`, `PCT1`, `BP1`, `RATIO2`, `INT0`, `PERF_FMT` are
  used in every cell: slice owners of the helper cell should document them once, and the helper names should not
  be changed in this slice.
* The single letter `m` means three different things in this slice and others: a True/False mask (497, 516,
  835), a dictionary of statistics (557, 568, 602). Rename consistently across cells (`in_period` vs `stats`).
* `d` is both the "our design" row (640) and a loop variable (787, `from_date(d, ...)`). Because a Colab user
  can run cells out of order, a reused global like `d` is a real hazard: renaming it to `our_design` fixes it.
* The "years" denominator `len(strat) / 12` appears in earlier cells too (before line 489): define `years` in the
  main-run cell once, if the owner of that slice agrees.
* `ref("...")` and `sec("...", ...)` cross-references are fine.
* Line lengths: lines 498, 508, 537, 544, 689, 723, 730 exceed 120 characters. Splitting them is free (text only).
* `param_study` returns `rank_in` (it is used at 705 without being created in this slice): confirm and mention in the
  comment at 636.

## Decisions for the group

1. **Splitting the Yahoo cell (G-43).** Changes cell boundaries (not any printed result). Recommended: yes, 3 cells.
2. **Renaming notebook-only constants** (`DIM`, `CHOICE`, `DESIGN_NAMES`, `DESIGN_FMT`) to long readable names: no
   effect on app or tests; recommended yes.
3. **Unifying the two compound-rate formulas (G-52):** not recommended unless a NaN check passes.
4. **`- 4` in the clean-window rule (line 905):** the meaning ("at least four rebalances after the last back-filled
   one") is a design choice not explained anywhere; the group should confirm the wording, not the number.
5. **Replacing lambdas / nested comprehensions with loops (G-02, G-19, G-31, G-46, G-48):** more lines but easier
   for non-programmers; the group should decide how far to go. G-31 needs an offline dtype check before use.
