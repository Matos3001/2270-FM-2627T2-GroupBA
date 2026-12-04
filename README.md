# NovaSBE Bullion & Bond: backtest notebook and strategy app

2270 Financial Modeling, Nova SBE, group assignment. Moodle group BA: Gonçalo Lopes Vieira (80036), João Miguel
Matos (78048), Joana Trindade (78091), Mariana Silva (78419), Philippa Sauer (84984).

**Strategy.** At each quarter-end the fund holds the ten largest gold and silver miners headquartered in developed
markets, in equal shares, in a 40% miners sleeve, and 7–10-year US Treasuries (IEF in the backtest) in the other
60%. Returns are net of all costs: 0.20% a year all-in for the institutional class (0.30% standard, 0.45% retail).
Main sample: February 2000 to October 2026, monthly total returns in US dollars.

- **App:** https://goldminers.streamlit.app/ (after 12 hours without visits it sleeps and wakes with one click)
- **Notebook:** `FM_backtest.ipynb` reproduces every number, table and figure in the prospectus.

## Run the notebook in Google Colab
1. Open `FM_backtest.ipynb` in Google Colab (File → Open notebook → GitHub, or upload the file).
2. *Runtime → Run all* (about two minutes). The first cell installs `yfinance` and prints "Environment ready";
   the data file is downloaded from this repository. No setup or key is needed.

## Run the app locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py        # from this folder, so .streamlit/config.toml (the theme) is picked up
```
Loading the Morningstar file takes about 3 seconds; the Yahoo replication downloads for about 30 seconds. Both are
cached for 24 hours.

## Deploy on Streamlit Community Cloud
At https://share.streamlit.io choose **Create app**, connect this repository, branch `main`, main file `app.py`.

## Files
| File | Purpose |
|---|---|
| `FM_backtest.ipynb` | The backtest notebook: reproduces every number, table and figure in the prospectus. |
| `core.py` | Data loading, universe, point-in-time ranking, backtest and performance measures. Used by the app; the notebook contains the same code. |
| `app.py` | Streamlit app: data source, miner/bond split, number of miners, weighting, markets, bond ETFs, rebalancing, costs, share class, period and the parameter study. |
| `requirements.txt` | Python packages for the app. |
| `.streamlit/config.toml` | The app's theme. |
| `ASSUMPTIONS.md` | Every model assumption, its measured effect and its sources. |
| `AI_USE_LOG.md` | The group's generative-AI use: tools, purpose and how the outputs were checked. |
| `morningstar/` | The Morningstar Direct export (CSV) and the peer fund's returns, read by the notebook and the app. |

## Data
- **Main: Morningstar Direct export:** monthly total returns and month-end market caps, 2000–2026, for every stock
  Morningstar classes as a gold or silver miner, **including delisted ones**, which greatly reduces survivorship
  bias, plus the benchmark ETFs, pre-ETF index stand-ins, a 3-month T-bill index and the Konwave peer fund. A few
  large 2000–04 miners are missing from the export (assumption #7).
- **API-only replication from 2010:** Yahoo Finance via `yfinance` (prices, share counts, FX) and the SEC EDGAR XBRL
  API (share counts by filing date). It cannot hold miners acquired during the sample (assumption #22).
- The Morningstar data are licensed for this course project only; please do not redistribute them.

## Limitations
Hand-made inputs to the Morningstar universe (royalty companies, HQ corrections, duplicate share lines, database
errors) are listed in `core.py` with their reasons. A few companies' market caps start later than their returns
(e.g. Kinross from Dec-2003). Benchmarks use index stand-ins before each ETF launched. Polyus is written down to zero
in February 2022. Educational project, not investment advice.
