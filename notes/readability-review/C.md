# Slice C review: core.py 538-1042 (Morningstar export, proxies, load_data)

Use sites checked by grep over `*.py` and `*.md`. Outside `core.py`, only these names are used:
`core.ETF_EXPENSE` (app.py:479, tests/test_core.py:83,652,662,718), `MS_EXCLUDE` and `MS_MCAP_LIMIT`
(build_notebook.py:818-821), `core._ms_wide` (morningstar/convert_export.py:23-24, tests/test_core.py:189),
`core._read_table` (tests 310-312), `core._resolve` (tests 843-848), `core.splice_proxies` (tests 648,661),
`core.cap_weighted_index` (tests 770,772). `PROJECT_STATE.md` 175 and 296-297 mention `MS_TICKERS`, `MS_SAME`,
`MS_OTHER_PRECIOUS`, `MS_EXCLUDE`, `MS_MCAP_LIMIT`, `MS_COUNTRY`. Everything else in the slice is used only
inside `core.py`, so local renames are free.

Token handling (`GITHUB_HOSTS`, `_read_table`): every proposal below keeps it byte-for-byte in behaviour (same
check, same header, same 404 message). Only comments and the docstring change there.

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| C-01 | core.py:538-543 | explain | text-only | Header says "wide monthly columns", no SecId definition | Replace by the block "Morningstar export: header" in the docstrings section (explains SecId, listing, why merge/exclude/relabel, proxy) | A reader meets "SecId" 30 times before it is defined | comments only | none |
| C-02 | core.py:545-552 | explain | text-only | `MS_SERIES` is a bare dict of codes | Add the per-row comment block below (what each label is) and a comment for `MS_SERIES_BY_NAME` | Explains ETF/fund/index labels (SHY, VFISX, IDX_GLD...) once | comments only | none |
| C-03 | core.py:558-559 | structure | text-only | The "ACWI stand-in" comment sits after `MS_TBILL_PATTERN`, far from the code it describes (core.py:897-906) | Move the two comment lines to just above `if "IDX_ACWI_GR" in other:` (line 897) | Comment next to the code it explains | comments only | none |
| C-04 | core.py:561-584 | explain | text-only | MS_TICKERS: no hint that duplicate tickers (EDV.TO, GG, AUY, KL, DGC, SAR, CEY, ACA, PVG, SMF, SAND, MAG) are deliberate and that ORDER matters | Add the comment block below; add "do not re-sort" | A grader sees `"GG"` twice and thinks it is a bug | comments only | none |
| C-05 | core.py:585-587 | explain | text-only | MS_SAME comment is correct but jargon-heavy | Replace with the plain text below | Says "secondary listing" in words | comments only | none |
| C-06 | core.py:622-648 | explain | text-only | MS_OTHER_PRECIOUS / MS_ROYALTY comments are terse; MS_ROYALTY's trailing comments are mis-aligned and mix "+ Elemental, Gold Wheaton" with unnamed IDs | Rewrite comments as below; give each royalty SecId a one-line name comment like MS_OTHER_PRECIOUS (names for 0P0001KF60, 0P0000J06O, 0P0001LWHN, 0P0000C5X6 are in the Morningstar file; the author must look them up) | Consistent, one name per line | comments only | none |
| C-07 | core.py:650-680 | explain | text-only | MS_EXCLUDE: values are strings shown in the notebook table (build_notebook.py:818) | Keep all strings (they are output). Only improve the comment above the dict (text below) | -- | comments only | none |
| C-08 | core.py:681-695 | explain | text-only | MS_MCAP_LIMIT: tuple meaning `(limit, until)` is explained only in the comment above, and `None` is unexplained | Add: "(limit in USD millions, last date the limit applies; None = always)" | The tuple has no field names | comments only | none |
| C-09 | core.py:707-717 `_resolve` | explain | text-only | One-line docstring; `globals().get("__file__", ".")` unexplained | Docstring and comment below | `__file__` does not exist in Colab, which is why the `.get` is there | comments only | none |
| C-10 | core.py:720 | explain | text-only | One-line trailing comment | Own comment block: why the token is limited to these three hosts (below). Keep the set and the name exactly | Security reasoning is visible | comments only; the set value is not touched | none |
| C-11 | core.py:723-743 `_read_table` | explain/names | text-only + rename (locals) | `src`, `resp`, local `from urllib.parse import urlparse`; `url = urlparse(path)` shadows meaning | Docstring below; rename `url`->`parsed_url`, `resp`->`response`, `src`->`file_or_bytes`; add 3 step-comments. Move the `urlparse` import to the top imports (cross-slice, see notes) | Steps readable: find file / maybe download / read table | pure rename of locals, same calls, same order | none (locals) |
| C-12 | core.py:741 | structure | text-only | `path.lower().split("?")[0].endswith((".xlsx", ".xls"))` | Comment: "ignore any ?query part of a URL, then look at the file ending". Optionally two lines: `file_name = path.lower().split("?")[0]` / `if file_name.endswith(...)` | One-liner packs three ideas | identical operations | none |
| C-13 | core.py:746-762 `_merge_repeated_secids` | explain/names | rename (locals) | `rep`, `vals`, `differ`, `data_cols` | `repeated_rows`, `numeric_values`, `n_differing_cells`, `data_columns`; docstring below. The `groupby(...).last()` line gets a comment "first non-missing from the latest file" (see note C-13) | Names say what they hold | rename only | none |
| C-14 | core.py:765-779 `_ms_delisting_month_ends` | explain/names | rename (locals) | `by_label`, `lab`, `d`, `out`; `order`/`labels` parameters unexplained | Docstring below; `lab`->`label`, `d`->`line_dates`, `out`->`delisting_month_end`; keep the parameter names (positional call at 882) | Parameters now explained | rename only | none |
| C-15 | core.py:782-800 `_ms_wide` | names/explain | rename (locals) | `rc`, `cc`, `months_of`, `values`, `ids`, `mcap` (in USD already x1e6) | `return_cols`, `mcap_cols`, `month_ends_of`, `numbers_of`; docstring below. Keep `value/100` and `*1e6` exactly as written (arithmetic risk if combined) | The scale changes (percent -> fraction, millions -> dollars) become visible | rename only | convert_export.py and tests call `_ms_wide` by name: keep the function name |
| C-16 | core.py:803-808 `_ms_label` | explain | text-only | Fine logic, terse docstring | Docstring below with the three cases | Three cases are numbered | text only | none |
| C-17 | core.py:811-817 `_ms_order` | explain/names | rename (locals) | `first`, `seen`, `present` | `primary_first`, `already_placed`, `present`; docstring says why order matters | Order is the precedence rule: say so | rename only | none |
| C-18 | core.py:820-845 `ms_universe` | names/explain | rename (locals) | `st`, `r`, `u`, `sid`, `rows`, `keep` | `stocks`, `row`, `our_row`, `sec_id`, `rows`, `keep_row`; split the long `keep = (...) \| ... & ~...` into three named lines (`is_gold_or_silver`, `is_whitelisted`, `is_excluded`) | The boolean now reads as a sentence. Only `isin` calls and `\|`, `&` kept in the same order | rename only; same boolean algebra | none (public name `ms_universe` unchanged; tests/app call it? grep: only core.py) |
| C-19 | core.py:837 | structure | restructure | `MS_OTHER_PRECIOUS.get(sid, "silver" if industry[sid] == "Silver" else "gold")` nested default | `default_metal = "silver" if industry[sid] == "Silver" else "gold"` then `.get(sid, default_metal)` | Removes conditional expression inside an argument | same value | none |
| C-20 | core.py:848-919 `load_morningstar` | structure | restructure | One 70-line function with 5 jobs | Keep ONE function but add numbered step comments (1 clean caps, 2 stocks, 3 frozen/delisted, 4 benchmark rows, 5 risk-free + stand-ins). Splitting into helpers is optional (decision D-1) | Reader can see the five stages | comments only (if not split) | none |
| C-21 | core.py:857-863 | names | rename (locals) | `info, rets, mcap = _ms_wide(paths)` and later `rets = pd.concat(...)`, `mcap` unchanged: the same name `rets` means "all rows" first, then "stocks + benchmarks" | Rename the first pair `raw_rets`, `raw_mcap`; later `rets` stays | One name = one meaning | rename only | none |
| C-22 | core.py:858-863 | explain | text-only | `bad`, `until` | `too_big`, `until_date`; comment says "Blank month-ends where the market cap is an obvious database error" | -- | rename only | none |
| C-23 | core.py:868-871 | names | rename (locals) | `stock_r`, `stock_m` (return / market cap), `order`, `labels` | `stock_rets`, `stock_mcap`, `sec_id_order`, `labels` | "_r" and "_m" are cryptic | rename only. Both names also used at 875-885, 908-917 only inside this function | none |
| C-24 | core.py:875-877 | explain | text-only | `frozen`: good comment already | Add one line defining "frozen": "the price did not move at all and the company is worth exactly the same as last month: the data feed has stopped" | -- | text only | none |
| C-25 | core.py:883-885 | dead-code | restructure (optional) | `if lab in stock_m.columns:` | Always true: `gone` keys come from `labels`, and every label is a column of `stock_m`. Either remove the test or keep it as a defensive guard (decision D-2) | Fewer lines | proven by construction (`labels` -> `stock_m.columns`); not testable against data without running | none |
| C-26 | core.py:888-895 | names/structure | rename (locals) | `names`, `series`, `tbill`, `other` | `export_names`, `benchmark_labels` (SecId -> label), `tbill_rows`, `benchmark_rets`; step comments: "known SecIds", "rows found by name", "T-bill by name pattern". The `tbill` regex expression is split over two lines now; keep | `series`/`other` are vague | rename only | none |
| C-27 | core.py:897-906 | names/explain | rename (locals) | `nr`, `gr_only`, `notes` dict with output text | `net_return`, `gross_only_months`; keep note strings as is (output); add comment from C-03 here | -- | rename only | none |
| C-28 | core.py:908-919 | names | rename (locals) | `keep`, `rf`, `from_export` | `in_window`, `risk_free`, `rf_from_export`. The attrs KEYS ("notes","rf","rf_from_export") stay (read at 1016-1019) | `keep` was already used in `ms_universe` with another meaning | rename only | none |
| C-29 | core.py:913 | structure | text-only | `rets["TBILL"].iloc[1:].notna().all()` | Comment: "iloc[1:] skips the first month, which is only the warm-up month before START and has no return" (confirm with author: first month is `start - 1 month`) | Explains the `1:` | comment only | none |
| C-30 | core.py:922-932 proxy tables | explain | text-only | Comment explains stand-ins but not what ETF_EXPENSE is, nor the units | New block below: define "proxy / stand-in", "expense ratio (annual fee, as a fraction: 0.0040 = 0.40%/yr)"; per-row comments for FUND_PROXIES; table lines | Units were missing | comments only | none (ETF_EXPENSE name used by app.py:479 and tests: keep) |
| C-31 | core.py:935-950 `cap_weighted_index` | names/explain | rename (locals) | `w`, `r`, `cols`; docstring dense | `weights`, `member_rets`, `columns`; docstring with a 2-company example (below). Keep `(w * r).sum(axis=1, min_count=1) / w.sum(axis=1, min_count=1)` as is | One-letter names in the key formula | same expression and order | tests call it positionally/with `rf` keyword: keep parameter names |
| C-32 | core.py:953-984 `splice_proxies` | names/structure | rename (locals) | `stand_ins`, `until`, `first`, `fill`, `proxy`, `idx`, `fund` | `stand_ins` keep; `until`->`switch_over`, `first`->`first_real_month`, `fill`->`months_to_fill`, `idx`->`index_row`, `fund`->`fund_row`. attrs key `"proxy_until"` unchanged (read at 1016). Add three step comments (build stand-ins / fill gaps / record switch-over) | Names say what they hold | rename only | none |
| C-33 | core.py:968-971 | explain | text-only | GDX stand-in only built when `mcap` given | Comment: "the GDX stand-in is built from the miners' own market caps, so it needs them" | -- | text | none |
| C-34 | core.py:987-1007 `load_data` | explain | text-only | Docstring lacks the keys of the returned dict | Add the key list (below) | The notebook reader sees `data["mcap"]` everywhere | text | none |
| C-35 | core.py:1010 `_load_source` | explain | text-only | No docstring, two very different branches in one function | One-line docstring + two step-comment headers ("Morningstar branch", "Yahoo branch"); optionally split into `_load_morningstar_source` / `_load_yahoo_source` (decision D-3) | -- | text (or same body moved) | tests call `load_data`, not `_load_source` (grep) |
| C-36 | core.py:1022 | names | rename (local) | `none = pd.DataFrame(False, ...)` | `no_backfill` | `none` looks like Python's `None` | rename only | none |
| C-37 | core.py:1028-1038 | names | rename (locals) | `px`, `close_m`, `rets` | `prices`, `miner_close`, `rets` keep; the dict KEYS `"close"`, `"adj"` stay (used outside) | `px` is cryptic | rename only | none |
| C-38 | core.py:1034 | dead-code | restructure (verify) | `shares[miners].reindex(columns=miners)` | `shares[miners]` already has exactly `miners` as columns, so the `reindex` looks redundant. Only valid if `load_shares` (slice B) returns unique columns; the author should confirm with the test suite | One operation fewer | If `miners` had duplicates the result would differ; `UNIVERSE.index` is unique, so identical. Prove with a tiny snippet before applying | none |
| C-39 | core.py:1031 | explain | text-only | Comment "a later first price = a new listing" | Keep; add "(so the share-count back-fill is not applied before it)" only if the author confirms that is the purpose in `load_shares` | -- | text | none |
| C-40 | core.py:707, 728 | duplication | restructure | `path.startswith("http")` appears in `_resolve` and `_read_table` | Leave as is (two lines). Optionally a tiny helper `_is_url(path)`. NOT recommended: churn | -- | -- | none |

## Proposed docstrings and comments

### C-01: new header (replaces lines 538-543)
```python
# --- Morningstar export ---------------------------------------------------------------
# Where the data come from. We downloaded a file from Morningstar Direct: one row per security, and
# one column per month for its return ("Monthly Return 2015-03 USD", in %) and its market cap
# ("Market Cap (in Mil) - Monthly 2015-03 USD", in millions of US dollars). It holds every stock
# Morningstar classes as Gold, Silver or Other Precious Metals & Mining (including companies that
# were later taken over or delisted), plus ETFs, funds and indices. The list of candidate miners is
# rebuilt from these rows every month.
#
# SecId: Morningstar's own ID code for ONE security, that is, one share line on one stock exchange
# (stocks start with "0P", funds with "F", indices with "X"). One company can have several SecIds
# (say a Toronto line and a Frankfurt line). The tables below are the only hand-made inputs; each
# one exists to fix a known problem in the raw export:
#   - relabel:  give a SecId our own ticker or a readable label (MS_SERIES, MS_TICKERS);
#   - merge:    several SecIds of one company become one column (MS_TICKERS, MS_SAME);
#   - exclude:  drop rows that are not gold/silver miners or whose data are wrong (MS_EXCLUDE,
#               MS_MCAP_LIMIT);
#   - correct:  fill in a field the export gets wrong or lacks (MS_COUNTRY, MS_ROYALTY, MS_OTHER_PRECIOUS).
```

### C-02: MS_SERIES and friends
```python
# Rows that are NOT single stocks: ETFs, mutual funds and indices. Left: Morningstar SecId. Right: the
# label used in the rest of the code.
#   SHY, IEI, IEF, TLH, TLT: US Treasury bond ETFs of increasing maturity (the bond part of the strategy);
#   AGG: broad US bond ETF;   ACWI: world stock ETF;   GLD: gold ETF;   GDX: gold-miners ETF;
#   VFISX, VFITX, VUSTX, VBMFX: old Vanguard bond funds, used as stand-ins before the ETFs existed;
#   IDX_GLD: gold price series;   IDX_ACWI_PR: MSCI ACWI price index (no dividends);
#   KONWAVE: a gold-equity fund we compare ourselves with.
MS_SERIES = {...}
# Two indices are found by their name instead of a SecId (they have no fixed SecId in our file).
MS_SERIES_BY_NAME = {...}
```
(The text for `MS_TBILL_PATTERN` stays; add "T-bill: short-term US government debt; its return is our risk-free rate".)

### C-03: ACWI comment, moved to above line 897
```python
# World-stock benchmark. We want the net-return index ("NR": dividends after withholding tax), which is
# what the ETF earns. For 2000 only the gross-return index exists; it overstates by about 0.3% a year.
# If neither exists, fall back to the price index.
```

### C-04: MS_TICKERS
```python
# Companies we already know by ticker (SecId -> our ticker). Through this table they keep the settings we
# gave them in our own list (royalty or not, silver, HQ country, trading currency, AngloGold's HQ move,
# write-offs).
# A ticker may appear twice (e.g. "GG"): two share lines of the SAME company. ORDER MATTERS: the line listed
# first has priority, and a later line is only used for months the first has no data. We list the home-exchange
# line first where the main export picked a secondary line.  Do not re-sort this table.
```

### C-05: MS_SAME
```python
# Same idea for companies we do not track by ticker: a secondary share line (Frankfurt, Stuttgart, OTC...)
# is mapped to the company's home-exchange line, taken from the supplementary export.
# Format: {secondary SecId: primary SecId}. Both end up in ONE column named after the primary line; the
# primary's data win, the secondary only fills months the primary lacks.
```

### C-06
```python
# Morningstar's "Other Precious Metals & Mining" group also holds platinum, diamond, titanium, copper and
# rare-earth companies. Only the gold and silver names below are kept (each reached a market cap of about
# $1bn at some point, so it could matter for the strategy), besides those already in our own list.
# SecId -> main metal.
...
# Royalty / streaming companies (they own a share of other miners' output instead of running mines) that are
# not in our own list. These get royalty = True, which the strategy's "royalty" choice then uses.
```

### C-07
```python
# Rows dropped completely, each with its reason (the reasons are shown in the notebook):
#   - duplicate share lines that carry the parent's whole market cap (would count one company twice);
#   - businesses that are not gold or silver mining;
#   - penny stocks with impossible market caps (tens of billions for a company worth a few million). Each was
#     found by comparing the reported market cap with last month's market cap grown by this month's return.
```

### C-08
```python
# Market-cap ceilings for companies whose database values are clearly wrong. Format:
#   SecId: (ceiling in USD millions, last date the ceiling applies or None = always).
# Any month-end above the ceiling is blanked, so the company cannot be picked on that bad number.
```

### C-09 `_resolve`
```python
"""Find a data file. Order: a web address is used as given; else a copy next to the notebook (current folder)
or next to this code; else the file in our GitHub repository (via REPO_RAW_URL). Returns a path or address."""
    # `__file__` (this file's own location) does not exist in Colab, hence the default ".".
```

### C-10 / C-11 `GITHUB_HOSTS`, `_read_table` (behaviour untouched)
```python
# The token below is a password for our private GitHub repository. It is sent ONLY to these three GitHub
# addresses, so it can never leak to any other website.
GITHUB_HOSTS = {"raw.githubusercontent.com", "github.com", "api.github.com"}

def _read_table(path):
    """Read a .xlsx or .csv file from a local path or from a web address, and return it as a table.

    If the address is in our private GitHub repository, a personal access token (a GitHub password) is read
    from the environment variable GITHUB_TOKEN and sent with the request. The token is sent only over HTTPS
    and only to GitHub's own hosts (GITHUB_HOSTS), never to any other address."""
    # Step 1: find the file. Step 2: download it if it is a web address. Step 3: read it as Excel or CSV.
```

### C-13 `_merge_repeated_secids`
```python
"""Make sure each SecId appears once, even when several export files list the same security (for example a
supplementary file that repeats some companies).

The files are combined cell by cell. For every field and month the LATEST file's value is used when it has
one; otherwise the earlier file's value is kept. A partial supplement therefore never erases history. If two
files give different values for the same cell, the later one wins and a warning gives the number of cells."""
```

### C-14 `_ms_delisting_month_ends`
```python
"""Find companies that stopped trading, and return {label: month-end of the delisting month}.

A company counts only if EVERY one of its share lines has a delisting date inside the loaded months (the
latest of them is used). Dates outside the loaded months (for example the placeholder 1900) are ignored.
`order` lists the SecIds, `labels` the column label of each (same length)."""
```

### C-15 `_ms_wide`
```python
"""Read the export file(s) and return three tables:
  info: one row per SecId, with fixed facts (name, country, type, delisting date...);
  rets: monthly returns, one column per SecId, as fractions (the file has percent: 5 means 0.05);
  mcap: monthly market caps, one column per SecId, in US dollars (the file has millions)."""
```

### C-16 `_ms_label`
```python
"""The column name a stock gets: (1) our ticker if we know the SecId; (2) else its company's home-exchange
SecId if it is a secondary line; (3) else its own SecId."""
```

### C-17 `_ms_order`
```python
"""Put the SecIds in order of priority: lines we know by ticker, then home-exchange lines, then the rest.
Order matters because when two lines of one company disagree, the earlier line is used."""
```

### C-18 `ms_universe`
```python
"""List the candidate miners found in the export: one row per company with name, HQ country, trading currency,
royalty flag and main metal (the same columns as our own list UNIVERSE).

A stock is kept if Morningstar classes it as Gold or Silver, or it is on our whitelist (MS_OTHER_PRECIOUS) or in
our own list (MS_TICKERS), and it is not in MS_EXCLUDE. Companies in our own list keep our settings; others get
theirs from the export (HQ: the Morningstar country unless MS_COUNTRY overrides it)."""
```

### C-20 / load_morningstar step comments
`# 1. Blank impossible market caps` / `# 2. One column per company (primary line first)` / `# 3. Treat takeover
and frozen-data months as "not trading"` / `# 4. Delisting month: no selection on that month-end` /
`# 5. ETF, fund and index rows` / `# 6. Cut to the backtest window, choose the risk-free series, add stand-ins`.

### C-30 proxy tables
```python
# Proxy (stand-in): a substitute series used for the months before a benchmark ETF existed, so the backtest can
# start in 2000. From the ETF's first real month the real ETF return is used; before it, the proxy is spliced in
# (see splice_proxies). All proxies come from the Morningstar export:
#   - Bond ETFs: long-running Vanguard funds with a similar maturity (already net of their own fees);
#   - GLD / ACWI: the gold price series and the MSCI ACWI net-return index (gross in 2000), minus the ETF's fee;
#   - GDX: built from the export itself: an index of all gold and silver miners, each weighted by its market cap
#     at the previous month-end, minus GDX's fee.
# ETF -> its stand-in fund / index
FUND_PROXIES = {...}
INDEX_PROXIES = {...}
# Yearly fee of each ETF (expense ratio) as a fraction: 0.0040 = 0.40% a year. Deducted monthly (fee / 12) from
# its stand-in, because an index earns the fee-free return.
ETF_EXPENSE = {...}
```

### C-31 `cap_weighted_index`
```python
"""Monthly return of an index of `members` in which bigger companies count for more.

Weights: each company's market cap at the PREVIOUS month-end, divided by the total. Example: A (cap 90) and
B (cap 10) returning +10% and 0% give 0.9*10% + 0.1*0% = 9%.
A company that had a market cap last month-end but has no return this month (taken over, delisted, data gap) earns
the T-bill rate `rf` that month, as in the strategy (assumption #5); its weight is not handed to the others.
Without `rf`, such companies are left out of that month."""
```

### C-32 `splice_proxies`
```python
"""Fill each ETF's history before it existed with its stand-in (see the proxy tables).

rf: monthly T-bill return, used by the GDX stand-in for members with no return in a month.
Records, per ETF, the month the real ETF takes over in rets.attrs["proxy_until"] (None = stand-in only)."""
```

### C-34 `load_data`
```python
"""Download everything the backtest needs and return a dictionary of month-end tables:
  "mcap": market cap of each candidate; "returns": monthly returns of candidates, ETFs, indices;
  "rf": monthly risk-free rate; "backfilled": share counts that had to be estimated (Yahoo only);
  "universe": list of candidates; "source": "yahoo" or "morningstar"; plus "notes" and "proxy_until" (Morningstar).
..."""
```
(Keep the existing paragraphs after it.)

## Cross-slice notes
- `from urllib.parse import urlparse` is imported inside `_read_table` (core.py:729); the top-of-file imports are in
  another slice (A). Moving it to the top is harmless. Same trick is not used elsewhere.
- `time` is imported at core.py:16; I did not check its use (outside my slice).
- `_finish` (core.py:508) and `load_shares` (core.py:459) are called from `_load_source`; their docstrings should say what
  they return since `_load_source` reads like a recipe that depends on them.
- The pattern `pd.to_datetime(...) + pd.offsets.MonthEnd(0)` (turn any date into its month-end) occurs in `_ms_wide`,
  `_ms_delisting_month_ends` and `load_morningstar` (`- pd.offsets.MonthEnd(1)`) and elsewhere in the file: a one-line
  explanation of "MonthEnd(0) = move to the end of this month" belongs in the first place it appears in the file.
- `PROJECT_STATE.md` lines 175 and 296-297 name `MS_TICKERS`/`MS_SAME`: do not rename these constants unless that file is
  updated too (AGENTS.md rule 6/numbers do not change, but the docs would go stale).
- Slice with the notebook cells in `build_notebook.py:818-821` consumes `MS_EXCLUDE` (values) and `MS_MCAP_LIMIT`
  (tuples): their structure is output-relevant, do not change it.
- The `PermissionError` message in `_read_table` refers to "Section 1" of the notebook: output text, keep.

## Decisions for the group
- D-1: split `load_morningstar` (70 lines) into 3-4 named helper functions (`_clean_stock_columns`, `_benchmark_rows`,
  `_choose_risk_free`), or keep one function with numbered step comments (C-20)? The split is the same operations in
  the same order, but it moves code and the notebook cell grows a few lines. My recommendation: step comments only.
- D-2: remove the always-true `if lab in stock_m.columns` guard (C-25), or keep it as a defensive habit?
- D-3: split `_load_source` into a Morningstar function and a Yahoo function (C-35)?
- D-4: rename the long-lived constants (`MS_SAME` -> `MS_SECONDARY_TO_PRIMARY`, `MS_TICKERS` -> `MS_SECID_TO_TICKER`)?
  Only `core.py` and `PROJECT_STATE.md` 175/296-297 would change; no test or app use. Not needed if the comments in C-04/C-05
  are added.
- D-5: C-38 (`reindex(columns=miners)` looks redundant): remove only after the author confirms with a tiny check.
