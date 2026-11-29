# Project state — tracker and handoff (FM 2270 group assignment, gold-miner strategy)

Last updated: **2026-11-29**, before a context compact. **Read this first**, then `AGENTS.md` (rules) and
`ASSUMPTIONS.md` (the assumptions review in progress). Sections: 1 Where things live · 2 Current numbers ·
3 IN PROGRESS · 4 Pending actions (by owner) · 5 Decisions log · 6 Assignment · 7 Files and commands ·
8 Data handling · 9 Notebook structure · 10 Working rules and lessons.

## 1. Where things live
| What | Where | Status |
|---|---|---|
| Repo (local) | `C:\Users\Joao Matos\Documents\fm-gold-miners` | git, branch `main`, in sync with GitHub at commit `48c883e` |
| Repo (GitHub, PRIVATE) | https://github.com/Matos3001/2270-FM-2627T2-GroupBA | commits signed `Joao Matos <98672169+Matos3001@users.noreply.github.com>` (repo-local config); Git Credential Manager holds the sign-in |
| Streamlit app (private) | https://goldminers.streamlit.app/ | deployed 2026-11-27 from `main`; redeploys on push; graders must be invited by email; sleeps after 12 h idle |
| Colab | `FM_backtest.ipynb` uploaded to Colab + secret `GITHUB_TOKEN` | Test 1 (no token → clear message) and Test 2 (with token) both passed 2026-11-27 |
| Group progress report (Claude doc) | https://claude.ai/artifact/UEPC8epW54ySYXzM5BTQPo | **STALE**: still 0.15% fee, 8.3% CAGR, t 2.36; refresh after the assumptions review |
| Old folder (backup only) | `...\OneDrive - Harrington Cooper\...\Group Project\code` | not updated any more; user may archive it |
| Course brief | `2270_FM_group_assignment_v2.pdf`, in the OneDrive course folder | outside the repo |

Fund name (proposed, group to confirm): **NovaSBE Bullion & Bond** (app title, notebook title, README). Not renamed:
the Streamlit URL, the GitHub repo name and the local folder.

## 2. Current numbers (Morningstar data, institutional class 0.20% all-in; as of 2026-11-28)
| | Strategy | 40% GDX / 60% IEF |
|---|---|---|
| CAGR | 8.4% | 6.9% |
| Mean return (x12) | 9.3% | 7.9% |
| Volatility | 16.1% | 15.9% |
| Sharpe | 0.46 | 0.38 |
| Alpha (t-stat) | 1.4% (2.48) | – |
| Beta / max drawdown | 1.00 / −33.5% | 1.00 / −38.0% |

Share classes (all-in = fund fee + IEF's own fee on the 60% sleeve + trading costs): institutional 0.20% (fund fee
0.08%, alpha t 2.48), standard 0.30% (0.18%, t 2.31), retail 0.45% (0.33%, t 2.05).
By period: 2000-09 CAGR 14.4% vs 11.3% (alpha t 2.17); 2010-26 5.0% vs 4.4% (t 1.10). Turnover 47% a year two-way,
trading costs about 0.03% a year.
Secondary figures, measured at the earlier 0.15% fund fee (they move by under 0.1 pt): launched 2006: 6.2% vs 5.2%
(t 1.83); Yahoo 2010+: 5.7%, alpha 1.3% (t 2.10) vs Morningstar 2010+ alpha 0.6% → survivorship bias ~0.7 pt/yr;
gold 9.9%, GDX 8.2%, Konwave 9.0% (from Dec-2003). Strategy vs 60/40 ACWI/AGG (audited, no error): 8.3% vs 5.9%
overall, 14.3% vs 3.5% in 2000-09, 4.9% vs 7.4% in 2010-26 — a gold-cycle exposure, present as period-dependent.
Parameter study (720 designs; in-sample 2010-17, out-of-sample 2018-26 and 2000-09): Spearman Sharpe in-vs-out
−0.73, in-vs-pre +0.66; our design ranks 149 / 518 / 48 (Sharpe), 127 / 514 / 17 (alpha t); best full-sample t 3.10
< Bonferroni bar 3.8; 72 / 93 designs above median in all three periods. The study's alpha follows the app's
sidebar benchmark (peer fund → GDX; → FTSE Gold Mines once exported).

## 3. IN PROGRESS: assumptions review (`ASSUMPTIONS.md`)
Going through the model's 23 assumptions one by one with the user, measuring each effect before agreeing a wording.
Motivated by the professor's "good model" criteria (replicable data, quick to understand, no implicit
assumptions, not complex throughout).
- **Agreed (#1-14):** universe · developed HQ (AngloGold the only dated move; why it is the only one) · size and
  the **capacity rule** (hard close 0.2% of developed-miner market value ≈ $1.7bn today, soft close 70% of it) ·
  data cleaning · takeovers/gaps (month-by-month T-bill) · Russia write-off · known data gaps · timing · rebalancing
  dates (ours is the least favourable of the three quarterly schedules) · fully invested (liquidity from the bond
  sleeve) · returns/withholding tax (Irish domicile) · trading costs · **fees (all-in pricing)**.
- **Drafts not yet agreed:** #15 taxes on the fund; #16 benchmarks.
- **OPEN QUESTION waiting for the user:** how the real UCITS fund holds the 60% Treasury sleeve. A UCITS fund may put
  at most 20% in any single fund, so "hold the UCITS Treasury ETF" (current #14 wording) is **wrong** and must be
  rewritten. Proposed: hold 7-10y Treasuries directly (legal floor six issues; realistically 8-12 notes, rolled), keep
  IEF in the backtest on both sides as a conservative proxy, show "Treasuries held directly" only as a sensitivity.
  Details in the "Under discussion" section of `ASSUMPTIONS.md`.
- **Still to review:** #17 stand-ins and return types (use the return-type table: all series total-return; MSCI ACWI
  GR used for 2000 only; Vanguard intermediate Treasury fund ≠ 7-10y before Aug-2002; ICE 7-10y index in the export
  only from Mar-2016; Bloomberg US Agg index in the export from 2000, unused) · #18 risk-free (^IRX yield/12; no
  T-bill index in the export) · #19 annualisation · #20 OLS t-stat assumes independent errors · #21 default
  benchmark · #22 Yahoo replication (share-count back-fill, survivorship) · #23 Konwave peer.
- **After the review:** rewrite #14/#16 per the bond-sleeve decision; add the 5/10/40 footnote under #9-10; then the
  notebook additions (Section 4 below).

## 4. Pending actions
**User / group**
1. Morningstar small export, then tell Claude the file name (save in `morningstar/`): Polyus (London GDR or any line
   with USD returns; Moscow line 0P0000VPDO is empty), Polymetal (LSE line), FTSE Gold Mines TR USD (index; find in
   Direct), old AngloGold ADR `0P000000FX`, Franco-Nevada Mining Corp `0P0001I5SU`, TVX Gold `0P00009MDB`, Sons of
   Gwalia `0P00006WXF`, Normandy `0P0001I4N4`, Kinross NYSE `0P0000035H`, a 3-month US T-bill index, and optionally
   Bloomberg/Barclays US Treasury 7-10 Year TR (IEF's pre-2016 index, for a better pre-2002 stand-in).
2. Grader access: invite graders' emails to the Streamlit app (Sharing); decide repo access (collaborators, or the
   two-repo plan below); hand the read-only token over with the submission; revoke after grading.
3. Give Claude: group name, member names (notebook title placeholders), deadline (+ internal freeze a day earlier).
4. Group decisions open: confirm the design history with every member; keep silver (decided: kept, revisit only on
   design grounds); the bond-sleeve implementation (Section 3); fund name; institutional minimum ticket (about $10m
   mentioned); whether retail includes distribution commissions; ask Moodle whether AI may suggest strategy ideas.
5. Prospectus split (agreed approach): user + Claude produce a results pack and own "Strategy & data" and "Results &
   interpretation"; colleagues write client/positioning, costs and fees, risks, their AI statements, final editing.
6. Optional: give ChatGPT access to the private repo (GitHub connection) if it should review the work.

**Claude (when the user says go)**
1. Finish the assumptions review (#15-23) and the bond-sleeve rewrite.
2. Notebook additions (user: "don't forget"): (6) "Model at a glance" box, (7) an Assumptions table built from
   `ASSUMPTIONS.md`, (8) frame the robustness/data sections as checks around a simple core, with the free-API
   replication as the no-licence route.
3. Sonnet agent: verify the HQ history of the 65 companies that ever ranked in the all-markets top 20 against public
   filings (supports assumption #2). On standby until the user says go.
4. Refresh the group report doc (all numbers and decisions since 2026-11-27).
5. When the export arrives: merge (map in `MS_TICKERS`/`MS_SAME`), convert to CSV, re-run everything, rewrite
   assumption #7; if Sons of Gwalia enters the top 10 before its 2004 collapse, model its failure (final price or
   write-down); make FTSE Gold Mines the study's stand-in for the peer fund; use the T-bill index as risk-free.
6. Align `UNIVERSE` HQ labels in core.py with the user's (Alacer and Centamin US, Tahoe and Gatos Canada; no effect).
7. Rewrite or drop the outdated `morningstar/check_universe.py`.
8. Later (user): two repositories — keep THIS repo private as the data repo (the CSV is in its history); create a
   NEW public code repo with fresh history and no data; `REPO_RAW_URL` points at the data repo; Streamlit deploys
   from the code repo with `GITHUB_TOKEN` as a Streamlit secret.
9. Later: prospectus results pack (key tables and figures, headline numbers, one-page method summary).

## 5. Decisions log (user / group; newest first)
- 2026-11-28 **Fees priced all-in** (fund fee + bond ETF's own fee + trading): institutional 0.20% (headline),
  standard 0.30% (between the DIY benchmark cost 0.25-0.29% and 0.35%), retail 0.45%.
- 2026-11-28 Fund assumed **Irish-domiciled** (UCITS for standard/retail). Backtest keeps US-listed ETFs on both sides.
- 2026-11-28 **Capacity:** stated as fund terms (hard close 0.2% of developed-miner market value, soft close 70% of
  it); no exclusion screen in the model; liquidity described qualitatively (volume data too patchy).
- 2026-11-28 **HQ rule:** keep the AngloGold dated move (dropping it is a look-ahead: CAGR 7.9%, t 1.95); state why it
  is the only one; verify all 65 candidates later.
- 2026-11-28 Polyus and Polymetal added to the export list; no full re-export needed (coverage check found only
  these, both emerging-HQ).
- 2026-11-27 Parameter study's alpha follows the sidebar benchmark; peer fund → GDX, → FTSE Gold Mines once exported.
- 2026-11-27 FTSE Gold Mines: comparison series + peer stand-in in the study; NOT the pre-2006 GDX stand-in (self-built
  index stays).
- 2026-11-27 Strategy stays as is (40% miners, N=10, equal weight, developed HQ, quarterly, 60% IEF, silver kept).
  No AI strategy suggestions.
- 2026-11-27 Parameter study periods: in-sample 2010-17 (the original setup), out-of-sample 2018-26 and 2000-09.
- 2026-11-27 Design history (user): 40%/N=10/equal/IEF chosen before any backtest; royalty always in; silver added
  after checking GDX's holdings; developed-HQ = the original "no high-risk countries" intent (MSCI list incl. Hong
  Kong); quarterly argued before testing, confirmed by high monthly turnover. None chosen on returns. 2000-09 not
  seen until the design was fixed.
- 2026-11-27 App: whole-page Period bar (1Y-20Y / Since, plus an Ending month; the 2000 run is sliced); private app.
- 2026-11-27 Morningstar is the main data from Feb-2000; Yahoo API-only replication from 2010; benchmark mixes
  rebalanced quarterly like the strategy; Hong Kong HQ = developed.
- Licence: Morningstar via a paid business plan; data may be shared with ≤25 people and with AI services. Teammates
  keep their own AI-use logs; this repo's `AI_USE_LOG.md` covers the coding (user + Claude).

## 6. Assignment (summary)
Prospectus PDF (≤7 content pages incl. references and app evidence; group name + members) + a Jupyter notebook that
runs top to bottom in a **fresh Google Colab** session and reproduces every number (data via API, start/end dates
explicit, no separate data files submitted). Optional Streamlit app (+2 marks): deployed URL + GitHub repo URL in the
prospectus and notebook, both accessible to graders. Disclose all AI use. The group formulates its own strategy; the
brief says to ask the instructors before using AI for strategy ideas. Moodle allowed a private-key API or a
GitHub-hosted file "as long as a TA can run your code on their Colab session".

## 7. Files and commands
| File | Role |
|---|---|
| `core.py` | Single source of truth (pasted verbatim into the notebook): universe, Morningstar loader and cleaning tables, Yahoo loader, NumPy `backtest`, `benchmarks`/`mix_returns`, `param_study` (benchmark argument), metrics, fee classes (`FEE_CLASSES`, `MGMT_FEE`), presentation constants. |
| `build_notebook.py` | Generates `FM_backtest.ipynb`; edit this, never the .ipynb. After any core or builder change: build, execute, test. |
| `app.py` | Streamlit app; start from the repo root. Light/dark switch is live (CSS `light-dark()`; charts recoloured by `chart_css()`). |
| `ASSUMPTIONS.md` | Assumptions review (Section 3). |
| `AGENTS.md` / `CLAUDE.md` | Rules for any AI agent (CLAUDE.md imports AGENTS.md). |
| `tests/test_core.py`, `tests/test_notebook.py` | 62 tests: engine = reference engine, loader, fees (all-in arithmetic), study periods and benchmark, notebook headline numbers in Table 1 (8.4% / t 2.48 / −33.5%). |
| `morningstar/morningstar_monthly_v2.csv` | The data (xlsx git-ignored). |
| `AI_USE_LOG.md`, `README.md`, `requirements*.txt`, `.streamlit/config.toml`, `design/` | Repo files. |

Commands (from the repo root): `.venv\Scripts\python.exe -m pytest -q tests` · `.venv\Scripts\python.exe build_notebook.py` ·
`.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 FM_backtest.ipynb`
(~3 min). Then check the notebook has outputs (about 23 code cells with output, 8 figures, 0 errors). Git per user
at `%LOCALAPPDATA%\Programs\Git` (no admin rights); no GitHub CLI. Before pushing: `git fetch` and check for remote
commits (the Streamlit page once committed a `.devcontainer` folder).

## 8. Data handling (Morningstar)
Wide export (static columns + "Monthly Return YYYY-MM USD" + "Market Cap (in Mil) - Monthly YYYY-MM USD"); universe
from the data (Industry Gold/Silver + `MS_OTHER_PRECIOUS` whitelist); our names mapped by SecId (`MS_TICKERS`);
secondary lines merged into the primary (`MS_SAME`); cleaning `MS_EXCLUDE` (25), `MS_MCAP_LIMIT` (10), `MS_COUNTRY`
(4 companies); a company trades only in months with a real return; a held company with a missing month earns that
month's T-bill. Stand-ins before ETFs: Vanguard funds (bonds), LBMA gold, MSCI ACWI NR (GR for 2000), self-built
cap-weighted GDX. Risk-free: Yahoo `^IRX` (no T-bill index in the export yet). Colab reads the CSV from the private
repo via `REPO_RAW_URL` + the `GITHUB_TOKEN` secret; locally the file is read from disk.

## 9. Notebook structure (sections numbered from `ORDER` in `build_notebook.py`)
1 Setup · 2 Strategy and data code · 3 Key results (Table 1, data note, costs and fees) · 4 Portfolio (membership,
current holdings, concentration) · 5 Cumulative performance · 6 Performance measures · 7 Returns by regime ·
8 Drawdowns, turnover, costs · 9 Robustness · 10 Parameter study · 11 Data and checks (incl. Yahoo replication) ·
12 Interactive app. Helpers: `table()`/`show()` (numbered tables), `finding()` (computed one-line results). Placeholders
`[group name]`, `[names]` in the title cell.

## 10. Working rules and lessons (for the next session)
- Concise answers; the user decides strategy and fund terms; Claude writes code; institutional framing; never search
  outside the repo; ask before committing or pushing (the user usually says "commit and push").
- **Before calling something new, check the repo and the export** (e.g. the ICE 7-10y index was already in the export).
- **Measure before discussing:** run the effect of an assumption from the model first; never quote numbers from memory.
- When the user challenges a claim, re-derive it rather than defend it (e.g. "six issues", "IEF as a measure").
- Windows sometimes refuses a file write ("Invalid argument", a brief lock): retry, use the Edit tool; check
  `git diff` afterwards for unexpected changes.
- After rebuilding the notebook, always confirm it was executed (outputs present), not just built.
- Keep this file and `ASSUMPTIONS.md` current; update before any compact. Use Sonnet agents for checks when useful.
