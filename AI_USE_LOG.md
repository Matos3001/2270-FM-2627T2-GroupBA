# Generative-AI use

This log covers all generative-AI use by our group (Moodle group BA) in the 2270 Financial Modeling assignment: the code, the backtest notebook, the Streamlit app and the prospectus. The group members are Gonçalo Lopes Vieira (80036), João Miguel Matos (78048), Joana Trindade (78091), Mariana Silva (78419) and Philippa Sauer (84984).

The tools were Claude Code (Anthropic), using Claude Opus and Claude Sonnet agents, for the code, data checks, reviews and the prospectus; and ChatGPT (OpenAI) for one independent code review. The group designed the strategy and took every design decision. The AI wrote and reviewed code, ran checks and helped with the prospectus text.

Entries are grouped by period, newest first. Each one says what the tool was used for and how the output was checked.

---

## The prospectus (up to 4 December 2026)

**Tool:** Claude (Anthropic).

**Use:** Claude helped interpret the assignment brief, proposed the structure of the prospectus, checked the drafts against the brief and the notebook, and edited the wording. The strategy and the fund design are the group's own.

**Checked:** Every number in the prospectus draft was compared with the notebook's outputs (see 4 December below).

---

## 4 December 2026

**Prospectus layout and repository tidy-up.** Claude Code applied the formatting of the group's earlier prospectus draft to the new draft, inserted the notebook's figures, and tidied the repository for readers outside the group (README rewritten, working notes removed from the repository). Checked: the pages were rendered and inspected, every number in the draft was compared with the notebook's outputs, and the tests pass.

**This log.** Claude Code (Claude Sonnet) rewrote the log so that it covers the whole group and the prospectus, and so that a reader outside the project can follow it. It was checked by comparing the old and the new version entry by entry, for any use or any check that had been dropped.

**Prospectus review.** Claude Code, with Claude Sonnet and Claude Opus agents, reviewed the prospectus draft against the brief and the notebook. The review found four slips in the notebook's own text, and they are now corrected:
- The holdings finding named Newmont and Agnico Eagle, where its table shows Newmont and Barrick in every quarter. It listed the names in order of first entry, not by how often they were held.
- The growth finding said "invested in Jan 2000". It now says the end of January 2000.
- The one-line summaries of two assumptions now match their full text (the 2000-03 holdings and the beta of 0.99).

Checked: One agent compared every number in the prospectus draft with the notebook's outputs and found the slips. After the fixes the notebook was rebuilt and run. Only those four sentences changed, every other output was identical, and there were no errors. The tests pass.

---

## 3 December 2026

**Morningstar export merged.** Claude Code merged a new Morningstar export at the group's request.
- The new share lines were tied to their companies.
- The export's 3-month T-bill index became the risk-free rate.
- At the group's decision, the FTSE Gold Mines and Bloomberg US Treasury 7-10 Year indices replaced the earlier stand-ins for GDX and IEF before those ETFs existed, because they track the ETFs more closely.
- Every figure in `ASSUMPTIONS.md` was re-measured.
- Headline alpha moved from 1.5% (t 2.52) to 1.7% (t 2.88) and the benchmark CAGR from 6.9% to 6.7%, because the old GDX stand-in overstated the 2000-06 benchmark.

Checked: The new file was compared cell by cell with the old one. Returns were identical, and 223 market-cap revisions changed no holding. Each step was measured on its own. The T-bill index moved only the Sharpe ratio (0.462 to 0.458). The stand-ins were compared with the real ETFs where both exist. Two new tests were added. The notebook ran without errors, and the app showed the same headline.

**Earlier version of this log.** Claude Code, with two Claude Sonnet agents, rewrote the log for readers outside the group: the same uses, merged by period, with internal wording removed. Two assumption texts were updated after group decisions: the fee effect of holding the Treasuries directly is now stated as an estimate, and the US dividend tax consequence of having no listed share class is now stated.

Checked: One agent drafted the log and a second compared it row by row with the original, looking for dropped uses, dropped caveats and inaccuracies. Claude corrected the draft, and it was shown to the group before it replaced the original. The tests pass, and the notebook text was unaffected.

---

## 2 December 2026

**Readability review of the notebook code.** Claude Code, with Claude Opus coordinating and Claude Sonnet agents, reviewed the notebook code so that someone with no technical background can follow it. The results stayed the same.
- Eight Sonnet agents reviewed `core.py` and the notebook builder, and the group accepted all the decisions put to it.
- The code was split into four notebook cells, written in plain steps with plain names and comments, and code proven to be unused was removed.
- One agent wrote a reading guide, a glossary and a code map.

Checked: Network answers were recorded once and replayed. After each part, the rebuilt notebook was compared with the recorded run, and all 113 code outputs were identical. The app gave identical values with the old and the new code. Opus read every agent's changes against the code and corrected some inaccurate comments. The tests passed. The live notebook has no errors and differs only in the Yahoo chart, which uses live data.

**Two reviews at the group's request.** Claude Code ran both.
- First, a check that nothing depends on values fixed by hand. The notebook was run with a different end date in a scratch copy, and the period labels and dates in the notebook and the app now follow the settings. Zijin Gold International was added to the Yahoo replication. This showed that back-filled share counts were also being applied to new listings, so, with the group's approval, back-filling now covers only companies already trading at the start.
- Second, a review of the Yahoo replication. The share-count check was replaced by a targeted one, which fixed a units error (Hecla) and a look-ahead problem. A comparison from July 2017 was added.

Checked: Share-count options were measured on identical inputs before the group decided, and the new-listing rule was measured before it was adopted. New tests cover the Hecla units error, early share counts and the new-listing rule. The notebook was re-run with a different end date, with no stale 2026 labels. It was then rebuilt and run with a fresh Yahoo download, and the app was run on the Yahoo source. The Morningstar headline was unchanged. The full test suite and an app run also passed.

**Additions requested by the group.** Claude Code added a "Model at a glance" table and a "Model assumptions" section to the notebook, generated from one-line summaries of `ASSUMPTIONS.md` that Claude wrote. Separately, every figure in `ASSUMPTIONS.md` was re-measured on the corrected code. These covered AngloGold dating, capacity, cleaning, takeovers, timing, rebalancing schedules, tripled costs, benchmarks, the Yahoo replication and the peer fund. All numbers stayed the same.

Checked: A test fails if the notebook's assumptions table differs from `ASSUMPTIONS.md`. Each summary was checked against its full row. One script recomputed all figures with the method used when each was first stated. Two figures that moved more than the fixes explain were traced to their cause. An old capacity range could not be reproduced and was replaced by a new measurement. The remaining text was scanned for stale numbers. The notebook was rebuilt and run, and the tests pass.

---

## 29 November to 2 December 2026

**Independent code review.** Claude Code and ChatGPT (OpenAI). ChatGPT reviewed the code and made 49 findings. Claude checked each one, the group agreed them, and Claude fixed them, apart from one kept as it is by decision and one that waited for a later data export.
- Calculation fixes: drawdown and Calmar from the opening value, exact Student-t cut-offs, and sensitivities compared with a benchmark rebalanced on the same schedule.
- Data fixes: repeated export lines merged, the Yahoo end date included, share counts restated for splits, and the GitHub token sent only to GitHub's own addresses.
- Three agreed rules changed the headline: a company is not bought after its delisting month, the pre-2006 GDX stand-in treats missing returns like the strategy, and benchmark mixes treat a component's data gaps the same way. Alpha moved from 1.4% (t 2.48) to 1.5% (t 2.52), benchmark CAGR from 6.89% to 6.88%, and strategy CAGR from 8.37% to 8.38%.
- App fixes, one engine change (the holdings list shows only positive weights), wording corrections, and the deletion of two obsolete scripts followed.

Checked: Each finding was rerun or checked in the code. Three were tested only in part and one was left unaudited. Calculation changes were measured alone and together. The reach of the delisting rule was measured on the whole export (35 month-end values, one selection changed). Wording was checked against the agreed assumptions and the measured figures, and the repository was searched for references to the deleted scripts. New tests were added for the fixes, and the notebook test now fails unless every cell ran once, top to bottom. The notebook was rebuilt and run, including with a live Yahoo download. The app was run in eight scenarios and in the browser at phone width. One container configuration change was checked for validity.

---

## 28 November to 2 December 2026

**Review of the model assumptions.** Claude Code, with web-fetch and Claude Sonnet agents, went through the model assumptions one by one with the group and measured the effect of each. The topics were HQ dating, the capacity rule, data cleaning, takeovers, timing, rebalancing, cash, taxes, costs, fees, benchmarks, stand-ins and the peer fund. At the group's request, share classes are priced all-in (institutional 0.20%, standard 0.30%, retail 0.45%). This moved CAGR from 8.3% to 8.4% and the alpha t-stat from 2.36 to 2.48. Regulatory and tax facts were checked against sources, and the data export instructions were updated. The changes were to documents, apart from the fee change.

Checked: Every sensitivity was re-run from the model on the committed data. The fee-class test checks the all-in arithmetic. The notebook was re-run without errors and the app wording was checked. Legal and tax statements cite their sources in `ASSUMPTIONS.md`, and points that could not be confirmed are marked as such.

---

## 27 November 2026

**Look and feel of the app.** Claude Code (Claude Sonnet for several small changes), with Claude Opus review and design agents, worked on the app's look at the group's request. The calculations stayed the same.
- A visual redesign: theme, colour-blind-checked palette, masthead, result tiles, grouped sidebar and reorganised tabs. Then alignment with a redesign mockup, then live light and dark mode.
- The notebook's figures got the same style, numbered.
- Smaller changes: a warm gold-tinted light mode, a pickaxe tab icon, and the proposed fund name "NovaSBE Bullion & Bond" in place of the working title (first misspelt "NoSBE").
- An agent checked the layout plan against the Streamlit source.

Checked: Unit tests, including one that every series has a fixed style, and automated app runs with no errors. The notebook figures were inspected. The app was checked in the browser in light and dark mode and at phone width, and computed colours were read back. The repository was searched for old names. The notebook was rebuilt and re-run with unchanged headline numbers, and the KPI tiles matched the notebook.

**Presentation of the notebook.** Claude Code improved the notebook's presentation at the group's request, with every number, method and design unchanged. It gained a Key results table, a computed one-line finding opening each section, numbered and consistently formatted tables, shorter text, and new tables for current holdings, concentration and returns by period. Output was made quieter and the figures improved. The notebook is generated, so the edits were made in `build_notebook.py`.

Checked: After each step the notebook was rebuilt and run from scratch with no errors or warnings. Headline numbers were unchanged (CAGR 8.3% vs 6.9%, Sharpe 0.46 vs 0.38, alpha 1.4% with t 2.36). The new period table reproduced earlier 2000-09 figures. Old and new outputs were compared as images. The tests pass, including four new ones.

**App features.** Claude Code, with a Claude Sonnet audit agent, added features at the group's request.
- The parameter study's alpha and t-stat now use the benchmark chosen in the sidebar, and GDX stands in when the peer fund is chosen.
- A Period bar and an Ending month apply to the whole page except the parameter study.
- The study gained an alpha t-stat and a view of designs ranked in the better half both in and out of sample.
- The agent audited the 60/40 ACWI/AGG comparison and found no error.

Checked: New unit tests cover the benchmark change (with a direct calculation) and the study's new columns. The Period bar was checked by automated app runs and in the browser. The app was run with several benchmarks and windows, and the app table matched a separate scratch computation. The audit rebuilt the 60/40 independently (5.92%, identical) and compared inputs with published index returns. Notebook numbers were unchanged.

**Independent reviews.** Claude Code, with four review agents (Claude Opus and Sonnet) and a design agent, reviewed correctness, efficiency, presentation and assignment compliance. The group agreed these fixes:
- Acquired or delisted companies are no longer selectable after their last real return, and a held one earns the T-bill rate.
- Benchmark mixes rebalance quarterly like the strategy, and compound return is reported first.
- A faster engine was built.

Separately, an agent reconstructed from the project history how the in- and out-of-sample periods were defined. At the group's request, the parameter study returned to its original setup: ranked on 2010-2017, checked on 2018-2026 and on 2000-2009.

Checked: New tests covered the regression, the quarterly mix, delisted holdings and the period windows. The reviewer verified the engine speed-ups as identical to 1e-14. CSV and XLSX data gave identical results. The notebook and app were re-run. Headline numbers were unchanged by the period restoration (CAGR 8.3%, alpha 1.4%, t 2.36).

**Project set-up.** Claude Code, with a Claude Sonnet research agent, set up the project.
- The notebook now reads its data from the private GitHub repository using a read-only token from the environment.
- scipy was added to the requirements, because the app would have failed on Streamlit Cloud without it.
- The project moved out of OneDrive into a local git repository, with ignore rules for licensed data and secrets and with rules for any AI agent.
- The agent read the official rules for private apps on Streamlit Community Cloud.

Checked: A fresh Colab session was simulated. Without a token the notebook stops with a clear message. The app's Design research tab was checked. In a fresh environment the notebook re-ran with no errors, and the tests passed in the new location with the same package versions. The staged file list was checked: no licensed files, environment or secrets.

---

## 26 to 27 November 2026

**The Morningstar data mode.** Claude Code, with two Claude Sonnet helper agents, built it.
- A loader for the Morningstar Direct export, a universe built from the data, cleaning tables (duplicate share lines, non-gold businesses, market-cap errors), and merging of secondary with primary listings.
- Security IDs were looked up through Morningstar's connector, and the two agents screened the export for secondary share lines and for duplicates and non-gold companies.
- The app gained a data-source switch. Morningstar became the main data from 2000, with the Yahoo API-only replication kept.
- A split-adjustment bug (Polyus 10 times too large) was found and fixed.
- The main data source, the 2000 start, Hong Kong as developed, and keeping Yahoo were group decisions.

Checked: A round-trip test (Yahoo data written in Morningstar format reproduces identical returns and holdings) and unit tests, including a fake-export loader test. Every flagged company was reviewed. Spot checks covered Newmont, Goldcorp, Yamana and Polyus. Entrants to the developed top 15 were reviewed for every quarter. The app matched the notebook for both sources.

---

## 26 November 2026

**Group decisions implemented.** Claude Code, with Claude Opus and Sonnet helper agents, implemented the decisions: the GDX-style universe (gold and silver), the developed-market HQ filter, the bond-ETF mix, ACWI and AGG benchmarks, the 0.75% management fee (later replaced by the all-in share-class pricing of 28 November to 2 December), the sample extended to October 2026, the Konwave peer fund, and the app tabs. It also built:
- a faster NumPy engine;
- a 720-combination parameter study with an in- and out-of-sample split (the group chose the parameter grid);
- index stand-ins for the years before the ETFs;
- fee share classes;
- a comparison script for the Morningstar screen (later deleted);
- app controls: chart start date, series picker and parameter tab.

Konwave's country exposure was researched from its factsheets.

Checked: The fast engine was compared with a verbatim copy of the old one on 20 cases, with zero difference on real data. Konwave's monthly returns were reconciled with Morningstar calendar-year returns for 2015-2024. New market caps were checked against Yahoo. The app matched the notebook and the tests passed. The notebook ran cleanly.

**First coding help.** Claude Code wrote the data download (yfinance, SEC EDGAR), the share-count cleaning and split adjustment, the backtest engine, the performance measures, the notebook generator, the Streamlit app and the tests. The group had chosen the strategy beforehand: 40% in the 10 largest gold miners outside Asia, equal weight, 60% IEF, monthly. The group later changed the filter to developed-market HQ and the rebalance to quarterly (see the entries from 26 November on).

Checked: Offline unit tests (no look-ahead, weights sum to 1, costs, metrics). A full notebook run. The app matched the notebook. Benchmark figures (GDX, IEF) were compared with published history. Top-10 membership was spot-checked.
