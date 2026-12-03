# NovaSBE Bullion & Bond: strategy explorer

Streamlit app and backtest notebook for the 2270 Financial Modeling group assignment.

**Strategy:** each quarter-end, hold the N (default 10) largest gold and silver miners (GDX-style universe)
headquartered in developed markets, equally weighted, in a miner sleeve (default 40%), with iShares Treasury
ETF(s) (default IEF, 7–10y) in the rest. Net of all costs: 0.20% a year all-in for the institutional share class (0.08% fund
fee + the bond ETF's own fee + trading costs; about 0.30% / 0.45% all-in for standard / retail). Main sample Feb 2000 to Oct 2026, monthly total returns in USD.

- **Live app:** https://goldminers.streamlit.app/ (private: viewers are invited by email; after 12 hours
  without visits it sleeps and wakes with one click)
- **Notebook:** `FM_backtest.ipynb` (runs in a fresh Google Colab session: *Runtime → Run all*, after adding the
  `GITHUB_TOKEN` secret, see below)

## Files
| File | Purpose |
|---|---|
| `core.py` | Data loading, universe, point-in-time ranking, backtest, performance measures. Used by the app; copied verbatim into the notebook (four consecutive cells, one per section). |
| `app.py` | Streamlit app: data source (Morningstar / Yahoo), miner/bond split, N, weighting, markets, silver/royalty switches, bond ETFs, rebalancing, costs, fee class, parameter study. |
| `build_notebook.py` | Regenerates `FM_backtest.ipynb` from `core.py`, so the app and notebook always match. |
| `tests/test_core.py` | Offline tests: no look-ahead, weights, costs, metrics, Morningstar loader, notebook in sync with `core.py`. |
| `morningstar/morningstar_monthly_v2.csv` | Morningstar Direct export (licensed; private repository only), converted from the `.xlsx` by `morningstar/convert_export.py`. |
| `morningstar/EXPORT_INSTRUCTIONS.md` | How the export was produced in Morningstar Direct. |
| `PROJECT_STATE.md` | Handoff: decisions, headline numbers, next steps. Read first. |
| `AGENTS.md` | Rules for AI coding agents working on this repository (`CLAUDE.md` imports it). |
| `AI_USE_LOG.md` | Generative-AI use for the coding part, for the prospectus disclosure. |
| `design/` | Visual redesign proposal and mockup. |

## Data
- **Main: Morningstar Direct export** (`MORNINGSTAR_FILES`): monthly total returns and month-end market caps,
  2000–2026, for every stock Morningstar classes as a gold or silver miner, **including delisted ones**, which
  greatly reduces survivorship bias, plus the benchmark ETFs, pre-ETF stand-ins, a 3-month T-bill index and the
  Konwave peer fund. Known gaps remain: a few large 2000-04 miners cannot be obtained from Morningstar (no data for
  Normandy, the original Franco-Nevada and TVX Gold; Sons of Gwalia has returns but no market caps), Polyus has
  returns but no market caps, Polymetal only 2007-2012, and some market caps start late (assumption #7); their
  effect is not measured.
- **API-only replication from 2010** (`source="yahoo"`): Yahoo Finance via `yfinance` (prices, share counts, FX)
  and the SEC EDGAR XBRL API (share counts by filing date). Cannot hold miners acquired during the sample; its gap to
  the Morningstar run is a data-source comparison, not a clean survivorship estimate (assumption #22).
- T-bill rate: the 3-month T-bill index from the Morningstar export in the main run; the 13-week T-bill yield
  (`^IRX`) from Yahoo Finance in the API-only replication.

**Licence / access.** The Morningstar data may be shared with a small group only, so **the repository must stay
private**. To run the notebook in Colab, add a read-only GitHub token as a Colab secret named `GITHUB_TOKEN`
(key icon → Add new secret → enable notebook access) and set `REPO_RAW_URL` in `core.py` to the repository's raw
URL. The token is never stored in the code and is revoked after grading.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py        # from this folder, so .streamlit/config.toml (the theme) is picked up
```
Loading the Morningstar file takes about 3 seconds; the Yahoo replication downloads for about 30 seconds.
Both are cached for 24 hours.

For development (tests and notebook build): `pip install -r requirements-dev.txt`, then
`python -m pytest -q tests` and `python build_notebook.py`.

## Deploy on Streamlit Community Cloud
1. Push this repository to GitHub (**private**).
2. At https://share.streamlit.io choose **Create app**, connect the private repository, branch `main`, main file
   `app.py`, and deploy. Share the app only with the people allowed to see the data.

## Limitations
Hand-made inputs to the Morningstar universe (royalty companies, HQ corrections, duplicate share lines, database
errors) are listed in `core.py` with their reasons. A few companies' market caps start later than their returns
(e.g. Kinross from Dec-2003); small companies' 2000-01 market caps are less reliable. Benchmarks use stand-ins
before each ETF launched. Polyus is written down to zero in February 2022. Educational project, not investment
advice.
