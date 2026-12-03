# Slice D review: strategy engine (core.py 1043-1338)

Use-site facts (grep over `*.py`):
- `select_top_n`: only `tests/test_core.py:32-45`. `core.py` never calls it (`backtest` has its own array version).
- `eligible_at`: only `tests/test_core.py:206, 520`. `backtest` re-implements the rule as arrays (comment at core.py:1147).
- `rebalance_dates`: `backtest` (1146), `tests/test_core.py:517`. `mix_returns` only names it in its docstring.
- `asset_costs_bps`: `backtest` (1145), `tests/test_core.py:87, 514`.
- `bond_sleeve`: `backtest` (1134), `app.py:479`, `tests/test_core.py:199`.
- `mix_returns`: `benchmarks` only, plus `tests/test_core.py:780-819`.
- `BENCH_FREQ`: `benchmarks`, `param_study` only.
- `STUDY_IN_START` / `STUDY_SPLIT`: `app.py:853`, `build_notebook.py:158,159,634 (comment),834`.
- `param_study`: `app.py:838`, `build_notebook.py:634`, many tests. `above_median_both`: `app.py:955`, `build_notebook.py:725,739`, tests.
- `backtest` keyword names are used by `app.py` and the tests by keyword, so its PARAMETER names must not change. Only locals are free to rename.
- `tests/test_core.py:354-420` holds a slow, plain pandas copy of the engine (`select_top_n`, `rebalance_dates`, ... re-declared) used as a cross-check. That is why `core.select_top_n` and `core.eligible_at` still exist.

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| D-01 | core.py:1043 | explain | adds-text | Section banner only "Strategy" | Add a 6-line plain-English "how the strategy works" comment block under the banner (text below) | Reader gets the recipe before the code | Comment only | none |
| D-02 | core.py:1101-1201 `backtest` | structure | restructure | One 100-line function: set-up, array building, loop with rebalance inside | Same function, but split into numbered, commented steps (STEP 1 ... STEP 5, text below). Optional: extract two pure helpers `_allowed_miners(...)` (core.py:1147-1156) and `_target_weights(...)` (1167-1179) | Reads like a recipe: choose, weigh, trade, earn, drift | Statements keep their order and operands; helpers just move the same lines | none (private helpers) |
| D-03 | core.py:1128-1201 locals | names | rename | `w, w_hist, caps_all, r_all, rf_next, cost_rate, is_rb, n_elig, n_dec, col, cand, caps, top_pos, c, bond_pos, out, grown, total, trade, r_next` | `weights, weights_history, market_caps, next_month_returns, tbill_next, cost_per_unit_traded, is_rebalance_month, n_miners, n_months, column_of, candidate_cols, candidate_caps, chosen_cols, chosen_caps, bond_slots, results, grown_values, grown_total, amount_traded, returns_next_month` | Names say what the number is | Local names only | none (no local escapes the function) |
| D-04 | core.py:1142-1144 | structure | restructure | `rf_next = (data["rf"].reindex(...).fillna(0.0).to_numpy(...) if "rf" in data else np.zeros(...))` then `np.where(...)` | `if "rf" in data:` / `else:` four plain lines, then a one-line comment "a missing return = the T-bill rate" | Removes parenthesised conditional expression | Same calls, same order | none |
| D-05 | core.py:1146 | structure | restructure | `is_rb = months[:-1].isin(rebalance_dates(months[:-1], freq))` | Keep, rename (D-03) and comment: "True for months at the end of which we rebalance" | Reader does not know `isin` here is a yes/no list | Unchanged call | none |
| D-06 | core.py:1147-1156 | structure + explain | restructure | Inline if/else building `allowed`, with a dict `col` and a loop | Move into `_allowed_miners(months, eligible, universe, markets)` returning the True/False grid, with the docstring below; call site `allowed = _allowed_miners(...)` | Removes 10 lines of set-up noise from the recipe; names the rule | Moved verbatim | none |
| D-07 | core.py:1156-1157 | names | rename | `candidates`, `bond_pos = [(n_elig + k, share) ...]` | `can_be_held` grid; `bond_slots` = (column number of the bond, its share) | Explains tuples | local | none |
| D-08 | core.py:1165-1185 | structure | restructure | Rebalance block nested inside the loop, `bond_total = 1 - miner_weight if len(top_pos) else 1.0` | Explicit `if len(chosen_cols): bond_total = 1 - miner_weight  else: bond_total = 1.0`; comment each step "1 pick, 2 weigh, 3 add bonds, 4 trade and cost" | Removes conditional expression packed into an assignment | `1 - miner_weight` evaluated identically; no extra float ops | none |
| D-09 | core.py:1169 | structure | restructure | `top_pos = cand[np.argsort(-caps, kind="stable")][:n] if n > 0 else cand[:0]` | `if n > 0:` pick `cand[np.argsort(-caps, kind="stable")][:n]` `else:` empty. Comment: "largest first; ties keep their original order, like pandas nlargest" | One-liner with a trick (`-caps`) is explained | Same expression | none |
| D-10 | core.py:1173-1177 | explain | text-only | `miner_weight * c / np.nansum(c)` | Keep the arithmetic EXACTLY (left to right: (miner_weight*c)/sum). Add comment: "bigger company, bigger share; shares add up to miner_weight" | Meaning | Not touched | none |
| D-11 | core.py:1187-1194 | explain + names | text-only + rename | `gross`, `net = (1 - cost) * (1 + gross) * (1 - fee_pa / 12) - 1` | Keep formula untouched, add a comment: "cost paid up front, fee taken monthly (fee_pa / 12)". Optionally name `fee_per_month = fee_pa / 12` only if first verified identical (it is: same float op, hoisted out of loop, but then `(1 - fee_per_month)` is the same value). Mark as optional `arithmetic-safe` | Names the three ingredients | Hoisting `fee_pa / 12` computes the same double | none |
| D-12 | core.py:1192-1194 | explain | text-only | `grown = w * (1 + r_next)` `w = grown / total if total != 0 else w` | Comment: "Between rebalances the winners grow, so their weight drifts up. Weights are rescaled to add to 1." Write as if/else | The conditional expression is plain | Same ops | none |
| D-13 | core.py:1196-1201 | explain | text-only | `out[:, 1]` etc. | Name the four columns once: `GROSS, NET, TURNOVER, COST = 0, 1, 2, 3` (local) or a comment next to `out = np.zeros((n_months, 4))` | `out[:, 1]` is cryptic | Indices identical | none |
| D-14 | core.py:1046-1054 `select_top_n` | dead-code | text-only (or restructure) | Public function never called by core/app/notebook; only tests call it | Either (a) keep and add the docstring note "The model itself does the same thing inside `backtest` for speed; this plain version is kept as a readable reference and cross-checked by the tests", or (b) delete (changes test_core.py:32-45) | The notebook reader sees a function that is never used, which confuses | (a) comment only | (b) tests/test_core.py 32-45, plus its copy at 354 is separate and unaffected |
| D-15 | core.py:1088-1098 `eligible_at` | dead-code | text-only | Same situation as D-14; the loop uses variable `x`, double `start is not None` condition | (a) Same note as D-14 and rename `x`->`ticker`; (b) delete (tests 206, 520). Also simplify to: `if start is not None: ok = t >= pd.Timestamp(start)` / `else: ok = universe.loc[ticker, "developed"]` | Removes a two-sided condition | Same boolean result: if `start` is not None the second clause is False, and the other way round | tests only if (b) |
| D-16 | core.py:1071-1077 `asset_costs_bps` | explain/structure | restructure | nested `np.where(is_etf, etf, np.where(currency == "USD", us, intl))` | Two plain steps: `cost = np.where(currency == "USD", us, intl)` then `cost = np.where(is_etf, etf, cost)` | Nested call turned into steps | Identical selection, values are only picked, never computed | none |
| D-17 | core.py:1080-1085 `bond_sleeve` | explain | text-only | docstring "Normalize" | Plain docstring (below) | Explains why it divides by total | text | none |
| D-18 | core.py:1204-1228 `mix_returns` | names | rename | `r`, `R`, `w`, `comp`, `gap`, `reset`, `i` | `returns`, `return_values`, `weights`, `parts`, `is_data_gap`, `reset_after`, `month` | `R` vs `r` differ by case only: a trap for beginners | local; BUT the parameter `r` is used positionally in tests (780-819: `core.mix_returns(r, {...}, "M", rf)`) and `benchmarks` calls positionally. Renaming the parameter is safe | tests are positional | none |
| D-19 | core.py:1223-1227 | explain | text-only | `if np.isnan(R[i]).any(): continue` | Comment "if any part has no return this month, leave the month blank and keep the old weights" | Not obvious | text | none |
| D-20 | core.py:1213-1215 | structure | restructure | `comp.mask(gap, pd.DataFrame({c: rf.reindex(comp.index) for c in cols}))` | Name the step: `tbill_per_part = pd.DataFrame(...)` then `parts = parts.mask(is_data_gap, tbill_per_part)` and a comment: "inside a part's history, a missing month earns the T-bill rate" | Comprehension inside a call | Same objects, same order | none |
| D-21 | core.py:1231 `BENCH_FREQ` | explain | text-only | Fine comment | Keep. | | | none |
| D-22 | core.py:1234-1250 `benchmarks` | explain | text-only | Mixed one-line comments | Add short comment above the DataFrame: "the six comparison portfolios; the first is the main one the strategy is judged against". DO NOT change the label strings (output). | | text | none |
| D-23 | core.py:1257-1318 `param_study` | structure | restructure | 60-line function; the period masks are built inside the loop under `if bench is None or not bench.index.equals(r.index)` | Extract `_study_periods(index, in_start, split)` (returns the four masks) and `_run_measures(...)` for the inner `for p, mask` block. Keep the lazy "first run" set-up (the index never changes between runs of the same data, so the `if` fires only once: say so in a comment) | The loop body becomes: run, measure, store | Same calls in the same order | none |
| D-24 | core.py:1273 | structure | text-only | `import itertools` in the middle of the function | Move to the imports at the top of core.py (check it is not already imported there) | Imports belong at the top | no effect on values | none |
| D-25 | core.py:1283-1284 `measures` | explain | text-only | dict code -> label | Comment "short column code -> name used by `metrics()`; do not change, the strings are looked up in `metrics()`" | Explains coupling | text | none |
| D-26 | core.py:1309-1314 | names | rename | `p, mask, m, k, name` | `period, in_period, period_metrics, short, label`; magic `12` -> comment "fewer than 12 months = less than a year, not meaningful" (or `MIN_MONTHS = 12` local const) | | same value | none |
| D-27 | core.py:1304-1307 | explain | text-only | dict `periods` | Comment on each mask: full / in / out / pre (text below) | | text | none |
| D-28 | core.py:1321-1336 `above_median_both` | names/explain | rename | `s`, `p`, `both`, `ranks` | `ranked`, `period`, `survivors`, `rank_columns`; comment "len(...)/2 = the median position; a design is kept if its rank is in the better half in every period" | | local | none |
| D-29 | core.py:1253-1254 | explain | text-only | Two-line comment split across both constants | Give each its own comment: `STUDY_IN_START` "first day of the in-sample (design) period"; `STUDY_SPLIT` "last day of the in-sample period; later dates are out-of-sample" | Each constant explained once | text | none |
| D-30 | core.py:1128-1131 | explain | text-only | `is_royalty`, `keep` | Comment "keep = the miners allowed by the royalty/silver switches"; rename `keep`->`allowed_by_switches`, `is_royalty` fine | | local | none |
| D-31 | core.py:1123-1127 docstring | explain | text-only | "Implementation: ... NumPy arrays ... np.nansum adds in the same order as pandas' Series.sum" | Move the technical paragraph out of the top docstring into a comment at STEP 2 so the docstring is only the recipe (text below). Do NOT drop the warning that float order matters | Non-programmer reads the recipe first | comment only | none |

## Float-order guard-rails (arithmetic that must stay byte-identical)
Do not touch: `miner_weight * c / np.nansum(c)`; `miner_weight / len(top_pos)`; `bond_total * share`; `np.abs(target - w)`; `np.nansum(trade * cost_rate)`; `np.nansum(w * r_next)`; `(1 - cost) * (1 + gross) * (1 - fee_pa / 12) - 1`; `w * (1 + r_next)`; `grown / total`; `... / 1e4` for cost rate; in `mix_returns` `w @ R[i]` and `grown / grown.sum()`. Renames and moving a block into a helper are safe as long as the same operations are applied to the same arrays. Don't vectorise the loops (arithmetic risk).

## Proposed docstrings and comments

**Section banner (D-01)**
```
# How the strategy works, in plain words
# At the end of every quarter (the "rebalance"):
#   1. Look at the miners that were trading and allowed (developed-market headquarters, royalty/silver switches).
#   2. Keep the N largest by market value. Only information known on that day is used (point-in-time).
#   3. Give them the miner share (default 40%), equally (or in proportion to size); the rest goes into Treasuries.
#   4. Pay trading costs on whatever has to be bought or sold to reach those weights.
#   5. Hold for the next month and earn that month's returns, less the monthly management fee.
# Between rebalances nothing is traded: winners simply grow into a bigger share of the portfolio ("drift").
```

**select_top_n**
```
"""The N biggest miners (by market value) that can be bought at month-end t.

mcap: market value of each miner at each month-end (empty = not trading that month).
eligible: the miners the current settings allow (e.g. royalty companies switched on or off).
Only row t is read, so nothing from the future can leak in. Returns fewer than N names if fewer qualify.
(`backtest` does the same selection inside its loop, on arrays, for speed; this readable version
is kept as a reference and checked by the tests.)"""
```

**rebalance_dates**
```
"""The month-ends on which the portfolio is reset to its target weights.

freq: "M" every month, "Q" every quarter (Mar, Jun, Sep, Dec), "A" once a year (Dec).
The first month is always included, because that is when we first invest."""
```

**asset_costs_bps**
```
"""What it costs to trade each asset, in basis points (1 bp = 0.01%) of the amount bought or sold.

Treasury ETFs pay `etf`; shares quoted in US dollars pay `us`; shares quoted in other currencies pay `intl`."""
```

**bond_sleeve**
```
"""The Treasury part of the portfolio as {fund: share}, with shares adding up to 1.

Accepts one fund ("IEF"), a mix such as {"SHY": 0.5, "TLT": 0.5}, or pairs (("SHY", 0.5), ...).
Funds with zero weight are dropped, and the rest are scaled so they sum to exactly 1."""
```

**eligible_at**
```
"""The miners that may be held on date t.

markets="all": every miner. markets="developed": only miners headquartered in a developed market on
that date (a few companies moved their headquarters, so the answer depends on t).
(`backtest` applies the same rule to all dates at once; this version is the readable reference.)"""
```

**backtest** (docstring)
```
"""Run the strategy month by month. Weights chosen at the end of month t earn the returns of month t+1.

Each rebalance: pick the `n` largest eligible miners, give them `miner_weight` in total (equal shares,
or in proportion to market value with weighting="mcap"), put the rest in the bond fund(s) `bond`,
and pay trading costs on the amount traded. Between rebalances the weights drift with returns.
Every month the management fee (fee_pa / 12) is deducted. Set costs and fee to 0 for gross results.

Settings: markets "developed" (default) or "all"; include_silver / include_royalty switch those
miner types in or out; freq "M", "Q" (default) or "A".

A held miner with no return in a month (taken over and delisted, or a data gap) earns the T-bill rate
that month: its value is treated as cash until the next rebalance.

Returns a dict: monthly net returns ("returns"), returns before costs and fees ("gross"), turnover,
trading cost, the weights at the start of each month, and the miners held after each rebalance."""
```
Step comments inside:
```
# STEP 1  Which miners are in play? (royalty / silver switches, bond mix)
# STEP 2  Put the data in plain arrays (one row per month-end), so the loop below is fast.
#         The sums use np.nansum, which adds in the same order as pandas, so results match exactly.
# STEP 3  Which miners are allowed and trading at each month-end?
# STEP 4  Loop over months:
#           on a rebalance month: pick -> weigh -> add bonds -> trade and pay cost
#           every month: earn next month's returns, deduct the fee, let weights drift
# STEP 5  Pack the results into tables.
```

**mix_returns**
```
"""Monthly returns of a fixed-mix portfolio, e.g. 40% GDX / 60% IEF, with no trading costs.

The mix is reset to its starting weights on the same month-ends as the strategy (see rebalance_dates)
and drifts with returns in between. If a part has no return in a month in the middle of its history
(a data gap), it earns the T-bill rate `rf`, as a held asset does in the strategy. Months before a part
starts or after it ends stay blank."""
```

**benchmarks**
```
"""Monthly returns of the portfolios the strategy is compared with.

The 40/60 and 60/40 mixes are reset on the strategy's schedule (`freq`), with no costs. Single funds
(GDX, GLD, IEF) are simply held. Peer funds are added when their data has been loaded."""
```

**param_study**
```
"""Run the strategy for every combination of design choices and score each one.

grid: the choices to try (miner share, number of miners, weighting, markets, silver, royalty;
720 combinations by default). Any entry you give replaces that default list.
fixed: settings that stay the same in every run (bond, freq, costs, fee).
benchmark: the comparison portfolio used for alpha (return above what the benchmark explains) and its t-stat.
For each run we measure Sharpe ratio (return per unit of risk), return (CAGR), volatility, maximum
drawdown, alpha and alpha t-stat over four periods (column suffix):
  full  the whole sample;
  in    in-sample, in_start to split (2010-2017): the designs are ranked on this period;
  out   out-of-sample, after split (2018 to the end): a check on data not used for ranking;
  pre   out-of-sample, before in_start (2000-2009; blank if the data start later, e.g. Yahoo from 2010).
rank_in: 1 = best in-sample Sharpe ratio."""
```

**above_median_both**
```
"""Designs that rank in the better half in EVERY chosen period.

metric: "sharpe", "tstat" (alpha t-stat), "alpha", ... (higher = better).
periods: which period suffixes must all be in the better half, e.g. ("in", "out") or ("in", "out", "pre").
Adds rank_<period> (1 = best) and worst_rank (the weakest of those ranks); sorted by worst_rank, then rank_in.
Caution: picking designs using the out-of-sample periods means those periods are no longer a clean test."""
```

## Sketch of the readable loop (same operations, renamed; for the group to see the target look)
```python
for month in range(n_months):
    turnover, cost = 0.0, 0.0
    if is_rebalance_month[month]:
        # 1 pick the n largest miners that are allowed and trading
        candidate_cols = np.flatnonzero(can_be_held[month])
        candidate_caps = market_caps[month, candidate_cols]
        if n > 0:
            chosen_cols = candidate_cols[np.argsort(-candidate_caps, kind="stable")][:n]
        else:
            chosen_cols = candidate_cols[:0]
        # 2 weigh them (no miner data yet: everything in bonds)
        target = np.zeros(len(assets))
        if len(chosen_cols):
            bond_total = 1 - miner_weight
            if weighting == "mcap":
                chosen_caps = market_caps[month, chosen_cols]
                target[chosen_cols] = miner_weight * chosen_caps / np.nansum(chosen_caps)
            else:
                target[chosen_cols] = miner_weight / len(chosen_cols)
        else:
            bond_total = 1.0
        # 3 bonds take the rest
        for col, share in bond_slots:
            target[col] = bond_total * share
        # 4 trade to the target and pay the cost
        amount_traded = np.abs(target - weights)
        turnover = float(np.nansum(amount_traded))
        cost = float(np.nansum(amount_traded * cost_per_unit_traded))
        weights = target
        holdings[months[month]] = [eligible[j] for j in chosen_cols if target[j] > 0]
    # earn next month's returns, then fee
    returns_next_month = next_month_returns[month]
    gross = float(np.nansum(weights * returns_next_month))
    net = (1 - cost) * (1 + gross) * (1 - fee_pa / 12) - 1
    results[month] = gross, net, turnover, cost
    weights_history[month] = weights
    # drift
    grown_values = weights * (1 + returns_next_month)
    grown_total = np.nansum(grown_values)
    if grown_total != 0:
        weights = grown_values / grown_total
```
Note: the original assigns `bond_total` before the `if` and the weights in the same order; the above evaluates the identical expressions. Run `tests/test_core.py` (it compares `backtest` with the pandas reference loop) to confirm.

## Cross-slice notes
- The notebook shows `select_top_n` and `eligible_at` as code cells content but they are never executed by the notebook flow: reader confusion (see D-14/D-15). The tests contain their own slower copies (tests/test_core.py:354-420), so removal would not lose the cross-check.
- `param_study` reads `data["rf"]` directly while `backtest` and `benchmarks` guard with `"rf" in data`: inconsistent (not a readability issue to fix now; a one-line comment would explain).
- `metrics()` (next slice) provides the labels in `measures` (D-25): coordinate the comment wording.
- `PRIMARY_BENCH`, `COMPARATORS`, `DEVELOPED_FROM`, `COSTS_BPS`, `MGMT_FEE`, `MARKETS`, `BOND_ETFS`: defined earlier (other slices) and need their own plain-English comments; the engine slice relies on them.
- In `build_notebook.py:634` the comment "in = STUDY_IN_START..STUDY_SPLIT" is the notebook-visible text; keep consistent with D-29.

## Decisions for the group
1. `select_top_n` and `eligible_at` (D-14/D-15): keep as documented reference functions (zero risk) or delete them (4 test edits, shorter notebook). Recommendation: keep with the explanatory note, unless the group wants a leaner cell.
2. Extract helpers `_allowed_miners`, `_target_weights`, `_study_periods` (D-02, D-06, D-23) versus only commenting and renaming inside the long functions. Helpers make `backtest` shorter (about 70 lines) but the reader has to look up three more functions; inline comments keep everything in one place. Recommendation: extract `_allowed_miners` only, and use STEP comments for the rest.
3. Whether to hoist `fee_pa / 12` (D-11): identical numerically; skip unless wanted.
