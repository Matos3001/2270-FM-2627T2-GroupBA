# Slice E: core.py 1339-1555, performance measures

Use sites (grep): `metrics` and `performance_table` are used in build_notebook.py (272, 497, 517, 557, 568, 602, 836-837,
853-854, 886, 913) and core.py:1313; `cumulative` in build_notebook.py 426 and 934; `t_critical` in build_notebook.py 642
and app.py 498; `app.py` 471-701 uses performance_table, cumulative, trailing_returns, calendar_returns,
drawdown_series, drawdown_episodes. Tests use all of them (tests/test_core.py 108-286, 574, 608, 810, 830-836).
Nothing in this slice is dead. Only locals are renamed below, so no use site changes.

## Findings

| ID | Where | Category | Risk | Now | Proposed | Why it reads better | Why output is unchanged | Also touches |
|---|---|---|---|---|---|---|---|---|
| E-01 | core.py:1342-1354 `_ols_alpha` | explain | text-only | One-line docstring, no meaning of alpha/beta/t-stat | Full docstring (below) | A beginner learns what alpha, beta and the t-stat are | Docstring only | none |
| E-02 | core.py:1342-1354 | names | rename | `y, x, n, xm, ym, sxx, s2, se_alpha, resid` | `fund_excess, bench_excess, months, bench_mean, fund_mean, bench_spread, resid_variance, alpha_std_error, residuals`; `sxx` becomes `bench_variation` | Words instead of statistics shorthand | Local names only, same operations in the same order | none (locals; keyword args not used: tests call `_ols_alpha(y, x)` positionally at test_core.py:810) |
| E-03 | core.py:1357-1390 `metrics` | explain | text-only | Dense docstring paragraph | Bullet-style docstring, one line per measure (below) | Each measure gets plain meaning and formula in words | Docstring only | none |
| E-04 | core.py:1369-1377 `metrics` | names | rename | `df, ex, bx, te, same, wealth` | `shared, excess, bench_excess, tracking_error, is_benchmark, growth_of_1` | Says what each series is | Locals only | none |
| E-05 | core.py:1369-1376 | explain | text-only | Few comments | Add section comments: "1 Keep only months where all three series exist", "2 Excess return = return minus risk-free", "3 Regression of excess on benchmark excess" | Steps visible | Comments only | none |
| E-06 | core.py:1376 | structure | restructure | `alpha, beta, t_alpha = (0.0, 1.0, np.nan) if same else _ols_alpha(...)` | `if is_benchmark: alpha, beta, t_alpha = 0.0, 1.0, np.nan` / `else: alpha, beta, t_alpha = _ols_alpha(...)` | Conditional expression packed in an assignment becomes two plain branches | Same values, same call, same order | none |
| E-07 | core.py:1387 | structure | text-only | Inline comment mid-expression | Keep, but move to a line above the return dict: "No information ratio when the gap to the benchmark is constant (tracking error 0)" | Shorter dict line | Comment only | none |
| E-08 | core.py:1393-1394, 1446-1448 `METRIC_NAMES`, `EXTRA_NAMES` | explain | text-only | Defined after the functions that use them, no comment | Comment above each (below). Moving the constants above the functions is optional (see Decisions) | Reader sees why the list exists | Comment only | none |
| E-09 | core.py:1397-1400 `max_drawdown` | explain | text-only | One-line docstring; `np.concatenate([[1.0], ...])` unexplained | Docstring and comment (below) | Explains drawdown and why a 1.0 is prepended | Docstring/comments only | none |
| E-10 | core.py:1397-1400 | names | rename | `r`, `wealth` | `monthly_returns`, `growth_of_1` | Plain words | Locals/param; callers pass positionally (app/tests use `max_drawdown(r)` positionally, test_core.py:260) | none |
| E-11 | core.py:1403-1410 `t_critical` | explain | text-only | Docstring uses "Bonferroni", "Student-t" | Docstring (below) | Explains why a cut-off is needed and what Bonferroni does | Docstring only | none |
| E-12 | core.py:1403-1410 | names | rename | `p` | `level_per_test`; and a named step `tail_prob = level_per_test / 2 if two_sided else level_per_test` is NOT proposed (would change `1 - p/2` arithmetic order; leave the ppf expression as is) | Meaningful name | Local rename only, expression untouched | none |
| E-13 | core.py:1406 | structure | restructure | `from scipy import stats` inside the function | Leave inside (lazy import keeps app start fast), add comment "imported here so scipy is only needed when this is called" | Explains an unusual place for an import | Comment only | none |
| E-14 | core.py:1413-1443 `extra_metrics` | explain | text-only | Docstring cuts off, no formulas for Best/Worst, % positive, skew, kurtosis, correlation | Full docstring (below) | Every row of the extended table is explained | Docstring only | none |
| E-15 | core.py:1421-1443 `extra_metrics` | names | rename | `df, ex, mdd, up, down` | `shared, excess, worst_drawdown, bench_up_months, bench_down_months` | Plain words | Locals only | none |
| E-16 | core.py:1421 and 1369 | duplication | restructure | Same `pd.concat({"r","b","rf"}, axis=1, sort=True).dropna()` in `metrics` and `extra_metrics` | Optional helper `_shared_months(r, bench, rf)` returning the frame | One definition of "months where all three exist" | Identical call, just moved | none (private helper, new name in core.py only). Low value: see Decisions |
| E-17 | core.py:1377-1379, 1426-1428 | duplication | restructure | CAGR formula repeated in `metrics` and `extra_metrics` | Optional helper `_cagr(monthly_returns)` doing `growth.iloc[-1] ** (12 / len) - 1` | One place to explain CAGR | Same operations: cumprod, last value, `** (12/len) - 1`; must be given the already-aligned df["r"] so len is unchanged | none |
| E-18 | core.py:1451-1460 `performance_table` | names | rename | `c`, `m`, `rows` | `name`, `measures`, `rows_by_series` | Plain words | Locals only | none |
| E-19 | core.py:1451-1460 | explain | text-only | One-line docstring | Docstring (below) | Says extended adds the second table of measures | Docstring only | none |
| E-20 | core.py:1463-1474 `cumulative` | explain | text-only | Docstring ok; loop body hard to follow (`pos - 1`, `iloc` slicing) | Add comments inside the loop (below) | Explains why a late-starting series is blanked and started at 1 | Comments only | none |
| E-21 | core.py:1468-1473 `cumulative` | names | rename | `c`, `out`, `pos` | `name`, `growth`, `first_row` | Plain words | Locals only | none |
| E-22 | core.py:1477-1495 `trailing_returns` | explain | text-only | Docstring terse; `asof`, YTD, ITD jargon; `n` | Docstring (below) | Defines each window | Docstring only | none |
| E-23 | core.py:1477-1495 | names | rename | `s`, `n`, `out`, `growth` (reused twice) | `to_date`, `months_available`, `results`, `growth` split into `window_growth` (in loop) and `total_growth` (ITD) | Same name no longer means two things | Locals only; the two values are computed separately already | none (`asof` is a keyword at app.py? Calls pass `end` positionally, so a rename of `asof` is NOT proposed: keep it) |
| E-24 | core.py:1491 | structure | restructure | `growth ** (12 / months) - 1 if (months > 12 and name != "YTD") else growth - 1` | `if months > 12 and name != "YTD": results[name] = growth ** (12 / months) - 1` / `else: results[name] = growth - 1` | Conditional expression inside an assignment becomes two plain branches | Same expressions | none |
| E-25 | core.py:1494 | structure | restructure | `(growth ** (12 / n) - 1).where(n > 12, growth - 1)` | Keep the expression; add a comment "more than 12 months: annualised; otherwise the plain total return" | `.where` is non-obvious | Comment only | none |
| E-26 | core.py:1498-1501 `calendar_returns` | explain | text-only | Fine, but one-liner chain | Add comment of the 3 steps (below). Keep the one-liner (splitting it is optional and safe) | Explains groupby/prod | Comment only | none |
| E-27 | core.py:1504-1507 `drawdown_series` | explain | text-only | Docstring ok, no definition | Docstring (below) | Defines drawdown in words | Docstring only | none |
| E-28 | core.py:1510-1555 `drawdown_episodes` | structure | restructure | One 45-line function: build wealth, walk months, tabulate | Keep one function but add numbered step comments (below); optionally move nested `months` helper to the top of the function and name it `whole_months_between` | The nested `def months` sits in the middle after the loop; reader sees it late | Same operations; only the position of the `def` changes | none |
| E-29 | core.py:1510-1555 | names | rename | `r, d, v, cur, ep, a, b, p, t, rc, first` | `returns, date, value, open_episode, episodes_table, start, end, peak, trough, recovery` | Plain words | Locals only; `top` is a keyword used by app.py:682/701 so keep it | none |
| E-30 | core.py:1520-1522 | structure | restructure | `wealth = cumulative(r.to_frame("x"))["x"] if len(r) else pd.Series(dtype=float)` then `if len(wealth) < 2: wealth = pd.Series(dtype=float)` | Two plain `if` blocks: "if the series has no returns, there is nothing to find" / "growth path has only the starting 1" | Removes a conditional expression and a second reassignment | Same results in every case | none |
| E-31 | core.py:1523 | structure | restructure | `peak_val, peak_date = (wealth.iloc[0], wealth.index[0]) if len(wealth) else (np.nan, pd.NaT)` | Plain `if len(wealth): ... else: ...` | Same reason | Same values | none |
| E-32 | core.py:1411/1425 etc. | explain | text-only | `np.sqrt(12)`, `12` are unexplained | One comment in `metrics`: "12 = months per year; volatility scales with the square root of time, returns scale with time" | Explains the annualisation | Comment only | none |

## Proposed docstrings and comments

### `_ols_alpha`
```
"""Fit a straight line through the fund's monthly excess returns against the benchmark's
(ordinary least squares) and return (alpha, beta, t-stat of alpha).

Excess return = return minus the risk-free rate (what the fund earned above cash).
Beta: how many percent the fund moves when the benchmark moves 1% (1.0 = moves with it).
Alpha: the monthly return left over when the benchmark's excess return is zero, i.e. what
the fund earned beyond what its benchmark exposure explains.
t-stat of alpha: alpha divided by its standard error. Far from 0 (roughly beyond 2) means
the alpha is unlikely to be luck.
Returns three NaN when fewer than 3 months exist or the benchmark never moves."""
```
Step comments: `# beta = how the two series move together / how much the benchmark moves on its own`;
`# alpha = fund average minus beta x benchmark average`; `# residuals = what the line fails to explain each month`;
`# s2 = average squared residual (n - 2 because two numbers were fitted)`.

### `metrics`
```
"""Headline risk and return figures from monthly returns, using only months where the
series, the benchmark and the risk-free rate all exist. Each is in plain words:

CAGR: the steady yearly growth rate that turns 1 into the final value (compound return).
Mean return (ann.): average monthly return x 12. Higher than CAGR when returns are bumpy.
Ann. volatility: how much monthly returns swing (standard deviation) x square root of 12.
Sharpe ratio: return per unit of risk = annualised average excess return / annualised
    volatility of the excess return (excess = return minus the risk-free rate).
Alpha (ann.): yearly return beyond what the benchmark exposure explains (monthly alpha x 12).
Alpha t-stat: alpha divided by its standard error; |t| above about 2 suggests it is not luck.
Beta: sensitivity to the benchmark (1.0 = moves one-for-one). Not annualised.
Tracking error: how much the gap to the benchmark (return minus benchmark) swings,
    annualised: standard deviation x square root of 12.
Information ratio: annualised average gap to the benchmark / tracking error.
Max drawdown: the worst fall from a previous high, counted from the starting value of 1
    (so a fall in the first month counts).
Months: number of months used.
With fewer than 3 shared months nothing can be estimated and every measure is NaN."""
```

### `METRIC_NAMES` / `EXTRA_NAMES`
```
# Column labels of the metrics() table, in display order. Used to fill NaN when there is too little data.
# Column labels of the extra_metrics() table, in display order.
```

### `max_drawdown`
```
"""Largest fall from a previous high, as a negative number (-0.30 = down 30%).
Worked out on the growth of 1 euro/dollar, which starts at 1 so a loss in the first month counts."""
```
Comments: `# growth of 1 starting at 1`; `# each month's value / best value so far - 1 = distance below the peak`.

### `t_critical`
```
"""How large an alpha t-stat must be to count as statistically significant, for `months`
monthly observations (Student-t cut-off with months - 2 degrees of freedom).
level: chance of a false alarm we accept (0.05 = 5%). two_sided: count both positive and
negative alpha. tests > 1: the Bonferroni correction, i.e. when many variants are tried the
level is divided by the number of tries so a lucky one does not look significant.
NaN with fewer than 3 months."""
```

### `extra_metrics`
```
"""Further measures (monthly data, same months rule as metrics()):

Sortino ratio: like Sharpe but only counts bad months as risk = annualised mean excess
    return / downside deviation.
Calmar ratio: CAGR / size of the max drawdown (return per unit of worst fall).
Downside deviation: annualised size of the months where excess return is below zero.
Best month / Worst month: highest and lowest monthly return.
% positive months: share of months with a return above zero.
VaR 95% (monthly): the monthly return that was beaten (worse) in only 5% of months.
Skewness: lopsidedness of returns (negative = occasional big losses).
Excess kurtosis: how fat the tails are compared with a normal bell curve (0 = normal).
Correlation: how closely the fund moves with the benchmark (-1 to +1).
Up capture / Down capture: average fund return in months the benchmark rose (fell) divided
    by the benchmark's average return in those months. Up above 1 and down below 1 is good."""
```

### `performance_table`
```
"""Table with one row per return series, every row measured against the same benchmark and
risk-free rate. extended=True adds the further measures from extra_metrics()."""
```

### `cumulative`
```
"""Growth of 1 over time: what 1 invested at the start would be worth after each month.
The path starts at 1 one month before the first return. A series that begins later
(for example a newer fund) is blank until the month before its first return, where it starts at 1."""
```
Loop comments: `# first month with a return for this series`; `# blank everything before the starting row`; `# the starting row itself is 1`.

### `trailing_returns`
```
"""Returns over the last months ending at `asof`, one column per window:
YTD = since 1 January; 1Y/3Y/5Y/10Y = last 12/36/60/120 months; ITD = since inception, i.e.
since the series' own first return. Windows longer than one year are shown per year
(compound annual); shorter ones are total returns. A window with a missing month is blank."""
```

### `calendar_returns`
```
"""Total return of each calendar year (one row per year), by compounding the monthly returns.
A first or last year with fewer than 12 months is the return over the months available."""
```
Comment: `# 1 + return per month, multiplied within each year, minus 1`.

### `drawdown_series`
```
"""For every month, how far below its previous high the series is (0 at a new high, -0.2 = 20% below).
The growth path starts at 1, so a loss in the first month counts."""
```

### `drawdown_episodes`
```
"""List of the worst drawdown episodes, deepest first. An episode runs from a peak (the last
high before the fall), to the trough (the lowest point) and ends at the recovery (first
month-end back at or above the peak; blank if not yet recovered).
Depth = fall from peak to trough. Months down = peak to trough; Months to recover = trough to
recovery; Total months = peak to recovery. Late-starting series begin at 1 the month before
their first return; months without a return are skipped."""
```
Step comments: `# 1 Growth of 1 for the months this series has`; `# 2 Walk forward month by month, tracking the highest value so far`;
`# new high: any open episode ends here (recovery)`; `# below the peak: start an episode, or deepen the open one`; `# 3 Turn the episodes into a table with month counts`.

## Cross-slice notes
- core.py:1313 (calls `metrics` inside another function) will inherit the new docstring; no change needed there.
- The wording "monthly excess return = return minus risk-free" and "growth of 1" recur across slices; use the same wording
  everywhere (suggest the group fix a short glossary in the notebook's assumptions section, `adds-text`).
- build_notebook.py:34-ish table formats (`PERF_FMT`) refer to the names in METRIC_NAMES; do not change those strings.

## Decisions for the group
1. Do the optional helpers (E-16, E-17: shared-months helper and `_cagr`) go in? They remove duplication but add two
   named functions to read; the output is identical. Recommendation: `_cagr` yes only if the group wants "CAGR" explained in one place; E-16 skip.
2. Move `METRIC_NAMES` / `EXTRA_NAMES` above their functions (read order) or keep them below (diff size). Recommendation: move above, zero effect on output.
3. Apply the local renames (E-02, E-04, E-10, E-15, E-18, E-21, E-23, E-29) as one batch; no outside code changes.
