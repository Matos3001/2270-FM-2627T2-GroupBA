# Project state (handoff) — FM 2270 group assignment, gold-miner strategy

Last updated: 2026-11-27 (notebook polish + gold-tinted light mode in the app). Read this first. Model assumptions, agreed one by one: `ASSUMPTIONS.md` (#1-14 done, #15-23 next).

## Assignment (`2270_FM_group_assignment_v2.pdf`, kept outside the repo in the course folder)
Prospectus PDF (≤7 content pages incl. references and app evidence; group name + members; **later**) + Jupyter
notebook that runs top to bottom in a **fresh Google Colab** session, reproduces every number, data via API, start/end
dates explicit, no separate data files submitted. Optional Streamlit app (+2 marks): deployed URL + GitHub repo URL in
prospectus and notebook, both accessible to graders. Disclose all AI use (`AI_USE_LOG.md`). **The group formulates
its own strategy**; the brief says to *ask the instructors before using AI for strategy idea generation* → Claude
does not propose strategy ideas (draft Moodle question was given to the user; not yet asked). Moodle allowed a
private-key API or a GitHub-hosted file "as long as a TA can run your code on their Colab session".

## Files (repo root: `C:\Users\Joao Matos\Documents\fm-gold-miners`, git; copied from the old OneDrive `code/` folder on 2026-11-27)
| File | Role |
|---|---|
| `core.py` | Single source of truth (copied verbatim into the notebook): universe + Morningstar loader/cleaning, Yahoo loader, NumPy `backtest`, `benchmarks`/`mix_returns`, `param_study`/`above_median_both`, metrics, presentation constants (`SERIES`, `SEMANTIC`, `DIVERGING`, `SEQUENTIAL`, `MPL_RC`). |
| `build_notebook.py` | Generates `FM_backtest.ipynb` (core pasted verbatim; a test checks sync). Rebuild after every core change, then re-execute. |
| `app.py` | Streamlit app (redesigned, see below). Start **from the repo root** so `.streamlit/config.toml` (theme) applies. Light mode is a warm gold-tinted off-white (page #FAF5E4, cards #FFFCF2; `.streamlit/config.toml` + `PAGE_LIGHT` in app.py). Light/dark switching is live: HTML uses CSS `light-dark()`, charts are drawn light and recoloured by `chart_css()`. A Period bar (1Y-20Y / Since, plus an Ending month) windows the whole page except the parameter study; the 2000 run is sliced, not relaunched; trailing returns count back from the ending month. |
| `AGENTS.md` / `CLAUDE.md` | Rules for any AI coding agent working here (CLAUDE.md imports AGENTS.md). |
| `tests/test_core.py` | 58 tests (fast engine == verbatim reference engine, loader on fake exports, stale lines, T-bill row, OLS closed form, quarterly mixes, late series, series styles, ...). |
| `tests/test_notebook.py` | 4 presentation tests: code cells compile, every table goes through `table()`, and (if the notebook is executed) no errors/stderr, 6+ figures, headline numbers in Table 1. |
| `morningstar/morningstar_monthly_v2.csv` | **The data** (converted from `..._v2.xlsx` by `morningstar/convert_export.py`, identical). xlsx files git-ignored. |
| `morningstar/EXPORT_INSTRUCTIONS.md` | How the export was made (+ supplementary primary listings). |
| `morningstar/check_universe.py` | Old sanity script for the first export layout — **outdated** (rewrite or drop). |
| `requirements.txt` (pinned `~=`), `requirements-dev.txt`, `README.md`, `AI_USE_LOG.md`, `.gitignore`, `.streamlit/config.toml` | Repo files. |
| `design/` | Redesign proposal `REDESIGN.md` + `mockup.html`, and `momentum_ms_scratch.py` (scratch momentum test). |

Commands (PowerShell, from the repo root): `.venv\Scripts\python.exe -m pytest -q tests` · `.venv\Scripts\python.exe build_notebook.py`
· `.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 FM_backtest.ipynb`
(~2 min). Python 3.12 venv in `.venv` (git-ignored; rebuild with `python -m venv .venv` + both requirements files).
Git is installed per user (`%LOCALAPPDATA%\Programs\Git`, no admin rights on this PC); no GitHub CLI.

Fund name (proposed 2026-11-27, group to confirm): **NovaSBE Bullion & Bond** (was the working title "Gold Miners & Treasuries"). Used in the app's tab
title and masthead, the notebook title, README. Not renamed (manual, outside the code): the Streamlit URL goldminers.streamlit.app, the GitHub
repository 2270-FM-2627T2-GroupBA and the local folder `fm-gold-miners`.

## Strategy and data (all group decisions)
40% miners / 60% IEF · **10 largest by market cap**, **equal weight** · **quarterly** rebalancing · GDX-style universe
(gold + silver miners + royalty/streaming + developers) · **developed-market HQ only** (MSCI list incl. **Hong Kong**,
so Zijin Gold International is a candidate from Sep-2025; AngloGold developed from Sep-2023; Polyus written off
Feb-2022) · costs 5/15/1 bps (US / non-US / ETF) · **fees priced all-in: institutional 0.20% = 0.08% fund fee + IEF's 0.09% on the sleeve + ~0.03% trading** (group decision 2026-11-28; standard/retail ~0.30%/0.45% all-in = fund fees 0.18%/0.33% (standard set between the DIY benchmark cost, 0.25-0.29%, and 0.35%); was 0.15%/0.25%/0.40% fund fees) ·
**main data = Morningstar, Feb 2000 – Oct 2026** (`START="2000-02-01"`, `END="2026-10-31"`); Yahoo API-only replication
from 2010 (`YAHOO_START`) in notebook Section 11 and as an app data toggle. Benchmark 40% GDX / 60% IEF, **mixes rebalanced
quarterly like the strategy** (methodology fix; `BENCH_FREQ`). Others: GDX, Gold (GLD; LBMA before 2004), 60/40 and
40/60 ACWI/AGG, 100% IEF, Konwave Gold Equity (peer).
Design history (user, confirmed against the transcript by a review agent): 40%/N=10/equal/IEF chosen before any
backtest; royalty always in; silver added after checking GDX's universe (user still unsure about keeping it — if
dropped, give a design reason and disclose the study was visible); developed-HQ = the original "ex high-risk" intent,
formalised with MSCI (the variant was backtested on 2010+ before adoption); quarterly argued before testing,
confirmed by high monthly turnover (it backtested slightly worse on returns). These refinements were made while the
2010-26 backtest was available, but none was chosen on returns. **2000-2009 was not seen until the design was fixed
= cleanest out-of-sample test.** Wording in notebook Sections 10/11 updated accordingly (2026-11-27).

Parameter-study periods (restored 2026-11-27 to the original setup): **in-sample 2010-2017** (ranking;
`core.STUDY_IN_START`/`STUDY_SPLIT`), **out-of-sample 2018-2026** (`_out`) and **2000-2009** (`_pre`, Morningstar
only; NaN with Yahoo). Between the Morningstar switch and this fix, the split silently made in-sample 2000-2017.

## Headline numbers (Morningstar, institutional class 0.20% all-in; updated 2026-11-28)
| | Strategy | 40% GDX/60% IEF |
|---|---|---|
| CAGR | 8.4% | 6.9% |
| Mean return (×12) | 9.3% | 7.9% |
| Volatility | 16.1% | 15.9% |
| Sharpe | 0.46 | 0.38 |
| Alpha (t) | 1.4% (2.48) | – |
| Beta / Max DD | 1.00 / −33.5% | 1.00 / −38.0% |

Turnover 47%/yr two-way (~24% one-way), trading costs 0.03%/yr. 2000-2009: CAGR 14.4% vs 11.3%, Sharpe 0.73 vs 0.59,
alpha 2.5% (t 2.17). 2010-2026: 5.0% vs 4.4%, alpha 0.6% (t 1.10). (Figures below this point were measured at the earlier 0.15% fund fee; they move by under 0.1 pt.) Launched 2006: 6.2% vs 5.2% (t 1.83). Yahoo
2010+: 5.7% CAGR, alpha 1.3% (t 2.10) vs Morningstar 2010+ alpha 0.6% → survivorship bias ~0.7 pt/yr. Gold 9.9%,
GDX 8.2%, Konwave 9.0% (own window from Dec-2003). Parameter study (720 designs; in 2010-17, out 2018-26 and
2000-09): Spearman Sharpe in-vs-out −0.73, in-vs-pre +0.66, out-vs-pre −0.21 (t-stat: −0.59 / +0.64); ours ranks
149 / 518 / 48 on Sharpe and 127 / 514 / 17 on alpha t (in / 18-26 / 00-09); best full-sample t 3.10 < Bonferroni
bar 3.8; 72 (Sharpe) / 93 (t) designs above median in all three periods. Yahoo source: 2 periods only. Momentum (scratch, before fixes): 12-1 among largest 20
Sharpe 0.51 vs 0.45, edge mostly 2000-17; not adopted (user: "Not now"). Strategy vs 60/40 ACWI/AGG audited (no error): 8.3% vs 5.9% overall, but 14.3% vs 3.5% in 2000-09 and 4.9% vs 7.4% in 2010-26 — a gold-cycle exposure, present it as period-dependent.

## Data handling (Morningstar)
Wide export (static cols + "Monthly Return YYYY-MM USD" % + "Market Cap (in Mil) - Monthly YYYY-MM USD"); universe
built from the data (Industry Gold/Silver + `MS_OTHER_PRECIOUS` whitelist); our names mapped by SecId (`MS_TICKERS`),
secondary→primary listings merged (`MS_SAME`, primary first); cleaning `MS_EXCLUDE`, `MS_MCAP_LIMIT`, `MS_COUNTRY`;
**stale lines**: a company trades only in months with a real return (frozen 0% + unchanged cap = not trading); a held
miner with no return earns the T-bill. Stand-ins before ETFs: Vanguard funds (bonds), LBMA gold, MSCI ACWI NR (GR for
2000), self-built cap-weighted GDX. T-bill: an export index row if present (`MS_TBILL_PATTERN`), else Yahoo `^IRX`.
Private repo access: `REPO_RAW_URL` = raw.githubusercontent.com/Matos3001/2270-FM-2627T2-GroupBA/main + Colab secret `GITHUB_TOKEN` (fine-grained, read-only, this repo only); local file used when present.

## Done this session (2026-11-27)
Export loaded and cleaned (2 agent screens), supplementary export (v2) merged; Morningstar made the main source from
2000; 4 review agents (correctness, efficiency, design, compliance) → fixes applied: stale/acquired lines, quarterly
benchmark mixes, CAGR first ("Ann. return" key renamed "Mean return (ann.)"), late-series windows (Konwave),
closed-form OLS (statsmodels dropped), vectorised engine, CSV data (3 s load), on-demand app parameter study,
OOS/multiple-testing wording; alpha t-stat ranking + "above median in both" (notebook Section 10, app); visual redesign
(theme, series palette, plotly template, masthead + KPI tiles, sidebar groups + reset, period control + compare pills,
tabs Overview/Returns/Risk & drawdowns/Benchmarks & peers/Portfolio/Design research/Methodology, footer; notebook
figure style with numbered "Figure n." titles computed from results, Table 1). Progress report doc for the group:
https://claude.ai/artifact/UEPC8epW54ySYXzM5BTQPo (updated 2026-11-27: restored study periods, design history,
redesign done). Later the same day: live light/dark switching, parameter study restored to in 2010-17 / out 2018-26
and 2000-09, project copied out of OneDrive into this git repo.

## Group decisions recorded 2026-11-27 (user)
- Strategy stays as is: 40% miners, N=10, equal weight, silver kept (GDX holds silver miners). Changes only if
  colleagues raise design-based reasons. No AI strategy suggestions.
- When FTSE Gold Mines TR USD is added (pending export), it replaces GDX as the parameter study's stand-in when
  the peer fund (Konwave) is the chosen benchmark. It is NOT used as the pre-May-2006 GDX stand-in: the self-built index stays (user: "I like how it is now").
  FTSE Gold Mines rules: inclusion/removal by mined-gold revenue share and actual gold production, so pure
  silver miners and royalty companies are generally outside it (GDX holds both).
- HQs per user: Alacer and Centamin US, Tahoe and Gatos Canada (all developed markets, so no effect on the
  universe or results; `UNIVERSE` in core.py still lists Centamin UK, Alacer Canada, Gatos/Tahoe US).
- Notebook polishing later (possibly a Sonnet session); merging the new export later, when the user downloads it.

## Notebook structure (after the presentation polish, 2026-11-27; edit `build_notebook.py`, never the .ipynb)
Section numbers come from `ORDER` in `build_notebook.py` (headings and cross-references renumber automatically):
1 Setup · 2 Strategy and data code (+ figure/table helpers) · **3 Key results** (data load, backtest, Table 1, data note,
costs and fees) · 4 Portfolio (membership, **current holdings**, **concentration**) · 5 Cumulative performance ·
6 Performance measures · 7 **Returns by regime** (2000-09, 2010-17, 2018-26, full) · 8 Drawdowns, turnover, costs ·
9 Robustness · 10 Parameter study · 11 Data and checks (data table, 51-name coverage, stand-ins, cleaning, subperiods,
start dates, Yahoo replication) · 12 Interactive app. Helpers in the style cell: `table()`/`show()` (numbered "Table n.",
real minus sign, % 1 dp, ratios 2 dp, costs in bp), `finding()` (computed one-line result that opens each section),
`small()`, `minus()`, `cname()` (short company names), `REGIMES`. Findings are computed in code, so no result is
hard-coded in a markdown cell. 22 tables, 8 figures. Concentration/holdings/regime numbers are derived from the same
`res`/`metrics`, no new method. `ASSUMPTIONS.md` (an untracked file created outside this session) is meant as the source
of a future "Assumptions" table; it is not used by the notebook yet.

## NEXT (in order)
1. **User:** small Morningstar export — Polyus (London GDR or any line with USD returns; the Moscow line 0P0000VPDO is empty) and Polymetal (LSE line), both emerging-HQ so only the incl.-emerging variants are affected; FTSE Gold Mines TR USD (index; ID from Direct; use TBD: comparator and/or pre-2006 GDX stand-in), old AngloGold ADR `0P000000FX`, Franco-Nevada Mining Corp `0P0001I5SU`, TVX Gold
   `0P00009MDB`, Sons of Gwalia `0P00006WXF`, Normandy `0P0001I4N4`, Kinross NYSE `0P0000035H`, + a 3-month T-bill
   index; then merge (map in `MS_TICKERS`/`MS_SAME`), convert to CSV, re-run, update the report doc.
2. **Group decisions open:** keep the 40%/N=10 design or change (would make the out-of-sample periods in-sample;
   disclose); keep silver or not; parameter study's alpha benchmark: DONE, follows the sidebar (peer fund → GDX); confirm the design history with all members; ask Moodle
   about AI strategy ideas.
3. Verify HQs of Alacer, Centamin, Tahoe, Gatos against filings (user said later).
4. Repo: DONE — private GitHub repo https://github.com/Matos3001/2270-FM-2627T2-GroupBA (branch `main`, pushed
   2026-11-27; commits signed `Joao Matos <98672169+Matos3001@users.noreply.github.com>`, set for this repo only;
   Git Credential Manager holds the sign-in). `REPO_RAW_URL` and the notebook's REPO_URL set. Next: the user
   creates a read-only token for graders (Colab secret `GITHUB_TOKEN`), fresh Colab run with only the token,
   Streamlit Community Cloud: DEPLOYED 2026-11-27 at https://goldminers.streamlit.app/ (private repo → private app by default; invite graders by email; one private app
   per account; app sleeps after 12 h idle, wake before grading; the CSV is in the repo, so the app needs no token),
   fill notebook placeholders (`[group name]`, `[names]` in the title cell; APP_URL, REPO_URL in build_notebook.py).
4b. LATER (user): two repositories so graders can open the code without GitHub accounts: keep THIS repo
   private as the data repo (CSV is in its history, so it can never go public); create a NEW public code repo
   with fresh history and no data (`morningstar/*.csv` git-ignored there); point `REPO_RAW_URL` at the data
   repo; Streamlit Cloud deploys from the code repo with `GITHUB_TOKEN` as a Streamlit secret; graders get the
   token for Colab; the public notebook's outputs are derived data (user judged low risk).
5. Notebook presentation polish: DONE 2026-11-27 (see 'Notebook structure'; no numbers changed). Left: rewrite or drop
   `morningstar/check_universe.py`.
6. Prospectus (later): 7 pages; needs client, assets, rule, results with interpretation, costs, risks, data, AI box.

## Working preferences
Concise answers; the user decides strategy; Claude writes code (user declined Learn-by-Doing tasks); institutional
framing; never search outside the project folder; teammates keep their own AI-use logs (this repo's log is for the
coding part, done by the user with Claude); the Morningstar licence (paid business plan) allows AI-service access; propose, don't silently change strategy; use cheaper agents
(Sonnet) for checks when useful; prepare a handoff before compacts.
