# Slice F: build_notebook.py lines 1-488

Line numbers refer to `build_notebook.py`. Code inside `code("""...""")` is what the Colab reader sees.

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| F-01 | 428 | explain | text-only | Comment says `the three periods used in Sections 7 and 10`. Actual numbers are 8 (Returns by regime) and 11 (parameter study): the comment is stale and wrong. | `# faint bands: the three periods of the parameter study (see Returns by regime and the parameter study)` (no hard-coded numbers) | A wrong cross-reference misleads the reader; numbers in code comments cannot follow `NUM`. | Comment only. | none (check no test greps this comment; `tests/test_notebook.py` only does `ast.parse`) |
| F-02 | 462, 470 | dead-code / explain | restructure | `fmt = PERF_FMT   # also used by the tables further down` then `show(perf, fmt, ...)`. `fmt` is never used again in the notebook (grep: only line 470). The comment is false. | Delete line 462 and write `show(perf, PERF_FMT, ...)`. | Removes a pointless alias and a false comment. | Same object passed. | none |
| F-03 | 162 | dead-code | restructure | `PCT1S = num(1, pct=True, signed=True)` is built but never used (only occurrence in the repo). | Remove `PCT1S` from line 162. The `signed=` option of `num` is then unused too (grep `signed=`; only line 146/151 use it): remove it from `num` as well, which makes `num` simpler. | Fewer things to read. | Neither is called. | none (confirm with `grep -n "signed=\|PCT1S" build_notebook.py app.py tests`) |
| F-04 | 175 | names | rename | `def titled(fig, finding, ...)`: the parameter `finding` hides the global function `finding()` defined below. | Rename the parameter `headline`. | Two different things with one name is confusing. All callers pass it positionally (grep: no `finding=`). | Local parameter name only. | none |
| F-05 | 175, 184 | dead-code | restructure | `titled(..., ax=None, source=SOURCE)` and `end_labels(..., min_gap_frac=0.035, ...)`: no caller ever passes `ax=`, `source=` or `min_gap_frac=` (grep over `build_notebook.py`, `app.py`, `tests`). | Drop the `ax` and `source` parameters of `titled` (use `fig.axes[0]` and `SOURCE`); make `min_gap_frac` a plain constant `0.035` (or keep and document). | Fewer options to understand. | Defaults were always used. | none |
| F-06 | 169-172 | explain / names | text-only + rename | `sstyle(name)` has no docstring; unpacks `light, _, dash, width, short`; `ls` dict is cryptic. | Add docstring (below). Rename `ls` to `line_style`, `short` to `short_label`. Put the five-name unpacking in a comment: `# SERIES[name] = (light colour, dark colour, dash name, line width, short label)`. | The reader sees what each tuple slot means. | Same values. | none |
| F-07 | 184-196 | names / structure | rename + restructure | `f`, `lo`, `hi`, `gap`, `prev`, `pos`, `nme`, `y`, `v`; one-liner `y = max(f(v), prev + gap); pos[nme] = y; prev = y`; `f = np.log if log else (lambda v: v)`. | Names: `f`->`to_axis_scale`, `lo,hi`->`axis_bottom,axis_top`, `gap`->`min_gap`, `prev`->`previous_y`, `pos`->`label_y`, `nme`->`name`, `v`->`value`. Split the semicolon line into three lines. Replace the lambda by `def to_axis_scale(value): return np.log(value) if log else value`. Docstring below. | The algorithm (sort ends, push each label up by a minimum gap) becomes readable. | Same operations in same order; `np.log` on same floats. | none |
| F-08 | 133-135 | explain / names | text-only | `_NEG` regex has no explanation; `"\\u2212"` is cryptic. | Comment above `_NEG` (below) and docstring unchanged. Optionally name the constant `MINUS_SIGN = "\\u2212"`. | A beginner cannot read a lookbehind regex; say it in words. | Comment. | none |
| F-09 | 138-143 | explain / names | text-only | `cname`: `for _ in range(3):` with no reason; `width` untouched. | Comment: `# up to three times, because names can end "... Co Ltd Inc"`. Rename `nme` etc. not needed. | Explains why a loop strips a suffix. | Comment. | none |
| F-10 | 146-155 | structure / names | restructure | `num()` computes `v * (100 if pct else scale)` twice inside a nested conditional; `f`, `v`, `s`. | `factor = 100 if pct else scale` outside `f`; inside: `shown = v * factor`; `text = f"{shown:+.{dp}f}" if signed else f"{shown:.{dp}f}"`. Rename inner `f` to `format_value`, `s` to `text`. | One-line double conditional replaced by two steps. | Same multiplication `v * 100` or `v * scale` (same operand order, same float result). Not `arithmetic` risk because `v * factor` where factor is the same float. | none |
| F-11 | 158-161 | explain / names | text-only | `Y0, Y_IN, Y_SPLIT, Y_END = (int(x[:4]) for x in (START, STUDY_IN_START, STUDY_SPLIT, END))` and `P_PRE, P_IN, P_OUT = (... b % 100:02d ...)`. Cryptic names and an unexplained generator. | Add comments (below) and name the four years in a comment: `# years of: sample start, in-sample start, in-sample end, sample end`. Optionally spell out `P_PRE` etc. as `LABEL_BEFORE`, `LABEL_IN_SAMPLE`, `LABEL_AFTER` (used 12-13 times each in `build_notebook.py`, all inside the notebook strings, none in `app.py`; find/replace in the file). | The three study periods are the core of the validation; make them obvious. | Comment (rename is global find/replace of the same values). | `P_PRE/P_IN/P_OUT` used at lines 644-681 etc. (all in `build_notebook.py`); `Y_IN`, `Y_SPLIT` also appear in `app.py` as its own names: not shared, no change needed. |
| F-12 | 159-160 | explain | text-only | `REGIMES` is a list of 3 tuples (label, start, end) built from f-strings, with no description. | Comment above (below). | The reader knows what the tuples are before they see them used. | Comment. | none |
| F-13 | 164-166 | explain | text-only | `PERF_FMT` no description; `PCT1, RATIO2, INT0` names cryptic. | Comment: `# how each column of the performance table is shown` ; and one-line comment above `PCT1...` (below). | Names `PCT1` = percentage with 1 decimal is non-obvious. | Comment. | none |
| F-14 | 199-200 | explain | text-only | `RULE`, `TINT` undocumented; `RULE` has a comment, `TINT` none. | `# TINT: light blue background that marks the highlighted rows of a table`. | Says what each is for. | Comment. | none |
| F-15 | 203-208 | structure / names | restructure | `_fmt_for(col, f)`: `return INT0 if is_integer else RATIO2 if is_float else None` (chained conditional); `lambda v, f=f:` default-argument trick; no docstring. | Plain `if/elif`: `if is_integer_dtype(col): return INT0` / `if is_float_dtype(col): return RATIO2` / `return None`. Define the string formatter as a small named inner function `def from_template(v): ...` closing over `f` (rename `f` to `fmt_spec`, since the argument is a formatter, a template string or None). Docstring below. | Removes a chained ternary and the `f=f` trick (a beginner does not know why it is there). | Same branches, same order. | none |
| F-16 | 211-241 | structure / explain | restructure | `table()` is 30 lines: one 8-line style chain, a 3-way conditional lambda for `is_bold` (line 235, 128 chars), the last `sty.apply(lambda r: [... + ...] * len(r), axis=1)`. Docstring line 213 is 140 chars (over project width). | Split into named steps: (1) `formatters = {...}`; (2) `table_look = [...]` list of CSS rules with a comment per rule; (3) `def is_bold(label): ...` as a normal `def` with if/elif; (4) `def row_style(row): ...` returning the CSS string repeated per cell. Wrap the docstring to 120. Rename `sty` to `styled`, `cols` to `formatters`. | Order of operations stays; each step gets a name and a one-line comment. | Same Styler calls in the same order, same CSS strings. | none |
| F-17 | 235 | structure | restructure | `is_bold = bold if callable(bold) else (lambda v: v in bold) if isinstance(bold, (list, set)) else (lambda v: v == bold)` | `def is_bold(label):` <br>`    if callable(bold): return bold(label)` <br>`    if isinstance(bold, (list, set)): return label in bold` <br>`    return label == bold` | Chained lambdas are the hardest line in the helper cell. | Same tests, same order. Note `callable(bold)` is called per label exactly as before. | none |
| F-18 | 231 | structure | restructure | `df[c].dtype == object or str(df[c].dtype).startswith(("str", "string"))` | Keep logic, add comment `# text columns: Python objects or pandas string type`. | Explains why two tests. | Comment. | none |
| F-19 | 244-259 | explain | text-only | `small`, `show`, `finding` already have one-line docstrings; fine. `finding` HTML is a long f-string. | Keep. Optionally add a comment `# blue bar on the left, light blue background, bold "Finding."`. | Minor. | Comment. | none |
| F-20 | 116-127 | explain | text-only | `_fig_n, _tab_n = [0], [0]` (one-item lists as mutable counters) is a trick. | Comment: `# running numbers for "Figure n." and "Table n."; one-item lists so the functions below can add 1`. Preferred non-trick variant is `global`, but that adds a statement: leave as is with the comment. | Explains an idiom beginners do not know. | Comment. | none |
| F-21 | 93-106 | explain / names | text-only + rename | Setup cell: `pip` holds a result object; `import importlib.metadata as md`; bare `except Exception: pass`. | Rename `pip` to `install_result` and `md` to `metadata`. Add one comment line on top (below). Comment for the `except`: `# not in Colab (no secrets store): fine`. Existing comments are good. | `md` is also the name the builder uses for markdown cells; avoids confusion for developers; plain words for readers. | Names local to the cell. `md` in later cells? grep: `md.` only on line 105. | none |
| F-22 | 264-277 | explain / names | rename + text-only | Key results cell: `uni`, `mcap`, `res`, `strat`, `bench`, `rf`, `perf`, `S`, `B`, `p = lambda measure, name: perf.loc[name, measure]`, `years`, `turnover`, `cost_pa`. | Comments per line (below). Replace the lambda `p` by `def p(measure, name): ...` named `value_of` is nicer but `p` is used about 40 times in 2 cells: rename to `perf_value`. Rename `years` to `n_years`. Keep `S`, `B`, `uni`, `mcap`, `res`, `strat`, `bench`, `rf`, `perf` (used throughout the notebook) but explain them in a comment block at the first use. | The legend of abbreviations at the first cell where they appear is the single most helpful thing for a reader. | Same values. | `p(` used only in cells 'key' and later cells? run `grep -n "\bp(" build_notebook.py`: used in lines 279-296 only inside this cell; confirm before renaming. `S`, `B` used in many later cells: do NOT rename (see decisions). |
| F-23 | 277 | explain | text-only | `turnover = res["turnover"].iloc[1:].sum() / years` with comment `buys + sells in all assets, share of capital a year`. | Add why `.iloc[1:]`: `# skip the first month (the initial purchase is not turnover)`. Check against `core.py` before writing; if the reason is different, adjust. | Answers the obvious "why 1:". | Comment. | none |
| F-24 | 284-293 | structure | restructure | `key = pd.DataFrame({...})` repeats `PCT1(p("CAGR", S))` etc. for two columns with 7 row labels at the bottom (labels far from values). | Build as a list of rows: `rows = [("CAGR (compound annual growth)", PCT1(...), PCT1(...)), ...]` then `pd.DataFrame(rows, ...)`. | Label and its two values on the same line. | Same strings, same row order. | none |
| F-25 | 292-293 | explain | text-only | `table(key, None, f"...", bold=None, text=[]).set_properties(...)`: `None`, `bold=None`, `text=[]` unexplained. | Comment: `# no per-column formats (values are already text); no bold row; no left-aligned text columns`. | Explains three magic arguments. | Comment. | none |
| F-26 | 297-300 | structure | restructure | `notes = "".join(f"<li>{v}</li>" ...)` then a long f-string with `data.get("notes", {})`. | Add comment `# data notes (for example about back-filled values) shown as a bullet list`. | Why the list exists. | Comment. | none |
| F-27 | 335-337 | structure / names | restructure | `held = pd.DataFrame({t: pd.Series(1, index=h) for t, h in res["holdings"].items()}).T.reindex(columns=uni.index).fillna(0)` (123 chars) then `held[held.apply(lambda c: c[c > 0].index.min()).sort_values().index]`. | Three steps: `rows_by_date = {date: pd.Series(1, index=tickers) for date, tickers in res["holdings"].items()}`; `held = pd.DataFrame(rows_by_date).T.reindex(columns=uni.index).fillna(0)`; `first_entry = held.apply(lambda col: col[col > 0].index.min())`; `held = held[first_entry.sort_values().index]`. Add the table meaning in a comment (below). | Names `t`, `h`, `c` become dates, tickers, columns. | Same operations in same order. | none |
| F-28 | 340 | names / explain | rename | `cells = np.where(royal[:, None] & (held.T.values > 0), 2, held.T.values)` (also `cells` clashes with builder's `cells` list; different namespace but confusing when searching the file). | Rename `cells` to `shading`, `royal` to `is_royalty`; compute `grid = held.T.values` once. | One name per concept; `0/1/2` meaning already in the trailing comment, keep. | `held.T.values` is the same array each time. | none |
| F-29 | 346-347 | names | rename | `years = [i for i, d in enumerate(held.index) if d.month == 12 and d.year % 5 == 0]` (reuses name `years` that holds a float in the previous cell). | `tick_positions`, with comment `# x-axis ticks: December of every fifth year`. Put `ax.grid(False)` on its own line. | Name says what it holds; semicolon split. | Same values. Check `years` is not used later in notebook (grep shows no variable use after this). | none |
| F-30 | 348-350 | names | rename | `always = [... if held[t].mean() > 0.9]` | `almost_always_held`; comment `# held in more than 90% of the quarters`. Then `' and '.join(always[:2])` is used 3 times: `names = ' and '.join(...)`. Note: it is used in f-strings with conditional; keep structure. | Makes the 0.9 and `[:2]` meaning clear. | Same. | none |
| F-31 | 355-360 | names / structure | rename | `n_held = held.sum()`, `most = pd.DataFrame({...})` with four list comprehensions over `held.columns` each calling `uni.loc[t, ...]`. | Rename `n_held` to `quarters_held`, `most` to `most_held`; add comment `# one row per miner ever held`. Keep comprehensions (readable). | Clearer names. | Same. | none |
| F-32 | 365-367 | names | rename | `last_rb`, `hold`, `w_now`; `w_now = res["weights"].loc[res["weights"].index[res["weights"].index > last_rb][0]]` (nested indexing, 3 times `res["weights"]`). | `weights = res["weights"]`; `first_month_after = weights.index[weights.index > last_rb][0]`; `weights_now = weights.loc[first_month_after]`. Rename `last_rb` to `last_rebalance`, `hold` to `held_now`. Note `last_rb` and `rb` are used elsewhere? grep before renaming. | Nested index expression becomes two named steps. | Same lookups. | grep `last_rb\|w_now\|\bhold\b` in build_notebook.py: only used in this cell and in the Finding below (check before applying). |
| F-33 | 368-376 | structure | restructure | `now = pd.DataFrame({... 6 list comprehensions, each `for t in hold`}).sort_values(...)`; then `now.loc["IEF"] = [...]` and `now.loc["Total"] = [...]` with 6-element positional lists. | Comment on the two `.loc` lines: `# columns in order: Company, HQ, Metal, Type, Market cap, Weight`. | The positional lists are fragile and unreadable without the column order. | Comment. | none |
| F-34 | 386-393 | names / structure | rename + restructure | `W`, `mw`, `sleeve`, `srt`, `conc`; `srt = -np.sort(-mw.to_numpy(), axis=1)` (negate twice trick); `srt[:, :5].sum(axis=1)` computed twice; `(mw.div(sleeve, axis=0)) ** 2` has needless parentheses. | `weights`->`W` stays? W only used here (check) so rename `W`->`weights_by_month`, `mw`->`miner_weights`, `sleeve`->`miner_sleeve`, `srt`->`sorted_weights`. Add `top5 = sorted_weights[:, :5].sum(axis=1)` once and reuse. Comment on the negation: `# negating before and after sorts largest first`. Drop the extra parentheses. | Removes a repeated expression and a trick. | `top5` is the same sum computed once: identical floats. Parentheses removal is syntax only. | grep `\bW\b\|\bmw\b\|\bsrt\b` after line 488: none (checked), safe. |
| F-35 | 392 | explain | text-only | `"Effective number of miners": 1 / (...** 2).sum(axis=1)` | Comment: `# inverse of the sum of squared shares: 10 when 10 miners are equally weighted`. (The caption below already says it; a comment next to the formula helps.) | Explains the formula where it is. | Comment. | none |
| F-36 | 394 | explain | text-only | `target = mw.iloc[0].max()   # equal weight at a rebalance` | Fine; keep. | | | |
| F-37 | 395-401 | names | rename | `rows = {}`, loop variables `label, lo, hi`, `c`; `rows` name reused in later cells; the same dict-of-columns construction is typed twice (conc columns, then rows). | `rows` -> `by_period`, `c` -> `period`, `lo, hi` -> `start, end`. Comment: `# average / maximum of each concentration measure inside each period, plus the full sample`. | Intent is stated. | Same. | none |
| F-38 | 396 | explain | text-only | `REGIMES + [("Full sample", conc.index[0], END)]` | Fine once REGIMES is explained (F-12). | | | |
| F-39 | 415 | restructure | restructure | `ax.plot(conc.index, conc['Largest miner'], **{**sstyle("Strategy"), "lw": 1.3})`: dictionary-merge trick, mixed quotes. | `style = sstyle("Strategy")` / `style["lw"] = 1.3  # thinner line than the default` / `ax.plot(conc.index, conc["Largest miner"], **style)`. | Dict-unpacking inside a call is a beginner trap. | Same keyword arguments. | none |
| F-40 | 419-420 | structure | restructure | Several statements per line with `;`: `...PercentFormatter(1.0, decimals=0)); ax.set_ylim(0, 0.08)`. | One statement per line (also lines 347, 437, 441?). Comment for `set_ylim(0, 0.08)`: `# fixed 0-8% scale so the drift is visible`. Verify the reason before writing. | Semicolons hide steps. | Same calls. | none |
| F-41 | 426-447 | explain / structure | text-only | Cumulative cell: `k % 2 == 0` alternates shading; midpoint computed as `pd.Timestamp(lo) + (pd.Timestamp(hi) - pd.Timestamp(lo)) / 2`; `FixedLocator([0.5, 1, ...])` ; `lambda v, _: f"${v:g}"`; `last`. | Comments (below). Rename `k` to `band_number`, `lab, lo, hi` to `label, start, end`, `c` to `column`; compute `start, end = pd.Timestamp(lo), pd.Timestamp(hi)` once. Rename `last` to `final_values`. | The midpoint formula is the hardest line; with `start/end` it reads as "start + half the length". | Same Timestamp arithmetic. | none |
| F-42 | 441-443 | structure | text-only | Finding uses hard-coded column names `'GDX (VanEck Gold Miners)'` and `'Gold (GLD; LBMA gold before 2004)'` (long keys in two places). | Comment: `# these two names are the column labels from benchmarks()`. | Explains where the strings come from. | Comment. | none |
| F-43 | 448-450 | structure | restructure | `ends = pd.DataFrame({"Starts": [series[c].first_valid_index().strftime("%b %Y") for c in series.columns], "Value of $1 at end ($)": wealth.ffill().iloc[-1].values}, index=series.columns)`; `wealth.ffill().iloc[-1]` computed three times in the cell (lines 439 via end_labels, 440, 450). | `last = wealth.ffill().iloc[-1]` already exists at 440 (named `last`); reuse `last.values` on line 450 and reorder so `last` exists. `end_labels` stays (it does its own ffill). | One calculation, one name. | Same Series; `.values` identical. | none |
| F-44 | 463-464 | names | rename | `d_cagr`, `better = [sstyle(n)["label"] for n in perf.index if ...]` | `cagr_gap` and `higher_sharpe`; comment `# series whose Sharpe ratio is higher than the strategy's`. | Names state the meaning; `sstyle(n)["label"]` gets a comment (`short chart label`). | Same. | none |
| F-45 | 472-487 | names / structure | rename + restructure | Lollipop figure: `nme, v, i, col, col_, f_, lo_, hi_`; trailing-underscore names; `(col == "Max drawdown")` boolean multiplied into a float; list reversed `[::-1]` unexplained; `4` panels by `zip` of two lists. | `measures = [("CAGR", PCT1), ("Ann. volatility", PCT1), ("Sharpe ratio", RATIO2), ("Max drawdown", PCT1)]` and `for ax, (measure, show_value) in zip(axes, measures)`. Names: `nme`->`name`, `v`->`value`, `i`->`row`, `col_`->`dot_colour`, `lo_,hi_`->`left,right`. Replace boolean trick with `room = 0.12 * (right - left) if measure == "Max drawdown" else 0` then `set_xlim(left - room, right)`. Comment on `order`: `# reversed so the first series is drawn at the top`. Comment on `"#B9B7AF"`: `# grey for all series except the strategy and its benchmark`. | The bool-times-float trick is a classic confusing line. | `0.12*(r-l)*True == 0.12*(r-l)` exactly and `*False == 0.0` and `left - 0.0 == left`: identical floats. | none |
| F-46 | 17-25 | explain / names | text-only + rename | `assumptions_rows`: regex `r"^\| ([0-9]+(?:-[0-9]+)?) \| ([^|]+) \| ([^|]+) \|"`, `m`, `n, area, short`. Docstring is fine. | Add a comment above the regex (below); rename `m` to `match`. | Regex explained in words. | Developer-only code. | none |
| F-47 | 28-29 | explain | text-only | `ASSUMPTIONS_TABLE` built by string concatenation. | One comment: `# a markdown table: header, separator line, then one line per assumption`. | | | none |
| F-48 | 34, 36-48 | explain / names | text-only | `md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell`; `sec`, `ref` without docstrings; `NUM` dict comprehension; `END_YEAR` regex at line 14. | Docstrings for `sec` ("heading line `## n. Title` with the section number") and `ref` ("the text `Section n`, so cross-references follow renumbering"). Comment for `md, code`: `# short names for "markdown cell" and "code cell"`. Rename `ORDER` entries are keys: keep. | Developer readability. | Comments/docstrings only. | none |
| F-49 | 50 / 960 | names / structure | rename | The list of notebook cells is called `cells` (50) and the notebook code defines `cells` as a numpy array (340). Same name in two programs. | Rename the notebook-side variable (F-28) rather than the builder's. | Avoids a search hit in the wrong place. | | none |
| F-50 | 86 | structure | restructure | `""" + APP_URL + """ · Source code: """ + REPO_URL` string concatenation inside a triple-quoted markdown cell while the rest of the cell is a plain string. | Make the cell an f-string (`md(f"""...""")`): it already contains `{ref(...)}` placeholders? Lines 61-82 use `{ref(...)}` inside a normal `md(f"""` -- check: the cell starts with `md(f"""`. So replace the concatenation with `{APP_URL}` and `{REPO_URL}`. | Consistent with the rest of the cell. | Same text. | none |
| F-51 | 108-111 | explain | adds-text | Cell 'Strategy and data code' is followed by a 1,400-line `core.py` cell with no map. | New markdown (below) listing, in order, the parts of `core.py` (universe, data loaders, ranking, backtest, performance measures, style constants). Needs input from the slices that cover `core.py`: the coordinator should merge. | The grader scrolling past 1,400 lines needs a table of contents. | New text only. | none |
| F-52 | 113-115 | explain | adds-text | The "Figure and table style" markdown is short. | Add one sentence before the style cell: "The cell below only draws things; it contains no strategy logic." (below) | Tells a non-programmer they can skip it. | New text only. | none |

## Proposed docstrings and comments

### Builder (developer-facing)
```python
# --- section numbers ---------------------------------------------------------------------------
# Headings and cross-references take their numbers from ORDER, so adding a section renumbers
# everything automatically.
def sec(key, title):
    """The heading line of a section, for example '## 5. Portfolio'."""

def ref(key):
    """The words 'Section n' for a cross-reference; they follow any renumbering."""

def assumptions_rows():
    """Read ASSUMPTIONS.md and return one (number, area, in-short) tuple for every table row in it."""
    # A row looks like:  | 12 | Area | short sentence | ...   (the number may be a range such as 3-5)
```

### Setup cell
```python
# Install the Yahoo Finance package quietly; show the error text only if the installation failed.
...
# In Colab the data token is kept in the "Secrets" panel; copy it into the environment so the loader can use it.
# Outside Colab there is no such panel: ignore the error and read the data file from disk instead.
```

### Figure and table style cell
```python
mpl.rcParams.update(MPL_RC)      # fonts, grid and axis style shared by every figure (defined in core.py)
# Lines are drawn in the same colour order as SERIES, so each series always has the same colour.
SOURCE = (...)                   # the note printed under every figure

# Running numbers for "Figure n." and "Table n.". One-item lists so the functions below can add 1.
_fig_n, _tab_n = [0], [0]

# --- number formats -----------------------------------------------------------------------------
# A minus sign written as a hyphen looks like a dash. This pattern finds a hyphen that sits in front of a
# digit and is NOT part of a word or number (so "-3.2" changes but "2010-2017" does not).
_NEG = re.compile(...)

def minus(text):
    """Replace the hyphen of a negative number by a proper minus sign; leave ranges like 2010-2017 alone."""

def cname(name, width=30):
    """Shorten a company name for charts and tables: drop the share-class tail ('Shs ...') and endings such as
    Inc, Ltd, Corp, Limited, Co; cut names longer than `width` characters and add '...'."""
    # Repeat up to three times because some names end in two endings, for example "Co Ltd".

def num(dp=2, pct=False, signed=False, scale=1.0, suffix=""):
    """Return a function that turns a number into text.
    dp: decimals. pct: show a fraction as a percentage (0.123 -> 12.3%). scale, suffix: for other units
    (for example basis points). Missing values show as an en dash, and a tiny negative never shows '-0.0'."""

# Period labels. START / END are the sample dates, STUDY_IN_START / STUDY_SPLIT the study's in-sample years.
# Y0 = first year, Y_IN = first in-sample year, Y_SPLIT = last in-sample year, Y_END = last year.
Y0, Y_IN, Y_SPLIT, Y_END = ...
# The three periods of the parameter study as (label, first day, last day):
# before the design was fixed, in-sample, and after.
REGIMES = [...]
# Short labels of the same three periods, for example "2000-09", "2010-17", "2018-26".
P_PRE, P_IN, P_OUT = ...
# Ready-made formatters: PCT1 = percentage with 1 decimal; RATIO2 = number with 2 decimals; INT0 = whole number;
# BP1 = basis points (1 basis point = 0.01%) with 1 decimal.
PCT1, PCT1S, RATIO2, INT0 = ...
# How each column of the performance table is shown (percentages with 1 decimal, ratios with 2).
PERF_FMT = {...}

def sstyle(name):
    """Line colour, width, dash style and short label for a series name, taken from SERIES in the code above.
    Names not in SERIES are drawn in grey."""
    # SERIES[name] = (light colour, dark colour, dash name, line width, short label)

def titled(fig, headline, subtitle=None):
    """Put 'Figure n. <headline>' above the chart (n counts up by itself), an optional subtitle on the chart,
    and the source note underneath."""

def end_labels(ax, frame, min_gap_frac=0.035, log=False, values=False):
    """Write each series' name (and, if values=True, its final value) at the right end of its line.
    Labels would overlap where lines finish close together, so they are sorted by height and pushed apart
    by at least 3.5% of the axis height."""
    # last: the final value of every series, lowest first
    # For a log-scale axis the spacing is measured on the log scale, so it looks even on screen.

# RULE: thin grey line under table headers. TINT: light blue background for highlighted rows.
# Both are semi-transparent grey/blue so they look right in light and dark mode.

def _fmt_for(col, fmt_spec):
    """Pick how to show one table column: the formatter given for it (a function or a '{:.1f}' template),
    otherwise whole numbers for integer columns, two decimals for decimal columns, and text as it is."""

def table(df, fmt=None, caption="", bold="Strategy", highlight=(), hide_index=False, text=None):
    """Turn a data table into a styled, numbered table ('Table n.').
    fmt: how to show each column (see PCT1, RATIO2, num()).
    bold: which rows to print in bold: one label, a list of labels, or a rule (a function returning True/False).
    highlight: rows to tint light blue.
    hide_index: leave out the row labels.
    text: columns to left-align; by default every text column."""

def small(text):  # unchanged
def show(...):    # unchanged
def finding(...): # unchanged
```

### Key results cell
```python
# Load the data, run the strategy (40% miners, 10 largest, equal weight, 60% IEF, quarterly) and the benchmarks.
data = load_data(...)
uni = data["universe"]        # one row per candidate company: name, country, metal, royalty flag...
mcap = data["mcap"]           # month-end market caps, one column per company
res = backtest(...)           # the full result: monthly returns, holdings, weights, turnover, costs
strat = res["returns"]        # the strategy's monthly returns, net of costs and fees
bench = benchmarks(data, strat.index)   # monthly returns of the comparison mixes and ETFs
rf = data["rf"].reindex(strat.index)    # monthly T-bill (risk-free) return
series = pd.concat([strat, bench], axis=1)
perf = performance_table(series, bench[PRIMARY_BENCH], rf)   # one row of measures per series

# S, B: short names used throughout the notebook for the strategy and the primary benchmark.
S, B = "Strategy", PRIMARY_BENCH
# perf_value("CAGR", S) = the CAGR of the strategy, read from the performance table.
n_years = len(strat) / 12
# turnover: total buys and sells as a share of capital, per year (the first month, the initial purchase, is left out)
# cost_pa: trading costs per year, as a share of capital
```

### Portfolio cells
```python
# held: one row per quarterly rebalance date, one column per company; 1 = held after that rebalance, 0 = not.
# Columns are sorted by the date each company first entered the portfolio.
# shading: 0 = not held, 1 = held, 2 = held and a royalty / streaming company (shown in a different colour).
# x-axis ticks: December of every fifth year.
# almost_always_held: companies held in more than 90% of the quarters.
# --- Current holdings ---
# last_rebalance: date of the last rebalance. weights_now: the weights that take effect after it.
# --- Concentration ---
# miner_weights: each month's weight of every miner as a share of TOTAL capital (bonds excluded)
# miner_sleeve: the total miner weight that month (about 40%)
# sorted_weights: each month's miner weights, largest first (negating before and after sorting reverses the order)
# Effective number of miners: 1 / sum of squared shares; equals 10 when 10 miners have equal weight, less when
# a few positions dominate.
```

### Cumulative performance cell
```python
# wealth: value of 1 invested at the start (every series starts at 1)
# Shaded bands: the three periods of the parameter study, alternating light grey and white, each labelled at its centre.
# Draw the Strategy last so it sits on top of the other lines.
# Log scale: equal vertical distances mean equal percentage changes; ticks at 0.5, 1, 2, 4 ... 32.
```

### Performance measures / lollipop figure
```python
# higher_sharpe: series whose Sharpe ratio beats the strategy's (shown as a note in the Finding)
# Four small charts side by side, one per measure; each series is a dot on its own row, with the value written beside it.
# The strategy and its benchmark keep their colours; all other series are grey.
# The Max drawdown panel gets extra room on the left for the longer negative labels.
```

## Cross-slice notes
- `S`, `B`, `perf`, `strat`, `bench`, `rf`, `uni`, `mcap`, `res`, `data`, `fmt` (no longer), `rows`, `reg` are notebook-level names reused by every later cell; renaming `S`/`B` would touch dozens of lines in slices G-H (risk of missing one). Recommend documenting them (F-22) rather than renaming.
- `rows = {}` is reused as a name at line 395 and 563 (and others): each cell rebuilds it, so harmless, but different names per cell would help a reader searching.
- `fmt` / `small` / `show` / `table` / `PERF_FMT` / `P_*` are used by all later slices: their docstrings (above) are shared. `PERF_FMT` is used at lines 508, 572, 838 (fine).
- The core.py cell has no map; see F-51: needs a coordinated table of contents from the `core.py` slices.
- Semicolon-joined statements appear in many later cells too (e.g. 347, 419, 437, 441, 482, 521, 670): same advice as F-40.
- The stale `Sections 7 and 10` style of comment may exist elsewhere in code cells: grep `Section` inside code strings; only 428 found in my slice.

## Decisions for the group
1. Rename the short global names `S`, `B`, `p` (F-22)? Recommendation: keep `S` and `B` (documented), rename `p` -> `perf_value` (local to two cells).
2. Remove the unused `PCT1S`, `signed=` option, `ax=`, `source=` parameters (F-03, F-05)? Safe, but they are small "API" features; the group may prefer to keep them.
3. Rename the three period labels `P_PRE/P_IN/P_OUT` to words (F-11)? About 38 occurrences, all inside `build_notebook.py`.
4. Add the new markdown pointers (F-51, F-52)? They add visible text (new cells), so the group should approve and confirm "output unchanged" covers new explanatory markdown.
