# Instructions for AI coding agents

This repository is the coding part of a Nova SBE 2270 Financial Modeling group assignment: a backtest of a
gold-miner / Treasury strategy (notebook) and a Streamlit app. Any AI agent working here (Claude Code, Codex,
Cursor, Copilot, ...) follows these rules.

**Read `PROJECT_STATE.md` first.** It holds the decisions taken so far, the headline numbers and the next steps.
`README.md` gives the overview.

## Ground rules
1. **No strategy ideas.** The group designs the strategy. The brief requires asking the instructors before using AI
   to generate strategy ideas, and they have not been asked. Do not propose new strategies, signals or parameter
   values, and do not change the design (40% miners, 10 largest, equal weight, developed-market HQ, quarterly,
   60% IEF) unless the group asks. Implementing a decision the group has taken is fine.
2. **Licensed data.** The Morningstar files in `morningstar/` are licensed for a small group: the repository and the
   deployed app stay private, `.xlsx` exports are never committed, and data or outputs are not posted anywhere public.
3. **No secrets in code.** Tokens come from the environment (`GITHUB_TOKEN`: Colab secret, Streamlit Cloud secrets
   or a local environment variable). Never write a token into a file, a commit or a log.
4. **One source of truth.** `core.py` holds all logic; `build_notebook.py` pastes it verbatim into
   `FM_backtest.ipynb`, as four consecutive code cells cut at its section banners (Data, Strategy, Performance
   measures; keep those banner lines as they are). After changing `core.py` or `build_notebook.py`: run `build_notebook.py`, then execute the
   notebook. A test fails if the notebook is out of sync.
5. **Tests before every commit.** `python -m pytest -q tests` must pass. New logic gets a test.
6. **Numbers don't change silently.** If a change moves any headline number in `PROJECT_STATE.md`, say so, explain
   why, and update `PROJECT_STATE.md`.
7. **Methodology conventions** (group decisions; keep them):
   - point-in-time ranking: weights set at month-end t earn the returns of month t+1;
   - benchmark mixes rebalance on the strategy's schedule;
   - compound return (CAGR) is reported first;
   - parameter study: in-sample 2010-2017; out-of-sample 2018-2026 and 2000-2009.
8. **Log AI use.** `AI_USE_LOG.md` records AI use for the coding part (newest row first). Add a row for any
   AI-assisted change: tool, purpose, how the output was checked. Group members' other AI use is in their own logs.
9. **App look.** Run the app from the repository root (`streamlit run app.py`) so `.streamlit/config.toml` applies.
   Light/dark mode switches live: HTML colours use CSS `light-dark()`, charts are drawn in light colours and
   recoloured by `chart_css()`. Do not make colours depend on `st.context.theme`.

## Commands (Windows, PowerShell, from the repository root)
```powershell
python -m venv .venv; .venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q tests
.venv\Scripts\python.exe build_notebook.py
.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 FM_backtest.ipynb
.venv\Scripts\streamlit.exe run app.py
```
