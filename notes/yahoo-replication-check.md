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
