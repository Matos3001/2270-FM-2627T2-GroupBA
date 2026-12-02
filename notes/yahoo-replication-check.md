# Yahoo replication check (review item #6)

Reference note, 2026-12-01. Nothing in the code was changed; this records what the Yahoo (API-only) data
returns, so the fix for item #6 can be decided from it.

## Question
The notebook's table "Miners held only in the Morningstar run (Yahoo cannot see them)" lists Pan American
Silver and Alamos Gold, which are in our Yahoo candidate list. Are they on Yahoo, and are they treated
correctly in the Yahoo run?

## Method
Both runs from 2010 with the default design: Morningstar (`load_data(source="morningstar")`, sliced to 2010)
and Yahoo (`load_data(source="yahoo")`, live download on 2026-12-01). For every quarter-end, the miners held
by Morningstar but not by Yahoo were compared with what Yahoo had: market cap, rank among developed-HQ
candidates, close price, share count and its source.

## Findings
1. **173 (quarter, miner) pairs are held only by Morningstar.** 166 of them are the acquired companies Yahoo
   has no data for: Newcrest (56 quarters), Goldcorp (38), Randgold (36), Yamana (22), Kirkland Lake (14).
   Five more are two companies outside our static list (Zijin Gold International 4, Red Back Mining 1).
   These are the survivorship effect the notebook describes.
2. **Pan American Silver and Alamos Gold are on Yahoo, with full data.** Each appears in the table for
   **one quarter only**: Pan American in Jun 2024, Alamos in Sep 2024. In both quarters Yahoo's market cap
   matched Morningstar's (ratio 1.001), but the miner ranked 11th instead of 10th.
3. **The cause is a data error for Hecla Mining.** In those quarters Yahoo's top 10 included Hecla with a
   market cap of $3,038bn (Jun 2024) and $4,200bn (Sep 2024); Morningstar has $3.0bn and $4.1bn.
   - Two of Hecla's SEC filings (filed in May and Aug 2024) report 626,290m and 629,716m shares, about
     1,000 times the true ~626m (a units error in the SEC data).
   - `_drop_glitches` uses the latest SEC filing as the reference. Yahoo's correct 626m was 0.001 times that
     reference, so it was dropped as a "glitch", and the wrong SEC count was used instead.
   - 9 month-ends are affected (Aug 2023 – Oct 2024); Hecla was held in 3 quarters it should not have been,
     pushing out Pan American (Jun 2024) and Alamos (Sep 2024).
4. **Early Yahoo market caps for both are overstated.** Share counts before the first known count are
   back-filled with that count (the disclosed look-ahead). Alamos's Yahoo cap differs from Morningstar's by
   more than 10% in 87 months (2009 – 2017, up to 2.8 times too large); Pan American's in 30 months (up to
   1.8 times). Both have 88 back-filled months. This tends to make Yahoo hold them *more* often: Alamos is held
   only by Yahoo in 26 quarters and Pan American in 22, partly because the acquired giants are missing and
   partly because of the inflated early caps (the two effects are not separated here).

## What this means for item #6
- The label "Yahoo cannot see them" is wrong for these two: Yahoo sees them; a Hecla data error displaced them.
- The Yahoo-vs-Morningstar gap mixes at least three things: missing acquired companies (survivorship), the
  back-filled share counts, and data errors such as Hecla's. It should be called a data-source comparison.
- The share-count check trusts SEC over Yahoo without checking SEC itself. Possible fixes (to decide):
  (a) reject an SEC count that jumps by more than, say, 2 times against the filings before and after it;
  (b) when Yahoo and SEC disagree by more than 2 times, keep the value closer to the company's own recent counts;
  (c) both. The back-filled early counts (finding 4) are item #7's look-ahead and are disclosed, not fixed.

## Effect on results (measured 2026-12-02, institutional fee)
| 2010 – Oct 2026 | CAGR | Benchmark | Alpha (t) | Sharpe |
|---|---|---|---|---|
| Morningstar (main data) | 4.96% | 4.38% | 0.64% (1.09) | 0.29 |
| Yahoo, as is | 5.79% | 4.40% | 1.41% (2.16) | 0.34 |
| Yahoo, Hecla's 9 bad months replaced by Morningstar's cap | 5.75% | 4.40% | 1.37% (2.10) | 0.34 |

- The Hecla error is worth about 0.04 pt a year: it changed 3 quarters' holdings, but the miner it displaced
  had similar returns.
- 186 of the Yahoo run's 680 holdings (27%) rest on back-filled share counts (before the company's first known count).
- On average 7.5 of the 10 holdings are the same in both runs.
- Both runs currently use the same risk-free rate (^IRX), so that is not part of the gap.

## Full Yahoo review (tracker item 11, 2026-12-02)
Yahoo and SEC answers were cached once so that each variant runs on identical inputs. Nothing in the code was
changed; the variants below were run from a scratch script.

**1. How reliable are the free market caps?** Yahoo market cap against Morningstar's, same company and month:

| Year | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018-24 | 2025-26 |
|---|---|---|---|---|---|---|---|---|---|---|
| Company-months off by more than 1.5x | 45% | 37% | 29% | 22% | 19% | 11% | 5% | 4% | 3-9% | under 1% |
| Yahoo holdings resting on such a cap (of 40 a year) | 12 | 5 | 5 | 7 | 5 | 2 | 0 | 0 | 0-2 | 0 |
| Yahoo holdings on back-filled share counts (of 40) | 28 | 28 | 25 | 24 | 24 | 22 | 21 | 5 | 0 | 0 |

- The errors sit mostly in smaller companies: among the 15 largest companies, Yahoo's cap is within 1.5x of
  Morningstar's in 95-100% of quarters. They matter because an inflated small company can enter the top 10 (e.g.
  Alamos 2.7x too large in 2009-11, from a back-filled share count; Hecla 1,000x in 2023-24).
- Yahoo's share-count history starts in 2010 for only 25 of the 69 companies in our list; 14 start in 2015 and 17
  in 2017. Before that, back-filled counts are the only option.
- Yahoo results also move slightly between downloads (alpha t-stat 2.16 in one run, 2.21 in another, same code),
  because Yahoo revises its history.

**2. Variants tried** (2010 - Oct 2026; Morningstar over the same months: CAGR 4.96%, alpha 0.6%, t 1.09):

| Variant | CAGR | Alpha (t) | Holdings shared with Morningstar | Hecla held 2023-24 |
|---|---|---|---|---|
| A. Current code (Yahoo checked against SEC; back-filled early counts) | 5.79% | 1.41% (2.16) | 7.5 of 10 | 3 quarters |
| B. Full point-in-time cross-check (proposed earlier) | 6.02% | 1.63% (2.34) | 7.0 | 0 |
| C. No back-fill (a company has no market cap until its first known count) | 7.26% | 2.81% (3.10) | 6.1 | 3 |
| D. B + C | 7.52% | 3.06% (3.25) | 5.6 | 0 |
| E. Targeted fix: reject an SEC count 10x or more from the latest earlier count; check Yahoo only against past information | 5.75% | 1.37% (2.10) | as A | 0 |

- **No back-fill (C, D) is not cleaner.** Without back-filled counts most companies cannot be ranked in 2010-16, so
  the Yahoo universe shrinks and the result drifts further from Morningstar (alpha 2.8-3.1%, 6 of 10 holdings shared).
- **The full point-in-time check (B, D) adds complexity and a new failure:** where a company's early Yahoo counts
  are wrong and the SEC files rarely, it can lock onto the wrong level (Barrick at 3-5% of its true size in D).
- **The targeted fix (E)** removes Hecla's units error and the look-ahead in the check, and changes the result by
  0.04 pt a year.

**3. A clean window exists.** From 2018 no Yahoo holding rests on a back-filled count. Over 2018 - Oct 2026:
Yahoo CAGR 8.7-8.8%, alpha 0.8-0.9% (t 1.0-1.1); Morningstar 8.14%, alpha 0.34% (t 0.42).

## Decisions and result (2026-12-02)
The group lead accepted all three recommendations:
1. **Share-count check: the targeted fix (E)** is now in `core._check_share_counts`, with tests for Hecla's units
   error and for the old look-ahead (early Yahoo counts are no longer judged against a later SEC filing).
2. **Back-filled early counts stay, disclosed**: the notebook prints the share of Yahoo holdings that rest on them.
3. **A clean-window comparison** was added to the notebook, starting at the first rebalance after the last one that
   held a back-filled count (read from the data: Jul 2017).

Notebook run of 2026-12-02 (fresh Yahoo download): 2010 - Oct 2026 Yahoo CAGR 5.7%, alpha 1.4% (t 2.15) against
Morningstar 5.0%, 0.6% (t 1.09); 27% of Yahoo holdings on back-filled counts, all before Jul 2017; from Jul 2017
Yahoo 8.5%, alpha 0.8% (t 1.02) against Morningstar 8.0%, 0.4% (t 0.50). Assumption #22 rewritten and final.

## What still differs in the clean window (Jul 2017 - Oct 2026)
Built up one Yahoo ingredient at a time on the Morningstar run (same months, same benchmark and T-bill rate):

| Step | CAGR | Alpha (t) | Step's effect |
|---|---|---|---|
| 1. Morningstar | 8.05% | 0.39% (0.50) | |
| 2. + only companies in our Yahoo list can be selected | 8.42% | 0.69% (0.88) | +0.37 pt |
| 3. + Yahoo market caps decide the ranking | 8.54% | 0.80% (1.02) | +0.12 pt |
| 4. + Yahoo returns (prices, FX, ETFs) = the Yahoo run | 8.52% | 0.79% (1.02) | -0.02 pt |

- **The universe is most of the gap (+0.37 pt a year).** Morningstar holds, in this window, companies the Yahoo list
  lacks: Newcrest (26 quarters), Kirkland Lake (14), Goldcorp (8), Randgold (7) and Yamana (1), all acquired since,
  plus Zijin Gold International (4 quarters from Dec 2025), a 2025 Hong Kong listing our static list does not include.
  Excluding the acquired companies raised the return here, the usual direction of survivorship bias: in the clean
  window this step is close to a survivorship estimate (about 0.4 pt a year), with one non-survivorship exception
  (Zijin Gold International: the static list cannot know later listings; see work-plan step 8).
- **Ranking adds +0.12 pt:** Yahoo and Morningstar market caps differ enough near the 10th place to swap a holding
  now and then; 8.4 of 10 holdings are shared at every step.
- **Returns are nearly identical:** same stock, same month, Yahoo minus Morningstar has a median absolute gap of
  0.31 pt (dividend timing, month-end FX) and a mean of -0.008 pt a month; GDX +0.007, IEF +0.001 pt a month.

## Later listings (2026-12-02)
Zijin Gold International (2259.HK, listed 30 Sep 2025) was added to our Yahoo list in the "all code dynamic" review.
The old rule back-filled its first share count (Oct 2025) to its listing month, so the Yahoo run bought it at the
Sep-2025 rebalance with a count from the future, and that one late back-fill moved the clean window to Jan 2026. New
rule (group lead, 2026-12-02): back-filling applies only to companies already trading when the replication starts;
a company that lists later becomes selectable once its first count is known, as in Morningstar. Result: Zijin first
held in Dec 2025 in both sources; clean window back to Jul 2017; Yahoo 2010-26 5.8%, alpha 1.4% (t 2.14); clean window
Yahoo 8.6% vs Morningstar 8.0%, of which about 0.4 pt is the universe (now only acquired companies).

## Data excerpt (Hecla Mining, HL)
| Month-end | Shares used (m) | Close ($) | Yahoo cap ($bn) | Morningstar cap ($bn) |
|---|---|---|---|---|
| Apr 2024 | 620.8 | 4.73 | 2.94 | 2.92 |
| May 2024 | 626,290.2 | 5.89 | 3,688.85 | 3.64 |
| Jun 2024 | 626,290.2 | 4.85 | 3,037.51 | 2.99 |
| Sep 2024 | 629,715.9 | 6.67 | 4,200.20 | 4.14 |
| Nov 2024 | 637.0 | 5.52 | 3.52 | 3.52 |

SEC filings used (m shares): 625.1 (filed Feb 2024), **626,290.2 (May 2024)**, **629,715.9 (Aug 2024)**,
637.0 (Nov 2024). Yahoo's own counts over the same months: 620.8 – 626.3.
