# Project state — tracker and handoff (FM 2270 group assignment, gold-miner strategy)

Last updated: **2026-12-04 (handoff before a compact)**. **Read this first**, then `AGENTS.md` (rules) and
`ASSUMPTIONS.md` (all 23 assumptions agreed, with sources).

**WHERE WE ARE (2026-12-04, evening):**
- **All work is committed and pushed** (the 2026-12-04 commit "Notebook text slips fixed; prospectus review").
  Untracked and never to be committed unless the user says: `NovaSBE_Bullion_Bond_Prospectus_v5.docx`, `_v6.docx`
  (the colleagues' drafts) and `2270_FM_group_assignment_v2.pdf` (the brief). Add files by name only.
- **Headline (institutional 0.20% all-in, full export):** CAGR 8.4% vs benchmark 6.7%, Sharpe 0.46 vs 0.36, alpha 1.7%
  (t 2.88), max drawdown -33.5% vs -37.9% (Section 2). 86 tests pass; notebook 30 code cells, 25 with output, 8 figures.
- **Done 2026-12-04:** prospectus v5/v6 reviewed against the brief and the notebook (Claude doc
  https://claude.ai/artifact/T2ZqgLsr8FD5XTW3KMtV2Y: tabs v7 draft, v6, Rebuild plan, Review, v5). Four notebook text
  slips fixed (no result changed): holdings Finding now "Newmont and Barrick Mining were held in every quarter"; growth
  Finding "invested at the end of Jan 2000"; #7 and #21 one-liners match their full text (2000-03 holdings, beta 0.99).
- **NEXT: the prospectus, rebuilt from scratch (call it v8) - PLAN IT WITH THE USER FIRST, no drafting until agreed.**
  The user rejected v7 (Claude's draft): it read like a factsheet. Agreed for v8 (user, 2026-12-04):
  - Start from the results the Colab notebook shows, and mention some things the app shows.
  - It is a prospectus, not a factsheet: no current-holdings table; describe the **investment policy** (what the fund
    may hold, eligibility, the two sleeves) to meet the brief's "state the underlying assets".
  - "Is this fund for you?" box dropped; use **"Profile of a typical investor"** (clientele, objectives, horizon, risk).
  - An **"Investment thesis and process"** section. The group's thesis (user): average out the risk of gold miners with
    Treasuries, and enjoy the returns of gold miners. Then the rule and rebalancing.
  - Interpretation of every measure **folded into the results text** (no separate interpretation section/table).
  - **Annualised average return = the whole-period return annualised (the CAGR)**, per the user; the notebook's
    "Mean return (ann.)" (mean monthly x 12 = 9.3%) is NOT how fund returns are reported. Open point for the plan:
    whether the notebook's tables should relabel CAGR as the annualised average return and how to treat the 9.3% column
    (the Sharpe ratio uses the arithmetic mean). Do not change the notebook until the user decides.
  - Share-class minimums ($10m institutional, $1m standard, $10,000 retail open to anyone) are fund terms only; they
    have no relevance to the tests and stay out of the notebook.
  - Clients: institutional investors and wealth managers (private banks, family offices). AI section: say what AI did,
    never what it did not do; the AI log is reviewed later (separately).
  - Writing in the deliverable: human, flowing prose; essentials only. Chat replies stay structured (memory note).
  - Brief limits: 7 content pages + optional cover, references and app evidence inside; brief PDF is in the repo root.
- **Then:** (1) group: each member confirms the design history (no Moodle question, user 2026-12-04); (2) AI log review;
  (3) at the very end, the grader-view cleanup: a new clean repository (deliverables only, fresh history, data in a
  data-only repo the token reads; app redeployed; `REPO_RAW_URL` and Colab/app links change) plus the submission
  steps (Section 3 step 9: group/member names in the notebook title, final fresh-Colab run, git tag, graders invited,
  token handed over and revoked after grading).
- **Rules learned:** push only when the user says, after the pre-push checks (remote not ahead, no xlsx or token,
  requirements unchanged); reboot the Streamlit app after any push that changes `core.py` (Section 10); no internal
  notes in files graders see; plan with the user before drafting deliverables.
- User to-do: delete the stray folder `C:\JOAOMA~1` (only `placeholder.txt`, created by Claude by mistake).

Sections: 1 Where things live · 2 Current numbers · 3 Assumptions review (done) and the WORK PLAN · 4 Pending actions
(by owner) · 5 Decisions log · 6 Assignment · 7 Files and commands · 8 Data handling · 9 Notebook structure ·
10 Working rules and lessons.

## 1. Where things live
| What | Where | Status |
|---|---|---|
| Repo (local) | `C:\Users\Joao Matos\Documents\fm-gold-miners` | git, branch `main`; pushed (GitHub `main` = `a65c1c1` on 2026-12-04) |
| ChatGPT-review sign-off page | https://claude.ai/artifact/XiXaSdGiCZczMo43qTPPFb | the user's tick and comment per item (db collection `responses`) |
| Repo (GitHub, PRIVATE) | https://github.com/Matos3001/2270-FM-2627T2-GroupBA | commits signed `Joao Matos <98672169+Matos3001@users.noreply.github.com>` (repo-local config); Git Credential Manager holds the sign-in |
| Streamlit app (private) | https://goldminers.streamlit.app/ | deployed 2026-11-27 from `main`; redeploys on push; graders must be invited by email; sleeps after 12 h idle |
| Colab | `FM_backtest.ipynb` uploaded to Colab + secret `GITHUB_TOKEN` | Test 1 (no token → clear message) and Test 2 (with token) both passed 2026-11-27 |
| Group progress report (Claude doc) | https://claude.ai/artifact/UEPC8epW54ySYXzM5BTQPo | **STALE**: still 0.15% fee, 8.3% CAGR, t 2.36; refresh in work-plan step 7 (headline now 8.4%, alpha 1.7%, t 2.88) |
| Old folder (backup only) | `...\OneDrive - Harrington Cooper\...\Group Project\code` | not updated any more; user may archive it |
| Course brief | `2270_FM_group_assignment_v2.pdf`, copied to the repo root 2026-12-04 (also in the OneDrive course folder) | untracked: never commit |
| Prospectus review (Claude doc) | https://claude.ai/artifact/T2ZqgLsr8FD5XTW3KMtV2Y | v5 text as suggestions + Review tab (fixes 1-21, status per fix); 2026-12-04 |

Fund name (decided 2026-12-03): **NovaSBE Bullion & Bond** (app title, notebook title, README). Not renamed:
the Streamlit URL, the GitHub repo name and the local folder.

## 2. Current numbers (Morningstar data, institutional class 0.20% all-in; as of 2026-12-03, full export)
| | Strategy | 40% GDX / 60% IEF |
|---|---|---|
| CAGR | 8.4% (8.37%) | 6.7% (6.69%) |
| Volatility | 16.1% | 16.0% |
| Sharpe | 0.46 | 0.36 |
| Alpha (t-stat) | **1.7% (2.88)** — was 1.5% (2.52) with the self-built GDX stand-in (see step 5, 2026-12-03) | – |
| Beta / max drawdown | 0.99 / −33.5% | 1.00 / −37.9% |

Share classes (all-in = fund fee + IEF's own fee on the 60% sleeve + trading costs): institutional 0.20% (fund fee
0.08%, alpha t 2.88), standard 0.30% (0.18%, t 2.71), retail 0.45% (0.33%, t 2.44).
By period: 2000-09 CAGR 14.4% vs 10.7% (alpha 3.2%, t 2.78); 2010-26 5.0% vs 4.4% (t 1.09). Turnover 47% a year
two-way, trading costs about 0.03% a year.
Launched Jun-2006 (GDX's first full month, user's choice): 6.0% vs 4.9% (t 1.92). Yahoo 2010+: CAGR 5.8%, alpha 1.4%
(t 2.09; live data drift) vs Morningstar 2010+ 5.0%, 0.6% (t 1.09): a **data-source comparison** (#22). Clean window from Jul-2017 (no
back-filled Yahoo holding): Yahoo 8.6% vs Morningstar 8.0%, of which **~0.4 pt is survivorship** (the Yahoo list lacks
only acquired companies); `notes/yahoo-replication-check.md`. Gold 9.9%, GDX 7.7% (full sample). **Konwave only over
the 276 months both exist (Nov-2003 – Oct-2026): Konwave 9.0% vs the strategy 6.6%**; like for like, our miner
selection at 100% made 9.1% (assumption #23). Strategy vs 60/40 ACWI/AGG (audited, no error; measured at the earlier
0.15% fee): 8.3% vs 5.9% overall, 14.3% vs 3.5% in 2000-09, 4.9% vs 7.4% in 2010-26 — a gold-cycle exposure, present
as period-dependent. Parameter study (720 designs; in-sample 2010-17, out-of-sample 2018-26 and 2000-09), **as in the
current notebook** (2026-12-03, full export): our design ranks 150 / 518 / 58 (Sharpe); best full-sample alpha
t 3.65 < Bonferroni bar 3.86 (exact t); 72 / 92 designs above median in all three periods (Sharpe / alpha t-stat). The
study's alpha follows the app's sidebar benchmark (peer fund → GDX, whose pre-2006 history is now FTSE Gold Mines).

## 3. DONE 2026-12-02: assumptions review (`ASSUMPTIONS.md`), all 23 agreed — work plan at the end of this section
Went through the model's 23 assumptions one by one with the user, measuring each effect before agreeing a wording.
Motivated by the professor's "good model" criteria (replicable data, quick to understand, no implicit
assumptions, not complex throughout).
- **Agreed (#1-14):** universe · developed HQ (AngloGold the only dated move; why it is the only one) · size and
  the **capacity rule** (hard close 0.2% of developed-miner market value ≈ $1.7bn today, soft close 70% of it) ·
  data cleaning · takeovers/gaps (month-by-month T-bill) · Russia write-off · known data gaps · timing · rebalancing
  dates (ours is the least favourable of the three quarterly schedules) · fully invested (liquidity from the bond
  sleeve) · returns/withholding tax (Irish domicile) · trading costs · **fees (all-in pricing)**.
- **Agreed 2026-12-01/02:** #14 rewritten (bond sleeve), #15 taxes on the fund, #16 benchmarks, #17, #18 (below).
- **Bond sleeve DECIDED (2026-12-01, user: option A):** the real UCITS fund holds 7-10y US Treasuries directly
  (8-12 notes, rolled; Art. 54: ≥6 issues, ≤30% each; prospectus must name the US government in a prominent
  statement). Backtest keeps IEF on both sides (conservative by 0.06-0.08%/yr); real fund fees can be ~0.07% higher
  at the same all-in prices (~0.15% institutional). #14 rewritten; 5/10/40 footnote added to #9-10. Irish rules
  confirmed 2026-12-02 (work plan step 1). **Work items:** ~~the "Treasuries held directly" sensitivity~~ (dropped
  2026-12-03, user: outside the work's scope; #14 states the effect as an estimate); notebook wording for #40.
- **#15, #16, #17 agreed (2026-12-02).** #17 measured each stand-in against its ETF: bond funds within 0.2 pt/yr,
  gold 0.0, ACWI −0.5 pt, **GDX stand-in +2.4 pt/yr above GDX (TE 9%)**. Work item: when the export arrives, test
  FTSE Gold Mines as the GDX stand-in against ours (overlap 2006-2026) and keep whichever tracks GDX more closely.
- **#18 agreed (2026-12-02):** main results use a Morningstar 3-month T-bill index (on the export list); Yahoo ^IRX
  until it arrives and always in the Yahoo replication. Work item: compare index vs ^IRX, report headline changes.
- **#19, #20 agreed (2026-12-02):** the simple measures are conservative (monthly returns autocorrelation −0.08;
  robust alpha t-stats 2.53-3.19 vs OLS 2.48), kept as headline; robust figures stated. Re-measure after the fixes.
- **#21 agreed (2026-12-02):** headline benchmark chosen by fit (R² 0.97, beta 1.00); alpha vs every other series
  stated; gold (9.9%) and Konwave (shared months, 9.0% vs 6.6%) compounded faster than the strategy.
- **#22 agreed, PROVISIONAL until the Yahoo review (2026-12-02):** Yahoo 2010+ CAGR 5.8%, alpha 1.4% (t 2.16) vs
  Morningstar 5.0%, 0.6% (t 1.09); a data-source comparison, not a survivorship estimate; 27% of Yahoo holdings on
  back-filled counts; Hecla error 0.04 pt/yr.
- **#23 agreed (2026-12-02):** Konwave is a comparison, not the headline benchmark; shared months only; like for
  like (our miner selection at 100%, an illustration) 9.1% vs Konwave 9.0% with less risk.

### Work plan after the review (proposed 2026-12-02; start only on the user's go; commit only when told)
1. ~~Source checks~~ **DONE 2026-12-02** (sources S1-S4 at the end of `ASSUMPTIONS.md`): Ireland 20% per fund,
   10%/40% issuer rule, up to 100% in "OECD Governments (investment grade)" with ≥6 issues ≤30% each, issuers named in
   the prospectus; treaty rates US/Canada 15%, UK/HK 0%, Australia 0% franked; Treasury interest exempt as
   portfolio interest (W-8BEN-E, FATCA-compliant). **US treaty eligibility (S5):** an Irish fund is a treaty
   resident, but gets 15% on US dividends only with a listed, regularly traded share class (ETF) or ≥50% Irish/US
   ownership; otherwise 30% (cost ≤ ~0.1%/yr, estimated). Canada for funds not confirmed.
2. **DONE 2026-12-02: ChatGPT-review fixes**, batches 1-6 (Section 4 item 10), #39 and #40 wording; only #34
   remains (needs the export's T-bill index; git tag at submission). The "Treasuries held directly" sensitivity (#14) was
   dropped 2026-12-03 (user: outside the work's scope; #14 now gives the effect as an estimate). Still to do with the
   export work: correct the stale bond-sleeve comment in `core.py` (above `FEE_CLASSES`; it still says the fund holds
   the UCITS Treasury ETF, while #14 says the bonds are held directly).
3. **DONE 2026-12-02: every `ASSUMPTIONS.md` figure re-measured** after the review fixes. Conclusions unchanged;
   one claim corrected: at the 0.2% hard close a 4% position reached **1.1%** of the smallest holding's cap once
   (Gabriel Resources, Mar-2002, after the delisting rule removed Homestake), not "never above ~1%"; the old
   "0.21%-0.60%" range could not be reproduced. Was: Re-measure every figure in `ASSUMPTIONS.md`, not only those marked "re-measure": several rows still quote the
   older 0.15%-fee run (8.3% CAGR, t 2.36) — #2 (7.9% vs 8.3%, t 1.95 vs 2.36), #4, #8, #9-10, #13, #14 — and all
   move with the fixes; also Section 2 of this file and the notebook's Table 1 test.
4. **DONE 2026-12-02: notebook additions** — "Model at a glance" table in the title cell; new Section 4 "Model
   assumptions" generated from the new "In short" column of `ASSUMPTIONS.md` (sync test); Sections 10-12 framed as
   checks around the core, the Yahoo replication as the no-licence route; data-table sample made dynamic.
5. **DONE 2026-12-03: full export merged** (`morningstar/morningstar_monthly_v3.csv` replaces v2; footer rows dropped
   by the loader). Versus v2: returns identical; 223 market caps revised (38 small miners; no holding changes); new
   share lines mapped to their companies (AngloGold old ADR, Kinross NYSE, Polyus and Polymetal DRs; no effect).
   Risk-free = the export's FTSE 3-month T-bill index (#18: Sharpe 0.462 → 0.458, alpha unchanged). Stand-ins (user:
   "Go, both stand-ins"): GDX before Jun-2006 = FTSE Gold Mines − 0.51% (#17 rule: tracks GDX at +0.26 pt/yr, TE 5.2%,
   vs +2.4 pt, 9.3% for the self-built index); IEF before Aug-2002 = Bloomberg US Treasury 7-10y − 0.15% (TE 0.21% vs
   2.16% for VFITX). **Headline moved: alpha 1.5% (t 2.52) → 1.7% (t 2.88), benchmark 6.9% → 6.7%** (the self-built
   index overstated the 2000-06 benchmark). Not obtainable: Normandy, Franco-Nevada Mining Corp, TVX (empty), Sons of
   Gwalia (no caps) → #7 rewritten; every `ASSUMPTIONS.md` figure re-measured. FTSE Gold Mines as a separate
   comparison series (2026-11-27 decision) not added: GDX's pre-2006 history is now that index (user: fine, 2026-12-03).
6. ~~Yahoo review~~ **DONE 2026-12-02** (item 11): #6/#7 fixed, #22 final.
7. Then: report doc refresh, prospectus results pack, Sonnet HQ check (on standby), two-repo plan.
8. **Review that all code is dynamic (user, 2026-12-02: "a good model won't be static").** Go through `core.py`,
   `build_notebook.py`, `app.py`, README and the docs for anything fixed by hand that should follow the data or the
   settings: dates and periods written as text (e.g. the peer fund's start, "2000-2026", the last data month),
   numbers quoted in prose instead of computed, lists that assume today's data (benchmark names, ETF launch dates,
   regime boundaries), thresholds tied to one design (40% / N = 10), and labels that break when the data source,
   end date or design change. Each finding: make it computed, or state why it is fixed (a design decision). Test
   with a later end date, the Yahoo source and a custom design. Found so far: #17 holdings listed at 0% miners
   (fixed in the engine 2026-12-02); the peer start "Dec-2003" (now read from the data).
   **DONE 2026-12-02 (user approved all):** period labels now computed (notebook code cells from START, the study
   settings and END; text cells from core.END at build time; app Methodology from core.START/END; core docstrings
   generic), re-tested with END = Dec-2025; Zijin Gold International (2259.HK, HKD) added to the Yahoo list (Yahoo
   has prices from Sep-2025 and share counts from Oct-2025; Morningstar results unchanged, label only). New rule
   (user approved): back-filling only for companies trading when the replication starts; later listings become
   selectable once their first count is known (`_fill_share_counts`). Clean window stays Jul-2017; #22 updated.
   **REVIEW** (scan + notebook run with END = Dec-2025 in a scratch copy + app on Yahoo and custom
   designs; all ran without errors). Findings:
   - *To make computed (they do not follow END):* (a) notebook labels "2018-2026"/"2018-26" (regimes table, study
     tables and findings, rank/Sharpe column names), "2010-2026" (split-table rows) and "2000-2026"; (b) notebook
     prose with those ranges (5 places); (c) app Methodology "Feb-2000 to Oct-2026"; (d) core docstrings "2018-2026".
   - *Limitation, decision for the user:* the Yahoo replication's universe is our static list, which cannot know
     later listings (Zijin Gold International, 2025, held by Morningstar from Dec-2025): add it to the list, or
     leave it and keep it disclosed (#22).
   - *Design decisions written as constants (keep, they are choices):* the study's in-sample 2010-17 and early
     out-of-sample 2000-09 periods and the regime boundaries tied to them; the design (40%, N = 10, equal weight,
     quarterly, IEF); the 720-design grid; dated data rules (AngloGold move, Russia write-off, cleaning tables);
     `END` itself (the brief asks for explicit dates).
   - *Already dynamic (checked):* headline and every computed finding, the Jun-2006 start, the Jul-2017 clean
     window, the peer start, fee labels, the app's study periods and its Yahoo mode.
9. **Before submission (added 2026-12-02):** **Grader-view cleanup (user, 2026-12-03: no internal notes visible to
   the professors; done LAST, after all other work; approach to decide then: a clean submission repo (recommended) or cleaning in
   place):** internal files (this tracker, `AGENTS.md`/`CLAUDE.md`,
   `notes/`, `design/`, `morningstar/EXPORT_INSTRUCTIONS.md`) and git history (commit messages) are visible to anyone
   with repo access, and the data token reads the whole repo it points at; grader-visible text still carries workflow
   notes (`ASSUMPTIONS.md` title "agreed … with the group lead" and its Status column; `core.py` "Group decision
   (2026-11-28)" and the stale bond-sleeve comment; README's list of agent files; `AI_USE_LOG.md` wording). ~~AI_USE_LOG rows for the assumptions review, review verification,
   Yahoo check, sign-off page and source checks~~ (logged: the "2026-11-29 to 2026-12-02" row; checked 2026-12-03); fill the
   notebook's `[group name]` / `[names]`; final fresh-Colab run (Tests 1 and 2 again) and app check after the last
   push; git tag of the submitted version (#34); graders invited to the app and repo; token revoked after grading.

## 4. Pending actions
**User / group**
1. ~~Morningstar Step 5 export~~ done 2026-12-03 (a full export; merged, Section 3 step 5).
2. Grader access: invite graders' emails to the Streamlit app (Sharing); decide repo access (collaborators, or the
   two-repo plan below); hand the read-only token over with the submission; revoke after grading.
3. Give Claude: group name, member names (notebook title placeholders), deadline (+ internal freeze a day earlier).
4. **Decided 2026-12-03 (user):** fund name NovaSBE Bullion & Bond (kept); institutional minimum $10m; retail
   0.45% all-in with no distributor commission (clean class); no listed (ETF) share class (#12 updated). Still open,
   for the group: confirm the design history with every member; ask Moodle whether AI may suggest strategy ideas.
   (Silver kept; bond sleeve decided 2026-12-01.) Tell colleagues: the prospectus must name the US government as an
   issuer above 35% in a prominent statement (UCITS Art. 54; `ASSUMPTIONS.md` note), the fund must be
   FATCA-compliant (#15), and with no listed class US dividends are withheld at 30% unless at least 50% of the fund
   is Irish- or US-owned (#12).
5. Decisions waiting on the user: #8 tick (explained; the fix is in since batch 1); the Hecla/SEC share-count fix (options in `notes/yahoo-replication-check.md`, decide
   in the Yahoo review).
6. Prospectus split (agreed approach): user + Claude produce a results pack and own "Strategy & data" and "Results &
   interpretation"; colleagues write client/positioning, costs and fees, risks, their AI statements, final editing.
7. Optional: give ChatGPT access to the private repo (GitHub connection) if it should review the work.

**Claude (when the user says go)** — the order is the work plan in Section 3; this list keeps the details.
1. ~~Finish the assumptions review~~ done 2026-12-02.
2. Notebook additions (user: "don't forget"): (6) "Model at a glance" box, (7) an Assumptions table built from
   `ASSUMPTIONS.md`, (8) frame the robustness/data sections as checks around a simple core, with the free-API
   replication as the no-licence route.
3. Sonnet agent: verify the HQ history of the 65 companies that ever ranked in the all-markets top 20 against public
   filings (supports assumption #2). On standby until the user says go.
4. Refresh the group report doc (all numbers and decisions since 2026-11-27).
5. ~~Merge the export~~ done 2026-12-03 (Section 3 step 5). Sons of Gwalia has no market caps, so it never enters
   the top 10 and needs no failure case.
6. Align `UNIVERSE` HQ labels in core.py with the user's (Alacer and Centamin US, Tahoe and Gatos Canada; no effect).
7. ~~Rewrite or drop `morningstar/check_universe.py`~~ deleted 2026-12-02.
8. Later (user): two repositories — keep THIS repo private as the data repo (the CSV is in its history); create a
   NEW public code repo with fresh history and no data; `REPO_RAW_URL` points at the data repo; Streamlit deploys
   from the code repo with `GITHUB_TOKEN` as a Streamlit secret.
9. ~~Prospectus results pack~~ not needed (user, 2026-12-03): colleagues take every prospectus number from the
   Colab notebook, so each one must be in it.
10. **ChatGPT review of `ee76951` (49 items)** — all verified by Claude (2026-11-30); the user signed off item by item
    in the sign-off page (claude.ai/artifact/XiXaSdGiCZczMo43qTPPFb, db collection `responses`; 45 ticked). **Every
    item gets fixed; nothing is "low priority"** (user). **No work until the assumptions review is finished** (user,
    2026-12-01). Then, batch by batch, tests after each, commit only when the user says:
    1. **DONE and committed 2026-12-02:** calculation fixes, headline unchanged (8.4%, 0.46,
       1.4% t 2.48, −33.5%); M/A alphas now 1.38% / 1.35%; Bonferroni bar 3.86. Was: #4 matched benchmark schedule in the M/A sensitivity; #8 drawdown and
       Calmar from the opening $1 (tile then matches the chart); #10 Konwave episodes; #11 exact t by window df;
       #12 "significance unavailable"; #13 equality test (no effect on any result); #14 exact-t Bonferroni (3.86);
       #31; #32; #33 exact-host token check; #47 every notebook cell executed.
    2. **DONE 2026-12-02:** #1 a month-end market cap is not used if the export's `Delisting Date` falls in that
       month (company-level, all lines dated; dates outside the data ignored; removes 35 month-end values, changes
       only Homestake Dec-2001); #2 GDX stand-in keeps month-end weights, a missing return earns T-bill; #29
       benchmark mixes: a component's data gap earns T-bill (before it starts: blank). Headline restated: alpha
       1.5% (t 2.52), benchmark 6.88%, strategy 8.378%.
    3. **DONE 2026-12-02:** app fixes #9 (peer fund on shared months), #15-24, #26-28, #45, and #48 in the app (peer
       start read from the data). #17 fixed in the engine (holdings = positive weights; the reference-engine test
       states this one deliberate difference) and in the app. Chart helpers `log_ticks`, `spread_labels` moved to
       core with tests.
    4. **DONE 2026-12-02: #25, #30, #46** (Yahoo replication now 5.8%, alpha 1.4%, t 2.21). **#6/#7 moved into the
       Yahoo review (item 11; user, 2026-12-02)**; #34 waits for the export. Data/Yahoo: **#6 checked 2026-12-01, see `notes/yahoo-replication-check.md`**: Pan American and Alamos are
       on Yahoo; each missed one quarter (Jun / Sep 2024) because Hecla's SEC share count is 1,000x too large in
       two 2024 filings and `_drop_glitches` trusts SEC over Yahoo (Hecla held 3 quarters wrongly). Fix to decide
       with the user (sanity-check SEC counts too); #7 disclose; #25 before the supplement
       merge; #30; #46; #34 once the export (T-bill index) arrives, git tag at submission.
    5. **DONE 2026-12-02:** #3, #5, #6 (wording), #35-37, #39, #40, #49 (#38 and #48 done earlier). Was: Wording/docs: #3 one sentence; #5 **run from June 2006** (GDX's first full month; 5.98% vs 4.93%), user's
       choice; #35 (last month is complete: Oct-2026 has 736 caps vs 738, same 812 returns; the 65 are microcaps <$0.05bn
       whose cap stopped being reported); #36-38; #39 after the assumptions review (#13 says no market impact);
       #40 after the bond-sleeve decision; #48; #49.
    6. **DONE 2026-12-02 except #42:** #41 container on Python 3.12, success message only if the install
       succeeds (not run in Codespaces); #43 `design/momentum_ms_scratch.py` deleted (a momentum test that crashed;
       kept in git history); #44 no change: `design/mockup.html` stays as the redesign reference, not a deliverable.
       #42 `morningstar/check_universe.py` deleted (user, 2026-12-02; the notebook's coverage table does its job).
       **All ChatGPT-review batches done** except the parts moved elsewhere: #6/#7 (Yahoo review, item 11) and #34
       (needs the export; git tag at submission). Was: Tools: #41 Python 3.12 image (user: yes); #42 `check_universe.py` keep/delete (user asked what it is); #43 delete
       the scratch script; #44; AI_USE_LOG row for the ChatGPT review.
    Not ticked yet: #8 (explained; awaiting the tick), #6 / #35 / #5 (answered as above).
11. **Yahoo review: DONE 2026-12-02** (`notes/yahoo-replication-check.md`). User accepted all three: targeted
    share-count check (`_check_share_counts`: SEC counts 10x off recent counts rejected; Yahoo checked against past
    information only) — fixes #6 and #7; back-filled early counts kept and disclosed (27% of Yahoo holdings, all
    before Jul-2017); clean-window comparison from Jul-2017 in the notebook. #22 rewritten, final. Was: **Before finishing: review the whole Yahoo (API-only) part** (user, 2026-12-01): loaders, share counts (SEC/Yahoo
    cross-check, the Hecla 1,000x case, back-filled early counts), the replication's results and the notebook's
    wording about it. Starting point: `notes/yahoo-replication-check.md` and review items #6, #7 (#30, #46 done).
    **Includes the #6/#7 fix** (moved here 2026-12-02): `_drop_glitches` trusts SEC blindly (Hecla 1,000x) and looks
    ahead (backward-filled SEC reference; centred median). Proposed design: a point-in-time cross-check — each
    month's count (either source) must be within 0.5-2x of the counts accepted over the previous 12 months; a genuine
    jump (merger) is accepted once both sources agree or it persists 3 months. Design it together with the
    back-filled early counts (27% of Yahoo holdings), then re-measure the replication and rewrite #22.

## 5. Decisions log (user / group; newest first)
- 2026-12-04 **Prospectus:** colleagues' v6 (`NovaSBE_Bullion_Bond_Prospectus_v6.docx`, untracked) = v5 + punctuation
  + new AI statement; reviewed in the Claude doc (Section 1). User: rebuild as v7 from an outline with a page budget,
  then reconcile with v6. Decided: primary clients = institutional investors and wealth managers (private banks,
  family offices); Section 1 = Key facts only (the brief asks for no executive summary); Standard class minimum $1m;
  retail class open to anyone, minimum $10,000; no Moodle question, and v7 drops v6's sentence on what AI did not
  do (user: say what was done, only what is essential). AI log reviewed later (fixes 1, 21). Writing style for v7
  (user): human, flowing sentences joined by the reasoning, not a run of short statements. Still for the group: the
  exact Moodle group name. Our side: put the fund terms (classes, minimums)
  in the notebook (review fix 20).
- 2026-12-03 **Fund terms:** name NovaSBE Bullion & Bond kept; institutional minimum $10m; retail class without
  distributor commission; no listed (ETF) share class (so US dividends: 15% only with ≥50% Irish/US ownership,
  otherwise 30%; at most ~0.1% a year, not modelled; #12).
- 2026-12-03 **Full export: closer stand-ins adopted** (user: "Go, both stand-ins"): FTSE Gold Mines for GDX before
  Jun-2006 (the #17 rule), Bloomberg US Treasury 7-10y for IEF before Aug-2002 (new); risk-free from the export's
  T-bill index. Headline alpha 1.5% (t 2.52) → 1.7% (t 2.88). Supersedes the 2026-11-27 entry that kept the
  self-built GDX index.
- 2026-12-03 **"Treasuries held directly" sensitivity (#14) dropped** (user: outside the work's scope). The fund
  structure stays an Irish UCITS holding the bonds directly (QIAIF not taken up: it would drop the standard and
  retail classes); #14 gives the IEF effect (about 0.06-0.08% a year, conservative) as an estimate from fees.
  **Push waits for the Morningstar export.**
- 2026-12-02 **Readability review: all 11 decisions accepted.** `core.py` shown in four notebook cells (Settings,
  Data, Strategy, Performance measures; the test joins them back to the file); setup and style cells folded in
  Colab; Yahoo cell split in three; plain names; lambdas and packed one-liners as plain steps; one new helper only
  (`_allowed_miners`, used by `backtest`); dead code removed after proof; `select_top_n` / `eligible_at` kept
  as the readable versions; constants above their use; arithmetic-risk items (G-52, D-11) skipped. Added: reading
  guide, glossary (Section 1.1), "Where each section's code lives" map. Output must stay byte-identical.
- 2026-12-02 **Capacity: hard close stays at 0.2%** of the developed-miner market value, after re-measurement showed
  a 4% position reached 1.1% of the smallest holding once (Mar-2002) and stayed below 1% otherwise.
- 2026-12-02 **Assumptions review finished** (all 23 agreed; sources checked). Risk-free for the main results = a
  Morningstar 3-month T-bill index (on the export list), Yahoo ^IRX only until then and in the Yahoo replication.
  **FTSE Gold Mines to be tested as the pre-2006 GDX stand-in** (supersedes the 2026-11-27 entry that kept the
  self-built index): keep whichever tracks GDX more closely. Later-start check runs from Jun-2006 (review #5).
  Headline benchmark chosen by fit; Konwave compared over shared months only.
- 2026-12-01 **Treasury sleeve held directly** in the real UCITS fund (8-12 US Treasury notes, 7-10y); IEF stays the
  backtest's stand-in on both sides; "held directly" shown as a sensitivity. ChatGPT review: every agreed item will be
  fixed, after the assumptions review; the whole Yahoo part reviewed before finishing.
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
| `core.py` | Single source of truth (pasted verbatim into the notebook as four consecutive cells, cut at its section banners): universe, Morningstar loader and cleaning tables, Yahoo loader, NumPy `backtest`, `benchmarks`/`mix_returns`, `param_study` (benchmark argument), metrics, fee classes (`FEE_CLASSES`, `MGMT_FEE`), presentation constants. |
| `build_notebook.py` | Generates `FM_backtest.ipynb`; edit this, never the .ipynb. After any core or builder change: build, execute, test. |
| `app.py` | Streamlit app; start from the repo root. Light/dark switch is live (CSS `light-dark()`; charts recoloured by `chart_css()`). |
| `ASSUMPTIONS.md` | Assumptions review (Section 3). |
| `AGENTS.md` / `CLAUDE.md` | Rules for any AI agent (CLAUDE.md imports AGENTS.md). |
| `tests/test_core.py`, `tests/test_notebook.py` | 86 tests (2026-12-03; the notebook test fails unless every cell ran once, in order; one checks the reading guide is present): engine = reference engine, loader, fees (all-in arithmetic), study periods and benchmark, notebook headline numbers in Table 1 (8.4% / 1.7% (t 2.88) / −33.5%). |
| `morningstar/morningstar_monthly_v3.csv` | The data: full export of 2026-12-03 (the .xlsx is git-ignored, as is every .xlsx). |
| `AI_USE_LOG.md`, `README.md`, `requirements*.txt`, `.streamlit/config.toml`, `design/` | Repo files. |

Commands (from the repo root): `.venv\Scripts\python.exe -m pytest -q tests` · `.venv\Scripts\python.exe build_notebook.py` ·
`.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 FM_backtest.ipynb`
(~3 min). Then check the notebook has outputs (25 of 30 code cells with output, 8 figures, 0 errors). Git per user
at `%LOCALAPPDATA%\Programs\Git` (no admin rights); no GitHub CLI. Before pushing: `git fetch` and check for remote
commits (the Streamlit page once committed a `.devcontainer` folder).

## 8. Data handling (Morningstar)
Wide export (static columns + "Monthly Return YYYY-MM USD" + "Market Cap (in Mil) - Monthly YYYY-MM USD"); universe
from the data (Industry Gold/Silver + `MS_OTHER_PRECIOUS` whitelist); our names mapped by SecId (`MS_TICKERS`);
secondary lines merged into the primary (`MS_SAME`); cleaning `MS_EXCLUDE` (25), `MS_MCAP_LIMIT` (10), `MS_COUNTRY`
(4 companies); a company trades only in months with a real return; a held company with a missing month earns that
month's T-bill. Stand-ins before ETFs: Vanguard funds (bonds), Bloomberg US Treasury 7-10y (IEF), LBMA gold, MSCI
ACWI NR (GR for 2000), FTSE Gold Mines (GDX); fallbacks if an export lacks them: VFITX and a self-built cap-weighted
miner index. Risk-free: the export's FTSE 3-month T-bill index (Yahoo `^IRX` only in the Yahoo replication). The
loader drops Morningstar's summary footer (rows without a SecId). Colab reads the CSV from the private
repo via `REPO_RAW_URL` + the `GITHUB_TOKEN` secret; locally the file is read from disk.

## 9. Notebook structure (sections numbered from `ORDER` in `build_notebook.py`)
Title cell with a "Model at a glance" table and a reading guide · 1 Setup (cell folded in Colab; 1.1 Glossary) ·
2 Strategy and data code (`core.py` in four cells 2.1-2.4, each with an intro, then the "Where each section's code
lives" map; the style cell after it is folded in Colab) · 3 Key results (Table 1, data
note, costs and fees) · 4 Model assumptions (one line each, generated from the "In short" column of
`ASSUMPTIONS.md`; a test keeps them equal) · 5 Portfolio (membership, current holdings, concentration) ·
6 Cumulative performance · 7 Performance measures · 8 Returns by regime · 9 Drawdowns, turnover, costs ·
10 Robustness · 11 Parameter study · 12 Data and checks (incl. Yahoo replication) · 13 Interactive app.
Sections 10-12 are framed as checks around the simple core (added 2026-12-02). Helpers: `table()`/`show()` (numbered tables), `finding()` (computed one-line results). Placeholders
`[group name]`, `[names]` in the title cell.

## 10. Working rules and lessons (for the next session)
- Concise answers; the user decides strategy and fund terms; Claude writes code; institutional framing; never search
  outside the repo; ask before committing or pushing (the user usually says "commit and push").
- **After a push that changes `core.py`, reboot the Streamlit app** (Manage app → ⋮ → Reboot): the running process
  keeps the old `core` module in memory (2026-12-03: AttributeError on `core.log_ticks` until rebooted).
- **Before calling something new, check the repo and the export** (e.g. the ICE 7-10y index was already in the export).
- **Measure before discussing:** run the effect of an assumption from the model first; never quote numbers from memory.
- When the user challenges a claim, re-derive it rather than defend it (e.g. "six issues", "IEF as a measure").
- Windows sometimes refuses a file write ("Invalid argument", a brief lock): retry, use the Edit tool; check
  `git diff` afterwards for unexpected changes.
- After rebuilding the notebook, always confirm it was executed (outputs present), not just built.
- Keep this file and `ASSUMPTIONS.md` current; update before any compact. Use Sonnet agents for checks when useful.
