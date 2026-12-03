# Slice A review: core.py lines 1-285 (header, settings, universe tables, chart styles)

Nothing was edited. Use sites were found with grep over core.py, app.py, build_notebook.py, tests/.

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| A-01 | core.py:1-10 | explain | text-only | Header names the strategy in jargon ("GDX-style", "sleeve", "split-adjusted close x latest share count"). | Replace by the plain-English header drafted below, with a short glossary (point-in-time, market cap, CAGR-free; only terms used in this file). | First thing a grader sees in the code cell. | Docstring only. | none |
| A-02 | core.py:27-33 | explain | text-only | `START`, `END`, `YAHOO_EARLIEST` with terse trailing comments. | Block comments saying what the sample is, why START is 2000-02-01 (first month-end *return* is Feb-2000, because the first ranking is on 2000-01-31 and earns the next month), why END is a month-end, why Yahoo is cut at 2010. Drafts below. | The "month t ranks, month t+1 earns" rule is the key to every date. | Comments only. | none |
| A-03 | core.py:33 | dead-code | rename | `YAHOO_START = YAHOO_EARLIEST` is a pure alias. Used as the Yahoo sample start in app.py:296 and build_notebook.py:873, 877. `YAHOO_EARLIEST` is used in core.py:998-999 (a limit check). | Keep both names but say so in a comment ("same date: the earliest start allowed, and the start used"). Or drop `YAHOO_START` and use `YAHOO_EARLIEST` at the 3 sites. | Two names for one date makes the reader hunt for a difference. | Same value. | If dropped: app.py:296; build_notebook.py:873, 877 (also check strings that print the name in markdown). Recommend the comment-only version. |
| A-04 | core.py:210 | dead-code | rename | `MORNINGSTAR_START = START` is never used anywhere (grep: core.py, app.py, build_notebook.py, tests, no hit). | Delete the line. | Removes a setting that looks important but does nothing. | Not referenced, so no value changes. | none (confirm `PROJECT_STATE.md`/docs do not mention it: the grep of tests/ and PROJECT_STATE.md showed no hit) |
| A-05 | core.py:39-83, 86-103, 108-137 | explain | text-only | Three DataFrames assembled in 3 steps (`UNIVERSE`, then `pd.concat` with `SILVER`, then again with the two MORNINGSTAR_ONLY tables) with no overview. | One block comment above `UNIVERSE` (draft below) listing the 4 pieces and the columns of the final table: name, country, currency, royalty, metal, yahoo, developed. | The reader sees the final table is one list of every candidate company. | Comments only. | none |
| A-06 | core.py:41, 82 | explain | text-only | Column header comment lists "royalty/streaming" and the last column is `royalty`. `currency` meaning is explained only for MORNINGSTAR_ONLY (line 109). | Explain `currency` once at the top: "the currency of the price series we use: USD if a US line (or ADR) exists, else the home exchange, converted to USD with the FX table". Explain `royalty`: "True for royalty/streaming companies, which buy a share of a mine's output instead of running mines (lower costs, no operating risk)". | Defines two column names the rest of the code filters on (`include_royalty`, FX conversion). | Comments only. | none |
| A-07 | core.py:73, 79-80 | explain | text-only | `# listed Sep-2025`, `# developer` with no explanation. | `# developer: has no mine in production yet` and `# new listing: only a candidate once it has a price history`. | A developer is not obvious to a non-specialist. | Comments only. | none |
| A-08 | core.py:94, 96, 124 | explain | text-only | "mines in China", "mines in Peru/Argentina", "Russia/Kazakhstan ops" are the reason for the HQ column choice but not said. | One sentence in the HQ rule block (A-10): "the country column is the HQ country, not where the mines are; mine location is only noted in comments". | Avoids the question "why is a company with mines in China listed as Canada?". | Comments only. | none |
| A-09 | core.py:106-107, 138 | explain | text-only | MORNINGSTAR_ONLY comment says "survivorship-bias fix" without defining it. | Define: "Survivorship bias: if only companies that still exist today are used, results look better than reality, because the ones that were bought out or failed are missing. These 19 companies are in the Morningstar export but not on Yahoo." (19 = 16 gold + 3 silver; verify at edit time by `len`.) Also add that the `yahoo` column is True for tickers Yahoo has (line 104) and False for these (lines 128, 136). | `yahoo=False` is otherwise a mystery flag. | Comments only. | none |
| A-10 | core.py:139-151 | explain | text-only | Long, good comment but run together; `DEVELOPED_HQ`, `DEVELOPED_FROM`, `MARKETS` have no individual meaning. | Split into three short comments (draft below): the list, the exceptions-by-date (AngloGold "AU" counts as developed from 2023-09-30 because its HQ moved), and `MARKETS` ("developed" keeps only developed HQs, "all" keeps every company). | Each setting says what it does and why. | Comments only. | none |
| A-11 | core.py:149 | structure | text-only | `UNIVERSE["developed"] = ...isin(DEVELOPED_HQ)` is a bare line. | Add `# True where the HQ country is on the developed list (before the AngloGold date rule)`. Note `DEVELOPED_FROM` is applied later (core.py:1095, 1153). | Shows the column is only part of the rule. | Comment only. | none |
| A-12 | core.py:153-156 | explain | text-only | "USD per unit of currency; GBp (pence) prices are divided by 100 first." is terse. `FX_SCALE` has no comment. | Draft below: what FX is, what the key is (our currency code), what the value is (Yahoo's rate ticker), why GBp needs x0.01 (London prices are in pence, 100 pence = 1 pound). Mention USD needs no entry. | Explains "GBp" and "x" in one go. | Comments only. | none |
| A-13 | core.py:154-155 | dead-code | text-only | `FX_TICKERS` has `RUB`; the only RUB name is Polyus, which is written off 2022-02. Needed (Polyus is in UNIVERSE with RUB, core.py:305 and 334 look it up). Not dead. | Keep, but comment "RUB: only Polyus". | Prevents a reader from deleting it. | Comment only. | none |
| A-14 | core.py:158-161 | explain | text-only | `WRITE_OFFS` comment is good but "written down" and "foreign investor" are jargon. | Plain draft below ("value set to zero in that month: the shares could not be sold"). Name the dictionary meaning: ticker -> last month-end with a normal price. | Defines the date semantics (does 2022-02-28 mean the loss is booked in March?). The code at core.py:514 decides this; the comment should say it in one line. Needs author check. | Comment only. | none |
| A-15 | core.py:163-172 | explain | text-only | `BOND_ETFS`, `BENCH_TICKERS`, `RF_TICKER`, `PRIMARY_BENCH` have almost no description. | Draft below: what an ETF is, why 5 maturities, IEF is the default 7-10 year Treasury; benchmark tickers and what each represents (GDX = gold miners fund, GLD = physical gold, ACWI = global shares, AGG = US bonds); `^IRX` = 13-week US T-bill yield, used as the risk-free rate (cash return used in Sharpe ratio, etc.); `PRIMARY_BENCH` is a label that must match the label built at core.py:1240 (it is shown on charts). | A grader sees why each ticker is there. | Comments only. | none |
| A-16 | core.py:172 and 1240 | duplication | restructure | The label `"40% GDX / 60% IEF"` is repeated by hand as `{"GDX": 0.4, "IEF": 0.6}` at core.py:1240. | Do not change; just put a comment at 172: "must describe the mix built in `make_benchmarks`". (Changing the label would change the output: not proposed.) | Links two places that have to agree. | Comment only. | none |
| A-17 | core.py:174-178 | explain | text-only | `COSTS_BPS` explained, but "bps", "one-way", "half-spread", "market impact" are undefined. | Draft below: 1 bp = 0.01%; one-way = charged on each purchase and each sale; half-spread = you buy slightly above and sell slightly below the quoted price; us/intl/etf meaning. | Beginners cannot read "bps" cold. | Comments only. | none |
| A-18 | core.py:180-192, 190-191 | explain | text-only | `FEE_CLASSES` comment is a 10-line paragraph with many numbers. Values are decimals (0.0008 = 0.08% a year) but the labels show the *all-in* figure (0.20%). Easy to misread. | Rewrite as a small table in the comment (draft below): class label, all-in cost, fund fee (the number actually stored), and how all-in is derived. Say: "the stored number is only the fund fee; the rest is already inside the returns". | Removes the confusion between 0.20% (label) and 0.0008 (value). | Comments only. Keys and values untouched (the keys are output labels). | none |
| A-19 | core.py:192 | explain | text-only | `MGMT_FEE = FEE_CLASSES["Institutional ..."]` without saying it is the headline. | Add `# headline fee used unless a user picks another class`. Name stays: used at core.py:1105, app.py:319, build_notebook.py:307, 544, tests/test_core.py:78, 350, 402. | Says why this one. | Comment only. | none (do not rename; 7 use sites incl. markdown text) |
| A-20 | core.py:194-195 | explain | text-only | "SEC asks automated clients to identify themselves" | Add: "SEC = the US regulator; EDGAR is its free database of company filings. Used only by the Yahoo replication (core.py:375, 381) to get share counts. The e-mail is a placeholder, not a real person." | A reader may wonder why a fake e-mail is in the code. | Comment only. | none |
| A-21 | core.py:197-209 | explain | text-only | Two paragraphs mix "Data source", the file path, the URL and the token rule; `DATA_SOURCE` and `MORNINGSTAR_FILES` are on adjacent lines with a comment after the second (line 205) that is about the first. | Split into 3 labelled groups: (a) `DATA_SOURCE`: which dataset; (b) `MORNINGSTAR_FILES`: the file; (c) `REPO_RAW_URL`: where to download it if it is not on the computer (Colab), token from the environment. Move line 205 above line 204. Draft below. | One idea per block. | Comments only (moving a comment line, not code). | none |
| A-22 | core.py:204 | explain | text-only | Type hints `str | list[str] | None` on a constant. | Leave the code; in the comment say "None = not set; one file path or a list of paths". Note the annotation is only a label for readers and tools. | Explains `None`. | Comment only. | none |
| A-23 | core.py:212-215 | explain | text-only | `COMPARATORS` / `COMPARATOR_CSV` comment mentions "Morningstar" and "CSV columns" without saying why. | Draft: "comparators = real actively managed gold funds, shown for context. KONWAVE is the key used inside the data file; the value is the name shown on charts. `COMPARATOR_CSV` is None by default: the app finds the file itself (app.py:295)." | Explains the odd short key. | Comment only. | none |
| A-24 | core.py:217-231 | explain | text-only | `SERIES` is a table of 5-tuples whose meaning is only in a trailing comment. | Keep the tuple but add the plain description (draft below): what colour/dash/width/short label are, why two colours (light and dark mode), why the three allocations share one grey. Optionally show the tuple order once more above `OTHER_SERIES`. | A non-programmer can read "dash" and "dot" as line styles. | Comments only. | none |
| A-25 | core.py:220-229 | structure | restructure | Tuple fields are read by position: `SERIES[n][0]`, `[1]` etc. (app.py:119, 148; build_notebook.py:124, 170, 342, 590). | Not proposed. A named structure would be clearer but touches 4 files and is not worth the risk. | n/a | n/a | n/a (kept as a decision for the group: D-1) |
| A-26 | core.py:230-231 | explain | text-only | `SERIES_ORDER`, `OTHER_SERIES` no explanation of why they exist. | `SERIES_ORDER`: "drawing order and colour order of the lines". `OTHER_SERIES`: "style for any line not listed above (e.g. a user-chosen benchmark): always grey, so no unexpected colour appears". Use sites: app.py:119, 148; build_notebook.py:124, 170. | Said once. | Comments only. | none |
| A-27 | core.py:234-245 | explain / structure | text-only | `log_ticks` docstring good but dense; magic numbers `1e-9`, `<= 6`, `round(..., 2)`; the fallback `return inside` is reached when no step fits. | Docstring and comments drafted below. Add comment on `1e-9`: "a tiny margin so that floating-point rounding cannot drop a tick that sits exactly on the edge". Do not touch the arithmetic. | Explains the three tricks. | Comments only. | none (tests/test_core.py:318-319, app.py:181, 562 call it) |
| A-28 | core.py:248-258 | explain / structure | text-only | `spread_labels` docstring is one dense sentence; `pos, prev = {}, -np.inf`, `max(pos.values(), default=hi)`, `(hi - lo) or 1.0` are tricks. Names `v`, `k`, `pos`, `prev`, `ends`. | Docstring and step comments drafted below. Local-variable renames (low-risk, `rename` only inside the function): `v` -> `end_value`, `k` -> `name` (loop in the final dict), `prev` -> `previous_position`, `pos` -> `positions`, `gap` -> `min_distance`. Parameters `lo`/`hi` are named at the use site (app.py:170, tests/test_core.py:326 pass them positionally; keyword use not found): rename to `axis_low`/`axis_high` is allowed but optional. | Names say what the numbers are. | Pure renames, same operations in same order. | If parameters renamed: check app.py:170 and tests/test_core.py:326 pass positionally (they do); `min_gap` is not passed by name anywhere. |
| A-29 | core.py:258-259 | notebook-layout | text-only | The function ends on line 258 and `SEMANTIC =` starts on 259 with no blank lines (PEP 8 wants two). | Add two blank lines and a section header "Chart colours and styles" like the other banner comments. | Section visibly starts. Note: build_notebook pastes core.py verbatim, so the notebook gains blank lines in the code cell (not in any output). | Blank lines only; code output same. | A test (tests/test_notebook.py) checks the notebook is in sync; rebuild notebook after (AGENTS.md rule 4). |
| A-30 | core.py:259-264 | explain | text-only | `SEMANTIC` keys (`pos`, `neg`, `muted`, `track`, `accent`) are not explained. | Comment: pos = good/gain green, neg = loss red, neutral = ordinary grey, text/text2/muted = main, secondary and faint text, grid/axis/border = lines, surface = card background, track = empty bar background, accent = highlight blue. Keys used: app.py:28, 34, 65, 112. | A designer-less reader knows what each is for. | Comments only. | none |
| A-31 | core.py:265-266 | explain | text-only | `DIVERGING` / `SEQUENTIAL` terms. | "diverging scale: two colours that meet at a pale middle, used where numbers can be negative or positive (e.g. a drawdown/return table). Sequential scale: one hue getting darker, for low-to-high values (heat maps)." Use sites: app.py:54, 135, 649, 918; build_notebook.py:342, 344, 652, 932. | Defines both words. | Comments only. | none |
| A-32 | core.py:267-283 | explain | text-only | `MPL_RC` is a 17-line wall of matplotlib setting names. | A comment that groups them (draft below): size and sharpness; fonts; titles; axis lines and grid; ticks; lines and legend. If the group likes it, the dict can be split into 5 labelled lines with the same keys in the same order (dict order matters to nobody here, but keep it identical). Used only at build_notebook.py:123. | The names are cryptic, the comment tells what each line does. | Comments / line breaks only. | none |
| A-33 | core.py:13-18 | dead-code | text-only | Imports `io`, `os`, `re`, `time`, `Path` all used (lines 319, 501, 526, 711, 730, 738, 791). Not dead. | Add a one-line comment per import group (draft below): what each is for. | Beginners know what `requests`, `yfinance` are. | Comments only. | none |
| A-34 | core.py:25 | explain | text-only | `warnings.filterwarnings("ignore", category=FutureWarning)` silently hides warnings. | Comment: "pandas/yfinance announce future changes in new versions; these notices do not affect results and would clutter the output". Verify wording with whoever added it. | Explains a switch that hides output. | Comment only. | none |

## Proposed docstrings and comments

### Module docstring (lines 1-10)
```python
"""Gold-miner / Treasury strategy: the data, the ranking, the backtest and the performance numbers.

This one file is the single source of truth. The Streamlit app imports it, and build_notebook.py pastes it
unchanged into the notebook, so the app and the notebook always compute the same numbers.

The strategy in one paragraph (default settings): at the end of each quarter we look at the largest gold and
silver mining companies (the kind of companies held by the GDX fund) that have their headquarters in a
developed country, take the N largest by market cap, and split the "miner share" of the portfolio equally
between them. The rest of the portfolio is put in iShares US Treasury bond ETFs (funds that hold US government
bonds).

Words used in this file:
  market cap   share price x number of shares: the value of a company on the stock market. Used to rank size.
  point-in-time  only information that was known on that date is used, never anything from the future.
  ETF          a fund that trades on the stock exchange like a share.
  Morningstar  the main data source: month-end market caps and returns taken from a Morningstar Direct export.
  Yahoo        a free data source, used for a second, API-only check of the results (market cap there =
               price adjusted for splits x the latest share count).
"""
```

### Dates (27-33)
```python
# --- The sample period --------------------------------------------------------------------
# Rankings are made on the last day of a month and earn the NEXT month's return. So the first ranking is on
# 2000-01-31 (the first month in the Morningstar export is January 2000) and the first return is February 2000.
START = "2000-02-01"
END = "2026-10-31"              # the last month-end for which data is complete
# Free Yahoo data is not trustworthy before 2010 (share counts and ETF histories are incomplete), so the
# Yahoo replication starts then. YAHOO_START is the same date under the name used when a run starts there.
YAHOO_EARLIEST = "2010-01-01"
YAHOO_START = YAHOO_EARLIEST
```
(`MORNINGSTAR_START` deleted: see A-04.)

### Universe (before line 35)
```python
# --- The candidate companies ---------------------------------------------------------------
# UNIVERSE is the list of every company the strategy is allowed to pick, one row per company. It is built in
# four pieces and joined into one table at the end:
#   1. UNIVERSE (gold miners and royalty companies that Yahoo has data for)
#   2. SILVER (silver miners that Yahoo has data for)
#   3. MORNINGSTAR_ONLY and MORNINGSTAR_ONLY_SILVER (companies that were bought out or are missing on Yahoo)
# Columns:
#   ticker    the short code of the share on the stock exchange (this is the row label)
#   name      company name
#   country   country of the headquarters (not of the mines)
#   currency  the currency of the price we use: USD where the company has a US listing, otherwise its home
#             exchange, converted to US dollars with the exchange-rate table FX_TICKERS below
#   royalty   True for "royalty / streaming" companies: instead of running mines they pay for a share of a
#             mine's output, so they have lower costs and less operating risk
#   metal     "gold" or "silver" (what the company mainly earns from)
#   yahoo     True if Yahoo has the price history (so the Yahoo replication may use it)
#   developed True if the headquarters country is on the developed-market list (see below)
# The list follows the rule of the GDX fund: gold and silver miners and royalty companies whose revenue comes
# mainly from gold and silver, or whose projects will make it so.
```

### Others
```python
# Silver miners: for most of the sample silver is their main source of revenue.

# Companies that are in the Morningstar export but not on Yahoo: they were bought out or merged during the
# sample, or Yahoo never listed them. They can only be chosen when Morningstar is the data source.
# Leaving out companies that later disappeared would make results look better than they really were
# ("survivorship bias"), which is why they are included.
# The currency column says where an investor would have traded the share ("USD" = US listing or ADR,
# otherwise the home exchange). "-> Newmont 2019" etc. says who bought the company and when.

# --- Which headquarters count as developed -------------------------------------------------
# DEVELOPED_HQ: the countries that MSCI (an index provider) calls developed markets. All others (South Africa,
# Russia, Mexico, Peru, China, ...) are emerging markets. Polymetal is registered in Jersey but was run from
# Russia and then Kazakhstan, so it is treated as emerging (Jersey is not on the list). Hong Kong is developed
# in the MSCI list, so Zijin Gold International (listed 2025) is a candidate although its parent is on the
# Chinese mainland.
# DEVELOPED_FROM: exceptions by date. AngloGold ("AU") moved its HQ from Johannesburg to the US/UK in
# September 2023, so it counts as developed only from that month-end on.
# MARKETS: the default filter. "developed" keeps only developed-market HQs; "all" keeps every company.

# --- Currency conversion ---------------------------------------------------------------------
# FX_TICKERS: for each non-dollar currency, the Yahoo code of its exchange rate to US dollars
# (US dollars per one unit of that currency). USD needs no entry. RUB is only needed for Polyus.
# FX_SCALE: London shares are quoted in pence (GBp), and 100 pence = 1 pound, so those prices are multiplied
# by 0.01 before the pound exchange rate is applied.

# --- Shares that could not be sold --------------------------------------------------------------
# WRITE_OFFS: ticker -> last month-end with a normal price. A foreign investor lost access to these shares
# (MSCI removed Russian stocks from its indices at an effectively zero price in March 2022). The holding is
# valued at zero from the next month and the company is no longer a candidate after that.
# (check wording against core.py:514 before committing)

# --- The bond funds and benchmarks ---------------------------------------------------------------
# BOND_ETFS: the iShares ETFs that hold US Treasury bonds, one per range of maturity (how many years until the
# bonds are repaid). The longer the maturity, the more the price moves when interest rates change.
# The default is IEF (7-10 years).
# BENCH_TICKERS: funds used as yardsticks: GDX (gold miners), GLD (physical gold), ACWI (global shares),
# AGG (the broad US bond market).
# RF_TICKER: the 13-week US Treasury bill yield (% per year). It is the "risk-free" return, what an investor
# earns with almost no risk, and is used in ratios such as the Sharpe ratio (return per unit of risk).
# PRIMARY_BENCH: the label of the main benchmark, 40% GDX and 60% IEF, i.e. a plain mix of the miners fund and
# the bond fund with the same weights as the strategy. It must match the mix built in the benchmark function.

# --- Trading costs ----------------------------------------------------------------------------------
# COSTS_BPS: what it costs to trade, in "bps" (basis points: 1 bp = 0.01%), charged on every purchase and every
# sale ("one-way"). It is a rough institutional estimate of the broker commission plus half the bid-ask spread
# (the gap between the price you pay and the price you receive).
#   us   5 bps: large US-listed companies
#   intl 15 bps: shares listed outside the US (wider spreads, local access, converting currency)
#   etf  1 bp: Treasury ETFs (very tight spreads)
# The effect of our own trades on the price ("market impact") is not modelled because the capacity limit keeps
# trades small (assumptions #3 and #13). Benchmarks carry no costs.
```

### Fees (180-192)
```python
# --- Fund fee ----------------------------------------------------------------------------------------------
# What an investor pays a fund for management, custody (safekeeping), administration and audit. The fee is
# taken a little every month (fee / 12 of the assets). The numbers below are stored as decimals per year:
# 0.0008 = 0.08% a year.
# Group decision (2026-11-28): each share class is named by its ALL-IN cost, i.e. total cost to the investor:
#     all-in = fund fee + the fee inside the bond ETF (IEF 0.15% x 60% = 0.09%) + trading costs (about 0.03%)
#   Institutional   0.20% all-in -> fund fee 0.08%   (headline case)
#   Standard        0.30% all-in -> fund fee 0.18%   (between the DIY cost of the benchmark, 0.25% with UCITS
#                                                       ETFs and 0.29% with US ETFs, and the earlier 0.35%)
#   Retail          0.45% all-in -> fund fee 0.33%
# An Irish UCITS fund would hold the iShares $ Treasury Bond 7-10yr UCITS ETF (0.07%) and could charge about
# 0.13% for the same 0.20% all-in. Fees of competing gold-miner ETFs (net expense ratio, Morningstar): GDX
# 0.51%, GDXJ 0.52%, SGDM 0.46%, RING 0.39%. Benchmark and peer-fund returns are already net of their own fees.
FEE_CLASSES = {...}
MGMT_FEE = ...   # the headline fund fee, used unless another share class is chosen
```

### Data source (197-209)
```python
# --- Where the data comes from ---------------------------------------------------------------------------
# DATA_SOURCE: "morningstar" (main results) = monthly returns and market caps from a Morningstar Direct
# export: every gold, silver and other precious-metals stock since 2000, including those that were later
# delisted, so the universe is built from the data (see "Morningstar export" below).
# "yahoo" = API-only replication from 2010 (price data through yfinance, share counts from SEC EDGAR, the US
# regulator's free filings database). It cannot see companies that were bought out, so it suffers from
# survivorship bias.
DATA_SOURCE = "morningstar"
# The export lives in the project's PRIVATE GitHub repository (the instructors allowed this; the licence
# allows sharing within a small group). It is a .csv converted from Direct's .xlsx by
# morningstar/convert_export.py: identical data, loads about 20 times faster.
MORNINGSTAR_FILES = ...                 # the path (or a list of paths) inside the repository
# REPO_RAW_URL: where the repository's raw files can be downloaded when they are not on this computer (for
# example in Colab). Because the repository is private, a read-only access token is read from the environment
# variable GITHUB_TOKEN (in Colab: a notebook secret). It is never written in the code.
REPO_RAW_URL = ...

# SEC_HEADERS: the SEC (the US financial regulator) asks automated programs to say who they are. EDGAR is
# its free filings database, used only by the Yahoo replication to find share counts. The address is a
# placeholder, not a real person.

# COMPARATORS: real, actively managed gold funds shown next to the strategy for context (monthly US dollar
# returns after the funds' own fees, from Morningstar). The key is the code used in the data file, the value
# is the name shown on charts. COMPARATOR_CSV is a file or web address with columns date, label, ret_pct;
# None = no comparators (the app finds its own file).
```

### Chart styles (217-283)
```python
# --- Chart styles ------------------------------------------------------------------------------------------
# One fixed style per line, shared by the Streamlit app and the notebook figures, so a line looks the same
# everywhere. The palette was checked for colour-blind readers: the strategy is blue, the benchmark is dark
# neutral, the other lines have their own colours, and the three traditional stock/bond mixes share one grey and
# are told apart by their dash pattern.
# Each entry is  name: (colour in light mode, colour in dark mode, line style, line width, short label)
SERIES = {...}
SERIES_ORDER = list(SERIES)      # the order lines are drawn in, and the order their colours are used
OTHER_SERIES = (...)             # style for any line not listed above (for example a benchmark the user picks):
                                 # always grey, so a surprise colour never appears
```

```python
def log_ticks(lo: float, hi: float) -> list:
    """Choose the dollar marks on the side of a growth chart that uses a log scale.

    A log scale gives equal room to equal percentage changes, so the marks are not evenly spaced.
    lo / hi: the lowest and highest values shown on the chart.
    On long charts we use the usual marks (0.25, 0.5, ... 64). On a short period fewer than three of them
    would fall inside the chart, so we use finer, evenly spaced marks instead (the first step size that gives at
    most 6 marks)."""
    # the usual marks
    ...
        # the 1e-9 is a tiny margin: it stops computer rounding from dropping a mark that sits exactly on the edge
```

```python
def spread_labels(ends: pd.Series, lo: float, hi: float, min_gap: float = 0.06) -> dict:
    """Decide where to write the name at the end of each line so that no two names overlap.

    ends: the final value of each line (its name is the label).
    lo / hi: bottom and top of the chart axis (on a log axis, give the log10 of them).
    min_gap: the least distance between two labels, as a share of the axis height (0.06 = 6%).
    Steps: sort the lines from lowest to highest; each label goes at its line's end value, or just far enough
    above the label below it to keep the minimum distance. If this pushes the top label above the chart, every
    label is moved down by the same amount. Returns {name: position}."""
```

SEMANTIC / DIVERGING / SEQUENTIAL / MPL_RC comments: see A-30 to A-32 for the text; the SEMANTIC one is:
```python
# Colours for text, lines and signs, once for light mode and once for dark mode:
#   pos / neg = gain (green) / loss (red)      neutral = ordinary grey
#   text, text2, muted = main, secondary and faint text
#   grid, axis, border = chart gridlines, axis lines, box outlines
#   surface = card background     track = empty part of a bar     accent = highlight blue
# DIVERGING: for values that can be negative or positive: orange (negative) -> pale (zero) -> blue (positive).
# SEQUENTIAL: for values from low to high: light blue -> dark blue.
# MPL_RC: the look of the notebook's matplotlib figures (matplotlib is the drawing library). Groups: size and
# sharpness; font; title; axis lines and gridlines; tick marks; line style and legend.
```

## Cross-slice notes
- `MORNINGSTAR_START` has no use anywhere: delete (A-04).
- Section banner "Parameters" (line 27) holds both settings and the colour/style block; consider a second banner "Chart styles" (A-29).
- `UNIVERSE["developed"]` (line 149) only stores the HQ-country test; the date rule `DEVELOPED_FROM` is applied at core.py:1095 and 1153. Whoever reviews those should mention it so the two are read together.
- `PRIMARY_BENCH` (172) and the mix at core.py:1240 must stay in sync (A-16).
- The data and tests refer to `MARKETS`, `MGMT_FEE`, `COSTS_BPS`, `DEVELOPED_FROM` by name (tests/test_core.py:350): do not rename any of the constants in this slice.
- `app.py:181` (`log_ticks = core.log_ticks`) is an alias; reviewer of app.py may note it.
- build_notebook.py markdown cells quote setting names (`MGMT_FEE`, `COSTS_BPS`, `MORNINGSTAR_FILES`, `FEE_CLASSES`); renames would change visible text. All constants are kept, so there is no impact.

## Decisions for the group
1. **D-1 (optional)**: Name the five fields of `SERIES` (named tuple or dict). Clearer, but touches app.py (119, 148), build_notebook.py (124, 170, 342, 590) and a test; recommended NOT to do it, comment only.
2. **D-2**: Keep or drop the `YAHOO_START` alias (A-03)? Recommended: keep, add comment.
3. **D-3**: The comments in the fee block mention a decision date (2026-11-28) and the instructors' permission; confirm the group is happy for this to appear in the Colab code cell (it already does today).
4. **D-4**: The mail address in `SEC_HEADERS` (`research@example.com`): comment says "placeholder". Confirm that is the wanted wording.
5. **D-5**: Blank lines/banner at line 259 (A-29) change the notebook's code cell text only; confirm that is acceptable since the rebuild plus re-execution is needed anyway.
6. **D-6**: One change to confirm numerically before applying: A-09's count of companies in `MORNINGSTAR_ONLY` tables (16 + 3) by running `len(...)`.
