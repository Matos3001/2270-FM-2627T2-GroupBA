# Slice B review: free-data loaders (core.py 286-537)

Use sites checked by grep over core.py, app.py, build_notebook.py, tests/. None of the slice's functions is used in
app.py or build_notebook.py. Outside the slice: `load_rf`, `load_prices`, `load_shares`, `_finish`, `load_comparators`
are called only from `_load_source` / `load_data` (core.py 1004-1037); tests call `_split_adjust`,
`_monthly_yahoo_shares`, `_monthly_sec_shares`, `_check_share_counts`, `_fill_share_counts`, `_finish`,
`load_rf`, `load_comparators` (tests/test_core.py 117-174, 294, 338). Only function names matter there, and I propose
renaming no function and no parameter that tests pass by keyword (`listed_later`, `last_price`, `first_price` kept).

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| B-01 | core.py 286-288 | explain | text-only | Bare `# Data` banner | Add 4-line plain-English banner saying: this section downloads prices, share counts and the T-bill rate from free sources (Yahoo Finance, SEC) and why share counts are the tricky part (text below) | Reader gets the map before the details | Comment only | none |
| B-02 | 289-291 `_month_end` | explain | text-only | One-line docstring | Docstring below (explains "month-end" and why monthly) | Defines the term once | Docstring | none |
| B-03 | 294-296 `_yahoo_end` | explain | text-only | Docstring uses "exclusive" | Docstring below with a worked example (END 31 Oct -> asks for 1 Nov) | "Exclusive" is jargon; example makes the +1 day obvious | Docstring | none |
| B-04 | 299-341 `load_prices` | explain | text-only | Docstring + 3 comments | Expanded docstring below, plus a comment per numbered step (see "Proposed comments") | The 43-line function becomes 6 named steps a reader can skim | Comments only | none |
| B-05 | 307 `first` | names | rename | `first = pd.Timestamp(start) - pd.Timedelta(days=40)` | `download_from` (comment: 40 days early so the month before START is complete) | `first` suggests "first price"; clashes with `first_price` elsewhere. Same value is rebuilt in `load_rf` (497) | Local variable | none |
| B-06 | 308-311, 321-324 `raw`,`one`,`close`,`adj` | names | rename | `raw`, `one`, `adj` | `download`, `single_download`, `adj_close` (keep `close`) ; comment `close` = "price after splits only (used for market cap)", `adj_close` = "price after splits and dividends (used for returns)" | `adj` is cryptic | Locals only; dict keys `"close"`/`"adj"` returned (341) are used by app/tests/build so keep them | none |
| B-07 | 315-324 | structure | text-only | Retry loop inline | Comment: "up to three tries; wait 2, 4, 6 seconds between tries" ; rename `missing` -> `tickers_without_data`, `t` -> `ticker` | Beginner sees why `attempt` is used | Locals only; same requests, same sleeps | none |
| B-08 | 325-333 `essential`, `still`, `lost` | names / explain | rename | `essential`, `still`, `lost` | `must_have`, `still_missing`, `lost_miners` plus comment: "bonds, benchmarks and currencies are needed for every result: stop. A missing miner only drops out: warn." | The stop-versus-warn rule is a design choice a reader should see | Locals; message text unchanged (f-string uses the variable, so keep the f-string text identical: only the variable name inside `{}` changes) | none |
| B-09 | 334-338 | explain | text-only | `fx = close[FX_TICKERS[ccy]] * FX_SCALE.get(ccy, 1.0)` | Comment: "price in local currency x USD per local unit = price in USD. FX_SCALE fixes London prices quoted in pence (GBp): 100 pence = 1 pound" ; rename `ccy` -> `currency`, `fx` -> `usd_per_local_unit` | Currency conversion is invisible otherwise | Same multiplication, same order | none |
| B-10 | 339-341 | explain | text-only | `keep = close.index >= ...` | Comment: "drop the extra early month(s) downloaded only so the first month has a prior price" ; `keep` -> `inside_period` | Explains why rows are dropped | Locals | none |
| B-11 | 344-353 `_shares_yf` | explain / names | text-only + rename | `s` | Docstring below; `s` -> `counts`; comment on `except Exception` ("Yahoo gives no share history for many tickers: treat as no data, never stop the run") | Silent `except` looks like a bug to a beginner | Same request `get_shares_full(start=..., end=_yahoo_end(end))`, same fall-backs | none |
| B-12 | 356-361 vs 401-414 | structure | restructure | `_monthly_yahoo_shares` and `_monthly_sec_shares` appear before `_split_adjust`, which both call | Move `_split_adjust` above `_monthly_yahoo_shares` (pure reordering of definitions; calls happen at run time) | A reader meets the helper before its first use | Python resolves names at call time; the notebook cell is one block so no import-order risk | `build_notebook.py` pastes verbatim: just rebuild. Check tests don't depend on line order (they call by name) |
| B-13 | 364, 370 `_CIK_CACHE`, `global` | structure | restructure | `global _CIK_CACHE` then rebinding with a dict comprehension | `_CIK_CACHE.update({...})` and delete the `global` line, and add a comment: "CIK = the SEC's numeric company ID; the ticker->CIK list is downloaded once and kept" | `global` is a beginner trap; the name is unexplained | Same dict content, same single request (still guarded by `if not _CIK_CACHE`) | none |
| B-14 | 373-388 `_shares_edgar` | names / explain | rename | `j`, `v`, `vals`, `df`, `facts` | `company_list`, `entry`, `reported_counts`, `filings_table`, `company_facts`; comment each network call ("1. look up the company's SEC id; 2. download all its facts; 3. pick 'shares outstanding' from the cover page") | Plain names + a three-step story | URLs, headers, timeouts untouched (`headers=SEC_HEADERS, timeout=30`) | none |
| B-15 | 385-388 | explain | text-only | `as_of = pd.to_datetime(df["end"]) if "end" in df else filed` | Split into an `if` block with comment "some filings lack the 'date described' field: then use the filing date" | Packed conditional expression | Same values | none |
| B-16 | 391-398 `_monthly_sec_shares` | structure / names | restructure | Two lines, `adjusted`, `s` | Name steps: `adjusted_counts`, `counts_by_filing_date`; keep the same two Series constructions | Names say which date each series uses (the heart of the point-in-time idea) | Same operations | none |
| B-17 | 409-414 `_split_adjust` | names | rename | `s`, `d`, `ratio`, `factor` | `counts`, `split_date`, `ratio`, `multiplier` ; loop body unchanged (`multiplier[counts.index < split_date] *= ratio`) | Worked example in docstring | Same multiplication order (loop order unchanged) | none |
| B-18 | 417-439 `_check_share_counts` | structure / names | restructure | `keep = [... or 0.1 < v / hist[hist.index < d].iloc[-1] < 10 for d, v in sec.items()]` (long, `hist[hist.index < d]` evaluated twice, `or` used as "if empty then accept") | Plain loop: `earlier = hist[hist.index < filed]`; `if earlier.empty: accept` else `ratio = count / earlier.iloc[-1]; accept if 0.1 < ratio < 10`. Rename `yfs`->`yahoo`, `sec`->`sec` (keep), `hist`->`earlier_counts_all`, `ref`->`reference`, `trailing`->`yahoo_trailing_median` | The most cryptic line in the slice becomes four plain lines | Same boolean per filing in the same order; same comparison expression `0.1 < v/last < 10`, so no float change | tests call positionally (`core._check_share_counts(yfs, sec)`), so parameter names are free to change |
| B-19 | 437 | structure | restructure | One chained line: `sec.reindex(...union...).sort_index().ffill().reindex(yfs.index).fillna(trailing)` | Four named steps with a comment each ("spread the latest SEC count forward month by month; where no SEC count exists yet, use Yahoo's own trailing median") | Long pandas chain | Same calls, same order | none |
| B-20 | 442-456 `_fill_share_counts` | explain | text-only | Dense docstring | Docstring below (three cases: normal, back-filled, listed later) ; `s`->`combined`, `known` -> `carried_forward`; comment the two returns | The back-fill rule is a group decision; the reader should see its reason | Docstring/locals | none |
| B-21 | 459-491 `load_shares` | structure / names | restructure | 33 lines doing 5 jobs per ticker | Keep as one function but add numbered comments (below) and rename locals `lp`->`last_price_date`, `fp`->`first_price_date`, `yfs`->`yahoo_counts`, `t`->`ticker`, `out`->`share_counts`, `flags`->`backfilled_flags`. Extract `stale = ...` explanation as a comment. Parameters `last_price`/`first_price` keep names (passed by position in core.py 1032 but documented; tests don't pass them) | Locals shadow parameter names (`lp` vs `last_price`) today | Same requests per ticker: `yf.Ticker(t).splits`, `_shares_edgar(t)`, `_shares_yf(t, fetch_start, end)` in the same order | none (if parameters renamed: core.py 1032 only, positional) |
| B-22 | 475-478 `fetch_start`, `stale` | explain | text-only | Unexplained | Comments: "fetch Yahoo share history from 1 January of the year before START so the first months have a count already" ; "stale = two months before END: a stock whose last price is older than this has stopped trading on Yahoo" | Why a year earlier? why 2 months? | Comments | none |
| B-23 | 491 | structure | restructure | `listed_later=fp is not None and fp > months[1]` | Name it first: `listed_later = first_price_date is not None and first_price_date > months[1]` with comment "months[0] is the month before START, months[1] the first month of the replication; a first price after that means the company listed during the test (e.g. Zijin Gold, Sep 2025)" | `months[1]` is a magic index | Same boolean | none |
| B-24 | 494-505 `load_rf` | explain / structure | text-only | for/else retry, `irx = ...squeeze().to_frame()).squeeze()` | Comments: retry (4 tries, 2,4,6 s pauses; `else` = all tries failed); "^IRX = 13-week Treasury bill yield in percent; /100 gives a decimal, /12 a monthly rate; shift(1) so the yield at the end of month t is earned in month t+1 (point in time)"; rename `irx` -> `bill_yield_percent`. Do NOT simplify the `squeeze().to_frame()...squeeze()` chain (depends on installed yfinance column format); just comment it ("make a one-column table and back to a single series") | Explains the three divisions and the shift | Comment + local rename; arithmetic untouched (`/100/12` order kept) | none |
| B-25 | 508-522 `_finish` | explain / names | text-only + rename | Docstring "Common last steps ... write-offs" | Docstring below ; `d`/`t` -> `write_off_date`/`ticker` (note `d` is reassigned from string to Timestamp: use a new name `write_off`) | "Write-off" never explained; reuse of `d` | Same assignments, same order | none |
| B-26 | 525-527 `_read_csv` | explain | text-only | No docstring | Docstring below; single use (load_comparators) but keep: it hides the URL-vs-file choice | Reader knows it accepts both a web link and a file path | Docstring | none |
| B-27 | 530-535 `load_comparators` | structure / explain | text-only | One long expression | Comment: "the CSV has one row per fund and month; align dates to month-end, keep only funds listed in COMPARATORS, turn rows into columns, convert % to decimals" ; split the final line into `table = df.pivot_table(...)` then `return table / 100 .reindex(months)` is NOT identical in precedence, so keep `(table / 100).reindex(months)` | Long chain | Same operations in same order | none |
| B-28 | whole slice | dead-code | n/a | Looked for unused code | None found: every function is used (see use sites above); `attempt` is used for sleep; imports `io`, `requests`, `time`, `warnings` are all used in this slice | Proves no cleanup needed | n/a | none |
| B-29 | 315, 496 | duplication | text-only | Two retry-with-pause loops (`load_prices` 3 tries, `load_rf` 4 tries) | Leave: the try counts differ and merging would add a helper plus indirection. Just give both the same wording in comments | Consistency without churn | Comments | none |
| B-30 | 330, 328, 503 messages | explain | n/a | Error/warning text | Leave untouched: it is output | n/a | n/a | none |

## Proposed docstrings and comments

```python
# --------------------------------------------------------------------------------------
# Data from free sources (Yahoo Finance and the US Securities and Exchange Commission, SEC)
# --------------------------------------------------------------------------------------
# This section downloads prices, the T-bill rate and the number of shares of each miner.
# Market value (market cap) = price x number of shares, and the strategy ranks miners by
# market value, so the share counts matter as much as the prices. Free sources are messy,
# so share counts are cleaned with a few simple rules (explained at each function).

def _month_end(df):
    """Keep one row per month: the last trading day's value, labelled with the month's last calendar day.
    The strategy works with monthly data only."""

def _yahoo_end(end):
    """Yahoo stops BEFORE the end date it is given, but our END is the last day we want. So we ask for one
    day later (END = 31 Oct 2026 -> Yahoo is asked for 1 Nov 2026) and still get 31 Oct."""

def load_prices(tickers, start=START, end=END):
    """Download daily prices from Yahoo and keep one price per month-end, in US dollars.

    Two price series per stock:
      close = price adjusted for share splits only. Used for market value.
      adj   = price adjusted for splits AND dividends (a "total return" price). Used for returns.
    Stocks listed in another currency are converted to dollars with the month-end exchange rate, so
    returns are what a US investor earned (the share's move and the currency's move together).
    Returns {"close": table, "adj": table}, months down the rows, tickers across the columns.
    """

def _shares_yf(ticker, start, end):
    """Number of shares Yahoo reports for a company, on the dates Yahoo reports them (irregular dates).
    Many companies have no history on Yahoo; then an empty series is returned and the SEC is used instead."""

def _split_adjust(counts, splits):
    """Put old share counts on the same footing as Yahoo's prices.

    A share split changes the number of shares but not the company's value. Yahoo rewrites old PRICES to
    match (after a 2-for-1 split, every earlier price is halved). To keep price x shares correct, old
    COUNTS must be rewritten the opposite way (every earlier count is doubled).
    `splits` holds Yahoo's ratios by date: 2.0 = 2-for-1, 0.2 = 1-for-5 (a consolidation).
    A count dated before a split is multiplied by that ratio. Yahoo also records some spin-offs as
    "splits" (Gold Fields, 2013); treating them the same way keeps price x shares equal to the true value.
    """

def _monthly_yahoo_shares(daily, splits):
    """One Yahoo share count per month.

    Why split-adjust first: a split in the middle of a month would otherwise be missed if we took the
    monthly value first. Why the median: Yahoo sometimes shows a one-day wrong value; the middle value of
    the month ignores such spikes.
    """

def _shares_edgar(ticker):
    """Share counts from the SEC (the US regulator). Every US quarterly or annual report states the number
    of shares on its cover page. Returns a table with three columns:
      val   = the number of shares,
      as_of = the date that number describes,
      filed = the date the report was published.
    Returns an empty table if the SEC has no data for the company (non-US companies, for example)."""

def _monthly_sec_shares(filings, splits):
    """One SEC share count per month, using only what was public at the time.

    Split adjustment uses the date the count DESCRIBES (as_of), because that is what the split changed.
    The month is then decided by the FILING date, because before that date nobody could have known the
    number. This is "point in time": at each month-end, use only information available on that date.
    If several reports are filed in a month, the latest one wins.
    """

def _check_share_counts(yahoo, sec):
    """Throw out share counts that are clearly wrong, using only information known at each month-end.

    Why check at all: free data contains units mistakes and glitches. A wrong count would give a company
    a wildly wrong market value and could wrongly put it in, or out of, the top 10.

    Rule 1 (SEC): reject an SEC count that is 10 times bigger or smaller than the latest earlier count
    (from either source). Real companies do not change share count tenfold in a quarter; a filing quoting
    thousands of shares instead of shares does (Hecla 2024: 1,000 times too big).
    Rule 2 (Yahoo): keep a Yahoo count only if it is between half and double the reference: the latest SEC
    count filed so far or, if there is none yet, Yahoo's own median of the last 7 months (Barrick showed
    54 million instead of about 1.1 billion). Why SEC is the reference: it is the company's own filing.
    Both references look only at the past, so the check cannot use future information.
    Returns the accepted (Yahoo, SEC) counts.
    """

def _fill_share_counts(yahoo, sec, months, listed_later):
    """Build one share count per month from the accepted counts: Yahoo first, SEC where Yahoo has none,
    and the last known count carried forward in between (a company's share count changes slowly).

    What happens before the first known count:
      Company already trading when the test starts (normal case): the earliest known count is copied
        backwards. Why: Yahoo's share history often begins years after the test does, and without a
        count the company could not be ranked at all. This uses a later number for an earlier date (a
        mild "look-ahead"), so those months are flagged and the notebook reports how much the results
        rely on them.
      Company that lists later (listed_later=True, e.g. Zijin Gold, Sep 2025): no count and no market
        value until its first count is known, so it only becomes eligible then. Copying backwards would
        let the model buy it before the data existed. Morningstar behaves the same way.
    Returns (share counts, back-filled flags), one row per month.
    """

def load_shares(tickers, months, start=START, end=END, last_price=None, first_price=None):
    """Number of shares of each company at each month-end, split-adjusted, point in time.

    For each month: Yahoo's count if it passed the checks; otherwise the SEC's; otherwise the last
    known count carried forward. See _fill_share_counts for months before the first count.
    last_price: the last month-end with a price, per ticker. If Yahoo's prices stop early (Polyus: 2022),
      later splits were never applied to its prices, so they are not applied to its share counts.
    first_price: the first month-end with a price, per ticker. A first price after the test begins
      means a later listing (no back-fill).
    Returns (counts, back-filled flags).
    """

def load_rf(start=START, end=END):
    """Monthly risk-free return (the return on a safe investment: US Treasury bills).
    Yahoo gives the 3-month T-bill yield per YEAR in percent: /100 makes a decimal, /12 a monthly rate.
    The yield seen at the end of month t is earned during month t+1, so the series is shifted one month."""

def _finish(mcap, rets, months, universe=UNIVERSE):
    """Last steps shared by both data sources: give both tables the full set of columns and months, then
    apply WRITE_OFFS: stocks we lost access to (e.g. a company that stopped trading with no exit price).
    On the write-off date the stock's return is set to -100 % (we lose everything); afterwards it has no
    return and no market value, so it cannot be selected again."""

def _read_csv(csv):
    """Read a table from a web link (starts with "http") or from a file on disk."""

def load_comparators(csv, months):
    """Monthly returns of the peer funds named in COMPARATORS, one column per fund, as decimals
    (the file stores percent)."""
```

Suggested step comments for `load_prices` (insert as short comments above the blocks):
`# 1. Download daily prices (plus exchange rates for non-dollar stocks), keep the last value of each month.`
`# 2. Yahoo sometimes drops a ticker from a big download: ask again for those one by one (up to 3 rounds).`
`# 3. Stop if bonds, benchmarks or exchange rates are missing; only warn if a miner is missing.`
`# 4. Convert non-dollar prices to dollars.`
`# 5. Keep the requested tickers and months.`
Suggested step comments for `load_shares` per ticker:
`# a. Splits (Yahoo).  b. Ignore splits after the price history ends.  c. SEC counts by month.`
`# d. Yahoo counts by month, then check both sets.  e. Fill each month (back-fill or not).`

## Cross-slice notes
- `START`, `END`, `FX_TICKERS`, `FX_SCALE`, `SEC_HEADERS`, `WRITE_OFFS`, `COMPARATORS`, `BOND_ETFS`, `BENCH_TICKERS`
  are used here: slice owners of the constants should give each a one-line plain explanation (`SEC_HEADERS` is
  the identification the SEC requires from automated downloads; it carries a placeholder contact address).
- `_load_source` (core.py 1028-1037) is the only caller of the Yahoo path; its `last_price`/`first_price` dicts
  are built there, with an inline comment I'd keep. The name `first_price` there is a date (a month-end), not a
  price: a better name `first_price_month` / `last_price_month` would need changing in `load_shares` too. Because
  the callers pass them positionally this is safe, but it is outside slice B (decision D2).
- `_finish` default `universe=UNIVERSE`: fine.

## Decisions for the group
- D1: B-13 (drop `global`, use `.update`) and B-18 (loop instead of list comprehension) are the only
  restructures that touch logic lines; both give identical results (I confirmed the equivalences by reading, not
  by executing, as no offline snippet was needed). Group may prefer to take only the comment/docstring changes.
- D2: rename parameters `last_price`/`first_price` to `last_price_month`/`first_price_month` (touches
  core.py 1030-1032 and the docstring). Positional calls everywhere, tests do not pass them, so it is safe.
- D3: B-12 moves `_split_adjust` up; harmless but changes line numbers referenced in notes/docs, if any.
- No findings in this slice change any number; the only risks are `text-only` (about 17), `rename` (about 8) and
  `restructure` (B-12, B-13, B-16, B-18, B-19, B-21, B-23). No `arithmetic` proposals.
