"""Gold-miner / Treasury strategy: data, point-in-time size ranking, backtest and metrics.

Single source of truth: the Streamlit app imports this module, and build_notebook.py
copies it verbatim into the notebook, so both always compute the same numbers.

Strategy (default): each quarter-end, hold the N largest gold and silver miners (GDX-style
universe) headquartered in developed markets (equal weight) in a `miner_weight` sleeve and
iShares Treasury ETF(s) in the rest. Size = market cap known at that date (Morningstar:
published month-end market cap; Yahoo replication: split-adjusted close x latest share count).
"""
from __future__ import annotations

import io
import os
import re
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf

warnings.filterwarnings("ignore", category=FutureWarning)

# --------------------------------------------------------------------------------------
# Parameters
# --------------------------------------------------------------------------------------
START = "2000-02-01"   # main sample (Morningstar): first decision at 2000-01-31 (the export starts Jan-2000)
END = "2026-10-31"     # last full month-end available
YAHOO_EARLIEST = "2010-01-01"   # free data is not credible earlier (share counts, ETFs)
YAHOO_START = YAHOO_EARLIEST    # sample of the API-only (Yahoo) replication

# Candidate universe, following GDX's eligibility rule: gold and silver miners and
# royalty/streaming companies (most revenue from gold and silver, or projects that will).
# Each company is taken from its US line (USD) when it has one, otherwise from its home
# exchange, converted to USD. The default filter then keeps developed-market HQs only.
UNIVERSE = pd.DataFrame(
    [
        # Yahoo ticker, name,                    HQ country,      currency, royalty/streaming
        ("NEM",     "Newmont",                     "United States", "USD", False),
        ("AEM",     "Agnico Eagle Mines",          "Canada",        "USD", False),
        ("B",       "Barrick Mining",              "Canada",        "USD", False),
        ("AU",      "AngloGold Ashanti",           "United Kingdom", "USD", False),
        ("GFI",     "Gold Fields",                 "South Africa",  "USD", False),
        ("KGC",     "Kinross Gold",                "Canada",        "USD", False),
        ("AGI",     "Alamos Gold",                 "Canada",        "USD", False),
        ("HMY",     "Harmony Gold Mining",         "South Africa",  "USD", False),
        ("EGO",     "Eldorado Gold",               "Canada",        "USD", False),
        ("IAG",     "IAMGOLD",                     "Canada",        "USD", False),
        ("BTG",     "B2Gold",                      "Canada",        "USD", False),
        ("SSRM",    "SSR Mining",                  "United States", "USD", False),
        ("EQX",     "Equinox Gold",                "Canada",        "USD", False),
        ("NST.AX",  "Northern Star Resources",     "Australia",     "AUD", False),
        ("EVN.AX",  "Evolution Mining",            "Australia",     "AUD", False),
        ("PRU.AX",  "Perseus Mining",              "Australia",     "AUD", False),
        ("RRL.AX",  "Regis Resources",             "Australia",     "AUD", False),
        ("RMS.AX",  "Ramelius Resources",          "Australia",     "AUD", False),
        ("GMD.AX",  "Genesis Minerals",            "Australia",     "AUD", False),
        ("SBM.AX",  "St Barbara",                  "Australia",     "AUD", False),
        ("CMM.AX",  "Capricorn Metals",            "Australia",     "AUD", False),
        ("WGX.AX",  "Westgold Resources",          "Australia",     "AUD", False),
        ("EDV.TO",  "Endeavour Mining",            "United Kingdom", "CAD", False),
        ("LUG.TO",  "Lundin Gold",                 "Canada",        "CAD", False),
        ("CG.TO",   "Centerra Gold",               "Canada",        "CAD", False),
        ("OGC.TO",  "OceanaGold",                  "Canada",        "CAD", False),
        ("DPM.TO",  "DPM Metals",                  "Canada",        "CAD", False),
        ("KNT.TO",  "K92 Mining",                  "Canada",        "CAD", False),
        ("WDO.TO",  "Wesdome Gold Mines",          "Canada",        "CAD", False),
        ("GMIN.TO", "G Mining Ventures",           "Canada",        "CAD", False),
        ("PLZL.ME", "Polyus",                      "Russia",        "RUB", False),
        ("2259.HK", "Zijin Gold International",    "Hong Kong",     "HKD", False),   # listed Sep-2025
        ("WPM",     "Wheaton Precious Metals",     "Canada",        "USD", True),
        ("FNV",     "Franco-Nevada",               "Canada",        "USD", True),
        ("RGLD",    "Royal Gold",                  "United States", "USD", True),
        ("OR",      "OR Royalties",                "Canada",        "USD", True),
        ("TFPM",    "Triple Flag Precious Metals", "Canada",        "USD", True),
        ("NG",      "Novagold Resources",          "Canada",        "USD", False),   # developer
        ("SA",      "Seabridge Gold",              "Canada",        "USD", False),   # developer
    ],
    columns=["ticker", "name", "country", "currency", "royalty"],
).set_index("ticker").assign(metal="gold")

# Silver-focused miners (silver is the main metal by revenue for most of the sample).
SILVER = pd.DataFrame(
    [
        ("PAAS",       "Pan American Silver",      "Canada",         "USD"),
        ("CDE",        "Coeur Mining",             "United States",  "USD"),
        ("HL",         "Hecla Mining",             "United States",  "USD"),
        ("AG",         "First Majestic Silver",    "Canada",         "USD"),
        ("FSM",        "Fortuna Mining",           "Canada",         "USD"),
        ("EXK",        "Endeavour Silver",         "Canada",         "USD"),
        ("SVM",        "Silvercorp Metals",        "Canada",         "USD"),   # mines in China
        ("AYA.TO",     "Aya Gold & Silver",        "Canada",         "CAD"),
        ("HOC.L",      "Hochschild Mining",        "United Kingdom", "GBp"),   # mines in Peru/Argentina
        ("FRES.L",     "Fresnillo",                "Mexico",         "GBp"),
        ("PE&OLES.MX", "Industrias Penoles",       "Mexico",         "MXN"),
        ("BVN",        "Buenaventura",             "Peru",           "USD"),
    ],
    columns=["ticker", "name", "country", "currency"],
).set_index("ticker").assign(royalty=False, metal="silver")
UNIVERSE = pd.concat([UNIVERSE, SILVER])
UNIVERSE["yahoo"] = True

# Miners with no Yahoo history: acquired during the sample, or missing from Yahoo. They
# can only be selected when the Morningstar data source is used (survivorship-bias fix).
MORNINGSTAR_ONLY = pd.DataFrame(
    [   # currency = where an investor would trade it ("USD" = US listing or ADR, else local)
        ("TXG.TO", "Torex Gold Resources",     "Canada",         "CAD", False),
        ("ARTG.TO", "Artemis Gold",            "Canada",         "CAD", False),
        ("GG",     "Goldcorp",                 "Canada",         "USD", False),   # -> Newmont 2019
        ("RRS",    "Randgold Resources",       "United Kingdom", "USD", False),   # -> Barrick 2019
        ("AUY",    "Yamana Gold",              "Canada",         "USD", False),   # split up 2023
        ("NCM",    "Newcrest Mining",          "Australia",      "AUD", False),   # -> Newmont 2023
        ("KL",     "Kirkland Lake Gold",       "Canada",         "USD", False),   # -> Agnico 2022
        ("DGC",    "Detour Gold",              "Canada",         "CAD", False),   # -> Kirkland 2020
        ("SAR",    "Saracen Mineral Holdings", "Australia",      "AUD", False),   # -> N. Star 2021
        ("CEY",    "Centamin",                 "United Kingdom", "GBp", False),   # -> AngloGold 2024
        ("ACA",    "Acacia Mining",            "United Kingdom", "GBp", False),   # -> Barrick 2019
        ("PVG",    "Pretium Resources",        "Canada",         "USD", False),   # -> Newcrest 2022
        ("ASR",    "Alacer Gold",              "Canada",         "CAD", False),   # -> SSR 2020
        ("SMF",    "SEMAFO",                   "Canada",         "CAD", False),   # -> Endeavour 2020
        ("POLY",   "Polymetal (Solidcore)",    "Jersey",         "GBp", False),   # Russia/Kazakhstan ops
        ("SAND",   "Sandstorm Gold",           "Canada",         "USD", True),    # -> Royal Gold 2025
    ],
    columns=["ticker", "name", "country", "currency", "royalty"],
).set_index("ticker").assign(yahoo=False, metal="gold")
MORNINGSTAR_ONLY_SILVER = pd.DataFrame(
    [
        ("MAG",    "MAG Silver",               "Canada",         "USD", False),   # -> Pan American 2025
        ("GATO",   "Gatos Silver",             "United States",  "USD", False),   # -> First Majestic 2025
        ("TAHO",   "Tahoe Resources",          "United States",  "USD", False),   # -> Pan American 2019
    ],
    columns=["ticker", "name", "country", "currency", "royalty"],
).set_index("ticker").assign(yahoo=False, metal="silver")
UNIVERSE = pd.concat([UNIVERSE, MORNINGSTAR_ONLY, MORNINGSTAR_ONLY_SILVER])

# Developed-market headquarters = MSCI developed-market countries. Everything else (South
# Africa, Russia, Mexico, Peru, China, ...) counts as emerging. Polymetal is registered in
# Jersey but was run from Russia and then Kazakhstan, so it is treated as emerging (Jersey is
# not on the list). AngloGold moved its HQ from Johannesburg to the US/UK in September 2023,
# so it only counts as developed from then on. Hong Kong is developed (MSCI), so e.g. Zijin
# Gold International (listed 2025) is a candidate although its parent is mainland Chinese.
DEVELOPED_HQ = {"United States", "Canada", "United Kingdom", "Ireland", "Australia", "New Zealand",
                "Hong Kong", "Singapore", "Japan", "Israel", "Austria", "Belgium", "Denmark", "Finland",
                "France", "Germany", "Italy", "Netherlands", "Norway", "Portugal", "Spain", "Sweden",
                "Switzerland"}
UNIVERSE["developed"] = UNIVERSE["country"].isin(DEVELOPED_HQ)
DEVELOPED_FROM = {"AU": "2023-09-30"}
MARKETS = "developed"         # default filter: "developed" HQs only, or "all"

# USD per unit of currency; GBp (pence) prices are divided by 100 first.
FX_TICKERS = {"AUD": "AUDUSD=X", "CAD": "CADUSD=X", "RUB": "RUBUSD=X", "GBp": "GBPUSD=X", "MXN": "MXNUSD=X",
              "HKD": "HKDUSD=X"}
FX_SCALE = {"GBp": 0.01}

# Holdings a foreign investor lost access to. The position is written down to zero in
# that month (MSCI removed Russian stocks at an effectively zero price in March 2022)
# and the stock is no longer a candidate from then on.
WRITE_OFFS = {"PLZL.ME": "2022-02-28"}

BOND_ETFS = {
    "SHY": "iShares 1-3 Year Treasury Bond",
    "IEI": "iShares 3-7 Year Treasury Bond",
    "IEF": "iShares 7-10 Year Treasury Bond",
    "TLH": "iShares 10-20 Year Treasury Bond",
    "TLT": "iShares 20+ Year Treasury Bond",
}
BENCH_TICKERS = ["GDX", "GLD", "ACWI", "AGG"]   # ACWI = iShares MSCI ACWI (global equities)
RF_TICKER = "^IRX"            # 13-week T-bill yield, % p.a.
PRIMARY_BENCH = "40% GDX / 60% IEF"

# One-way trading costs (bps of the amount traded), institutional estimates of commission +
# half-spread: US-listed large caps, non-US shares (wider spreads, local-market access, FX
# conversion) and Treasury ETFs (very tight spreads). Market impact is not modelled: the
# capacity limit keeps trades small (assumptions #3, #13). Benchmarks carry none.
COSTS_BPS = {"us": 5.0, "intl": 15.0, "etf": 1.0}

# Fund fee (management, custody, administration, audit), accrued monthly (fee/12 of assets).
# Group decision (2026-11-28): share classes are priced ALL-IN, i.e. fund fee + the bond ETF's
# own fee inside its returns (IEF 0.15% x 60% = 0.09%) + trading costs (about 0.03% a year).
# Institutional (headline): 0.20% all-in -> fund fee 0.08%; standard 0.30% all-in (fund fee
# 0.18%), between the DIY cost of the benchmark (0.25% with UCITS ETFs, 0.29% with US ETFs) and
# the earlier 0.35%; retail 0.45% all-in (fund fee 0.33%). The Irish UCITS fund would hold
# the iShares $ Treasury Bond 7-10yr UCITS ETF (0.07%) and could charge about 0.13% for the
# same 0.20% all-in. Competitor ETFs (Morningstar, prospectus net expense ratio): GDX 0.51%,
# GDXJ 0.52%, SGDM 0.46%, RING 0.39%. Benchmark ETF returns are already net of their own
# expense ratios, and peer-fund returns are net of their fees.
FEE_CLASSES = {"Institutional (0.20% all-in)": 0.0008, "Standard (0.30% all-in)": 0.0018,
               "Retail (0.45% all-in)": 0.0033}
MGMT_FEE = FEE_CLASSES["Institutional (0.20% all-in)"]

# SEC asks automated clients to identify themselves; a generic label is used here.
SEC_HEADERS = {"User-Agent": "FM-coursework-backtest research@example.com"}

# Data source. "morningstar" (main results): monthly returns and market caps from a
# Morningstar Direct export kept in the project's private GitHub repository (allowed by the
# instructors; the licence allows sharing within a small group): every gold, silver and other
# precious-metals stock since 2000, including delisted ones, so the universe is built from
# the data (see "Morningstar export" below). "yahoo": API-only replication from 2010
# (yfinance + SEC EDGAR), which cannot see acquired miners (survivorship bias).
DATA_SOURCE = "morningstar"
MORNINGSTAR_FILES: str | list[str] | None = "morningstar/morningstar_monthly_v2.csv"   # path(s) in the repo
# (.csv converted from Direct's .xlsx by morningstar/convert_export.py; identical data, loads ~20x faster)
# Where the repository's raw files are served, used when the file is not found locally (e.g. in
# Colab). Private repository: a read-only access token is read from the GITHUB_TOKEN environment
# variable (in Colab: a notebook secret), never stored in the code.
REPO_RAW_URL: str | None = "https://raw.githubusercontent.com/Matos3001/2270-FM-2627T2-GroupBA/main"
MORNINGSTAR_START = START

# Actively managed peer funds shown as extra comparators (monthly USD total returns, net
# of fund fees, from Morningstar). CSV columns: date, label, ret_pct. Skipped if not set.
COMPARATORS = {"KONWAVE": "Konwave Gold Equity (B USD)"}
COMPARATOR_CSV: str | None = None    # raw GitHub URL or local path

# Presentation: one fixed style per series, shared by the Streamlit app and the notebook figures
# (colour-blind-checked palette: the strategy in blue, the benchmark in neutral ink, context series
# in distinct hues, and the traditional allocations in one grey told apart by dash pattern).
SERIES = {  # name: (light-mode colour, dark-mode colour, dash, width, short label)
    "Strategy":                          ("#2A78D6", "#3987E5", "solid",    2.5,  "Strategy"),
    PRIMARY_BENCH:                       ("#3D3C39", "#C3C2B7", "solid",    2.0,  "Benchmark"),
    "GDX (VanEck Gold Miners)":          ("#E34948", "#E66767", "solid",    1.5,  "GDX"),
    "Gold (GLD; LBMA gold before 2004)": ("#EDA100", "#E09A00", "solid",    1.5,  "Gold"),
    "Konwave Gold Equity (B USD)":       ("#1BAF7A", "#199E70", "dashdot",  1.5,  "Konwave"),
    "60/40 ACWI/AGG":                    ("#898781", "#898781", "dash",     1.25, "60/40 ACWI/AGG"),
    "40/60 ACWI/AGG":                    ("#898781", "#898781", "dot",      1.25, "40/60 ACWI/AGG"),
    "100% IEF":                          ("#898781", "#898781", "longdash", 1.25, "IEF"),
}
SERIES_ORDER = list(SERIES)
OTHER_SERIES = ("#898781", "#898781", "dash", 1.25, None)   # anything else: grey, never a new hue


def log_ticks(lo: float, hi: float) -> list:
    """Dollar ticks for a log-scale growth chart: the usual 0.25 ... 64 marks on long views; on a short
    window where fewer than three of them would show, evenly spaced finer marks instead."""
    coarse = [0.25, 0.5, 0.75, 1, 1.5, 2, 4, 8, 16, 32, 64]
    inside = [v for v in coarse if lo <= v <= hi]
    if len(inside) >= 3:
        return inside
    for step in (0.02, 0.05, 0.1, 0.2, 0.25, 0.5):
        ticks = np.arange(np.ceil(lo / step - 1e-9) * step, hi + 1e-9, step)
        if len(ticks) <= 6:
            return [round(float(t), 2) for t in ticks]
    return inside


def spread_labels(ends: pd.Series, lo: float, hi: float, min_gap: float = 0.06) -> dict:
    """Vertical positions for line-end labels so that none overlap: each label at its line's end value,
    moved up just enough to stay at least min_gap x the axis height above the one below; if that pushes
    labels above the top of the axis, all are moved down together. Values in axis units (log10 on a log axis)."""
    gap = min_gap * ((hi - lo) or 1.0)
    pos, prev = {}, -np.inf
    for name, v in ends.sort_values().items():
        pos[name] = max(float(v), prev + gap)
        prev = pos[name]
    shift = max(0.0, max(pos.values(), default=hi) - hi - gap)
    return {k: v - shift for k, v in pos.items()}
SEMANTIC = {"light": {"pos": "#006300", "neg": "#B42318", "neutral": "#52514E", "text": "#1B1B19",
                      "text2": "#52514E", "muted": "#6F6D66", "grid": "#ECEBE5", "axis": "#C3C2B7",
                      "border": "#E1E0D9", "surface": "#FFFFFF", "track": "#F0EFEC", "accent": "#1C5CAB"},
            "dark":  {"pos": "#3FB950", "neg": "#F97066", "neutral": "#C3C2B7", "text": "#F0EFEC",
                      "text2": "#C3C2B7", "muted": "#9C9A92", "grid": "#2A2A27", "axis": "#45453F",
                      "border": "#2E2E2B", "surface": "#1A1A19", "track": "#262624", "accent": "#5598E7"}}
DIVERGING = ["#B35806", "#E3A36B", "#F0EFEC", "#86B6EF", "#2A78D6"]       # negative -> 0 -> positive
SEQUENTIAL = ["#EAF2FC", "#9EC5F4", "#5598E7", "#1C5CAB", "#0D366B"]      # low -> high
# matplotlib style for the notebook figures (a plain dict: no matplotlib import needed here)
MPL_RC = {
    "figure.figsize": (10, 4.2), "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
    "figure.facecolor": "white", "axes.facecolor": "white", "figure.constrained_layout.use": True,
    "font.family": "sans-serif", "font.sans-serif": ["Inter", "Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 9.5, "text.color": "#1B1B19",
    "axes.titlesize": 9, "axes.titleweight": "normal", "axes.titlelocation": "left", "axes.titlepad": 6,
    "axes.titlecolor": "#6F6D66", "figure.titlesize": 11.5, "figure.titleweight": "semibold",
    "axes.labelsize": 9, "axes.labelcolor": "#52514E", "axes.edgecolor": "#C3C2B7", "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
    "grid.color": "#ECEBE5", "grid.linewidth": 0.7, "grid.linestyle": "-",
    "xtick.color": "#6F6D66", "ytick.color": "#6F6D66", "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "xtick.major.size": 3, "xtick.major.width": 0.8, "ytick.major.size": 0, "ytick.minor.size": 0,
    "lines.linewidth": 1.5, "lines.solid_capstyle": "round", "legend.frameon": False, "legend.fontsize": 8.5,
    "legend.loc": "upper left", "image.cmap": "Blues", "axes.formatter.use_mathtext": False,
}


# --------------------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------------------
def _month_end(df: pd.DataFrame) -> pd.DataFrame:
    """Last available observation in each calendar month, indexed by month-end."""
    return df.resample("ME").last()


def _yahoo_end(end: str) -> str:
    """Yahoo's `end` is exclusive; the model's END is the last day to include, so ask for one day more."""
    return (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")


def load_prices(tickers: list[str], start: str = START, end: str = END) -> dict[str, pd.DataFrame]:
    """Daily yfinance data -> month-end split-adjusted close and total-return close, in USD.

    Non-USD listings are converted with Yahoo month-end FX rates, so returns are what a
    USD investor earned (local return and currency move combined).
    """
    fx_needed = sorted({FX_TICKERS[c] for t, c in UNIVERSE["currency"].items()
                        if t in tickers and c != "USD"})
    first = pd.Timestamp(start) - pd.Timedelta(days=40)
    raw = yf.download(tickers + fx_needed, start=first, end=_yahoo_end(end),
                      auto_adjust=False, progress=False, threads=True)
    close = _month_end(raw["Close"])          # split-adjusted only -> for market cap
    adj = _month_end(raw["Adj Close"])        # split + dividend adjusted -> for returns

    # Yahoo occasionally drops a ticker from a batch download; retry those one by one so a
    # transient failure never silently changes the results.
    for attempt in range(3):
        missing = [t for t in tickers + fx_needed if t not in close or close[t].isna().all()]
        if not missing:
            break
        time.sleep(2 * (attempt + 1))
        for t in missing:
            one = yf.download(t, start=first, end=_yahoo_end(end), auto_adjust=False, progress=False)
            if not one.empty:
                close[t] = _month_end(one["Close"]).squeeze()
                adj[t] = _month_end(one["Adj Close"]).squeeze()
    essential = [t for t in list(BOND_ETFS) + BENCH_TICKERS + fx_needed if t in tickers + fx_needed]
    still = [t for t in essential if t not in close or close[t].isna().all()]
    if still:
        raise RuntimeError(f"Yahoo returned no data for {still} after retries; please re-run in a minute.")
    lost = [t for t in tickers if t not in close or close[t].isna().all()]
    if lost:
        warnings.warn(f"No Yahoo price data for {lost}; they cannot be selected in this run.")
        for t in lost:
            close[t], adj[t] = np.nan, np.nan
    for t, ccy in UNIVERSE["currency"].items():
        if t in tickers and ccy != "USD":
            fx = close[FX_TICKERS[ccy]] * FX_SCALE.get(ccy, 1.0)
            close[t] = close[t] * fx
            adj[t] = adj[t] * fx
    close, adj = close[tickers], adj[tickers]
    keep = close.index >= pd.Timestamp(start) - pd.offsets.MonthEnd(1)
    return {"close": close.loc[keep], "adj": adj.loc[keep]}


def _shares_yf(ticker: str, start: str, end: str) -> pd.Series:
    """Share counts reported by Yahoo, on the dates Yahoo reports them (see _monthly_yahoo_shares)."""
    try:
        s = yf.Ticker(ticker).get_shares_full(start=start, end=_yahoo_end(end))
    except Exception:
        return pd.Series(dtype=float)
    if s is None or s.empty:
        return pd.Series(dtype=float)
    s.index = pd.to_datetime(s.index).tz_localize(None)
    return s.astype(float).sort_index()


def _monthly_yahoo_shares(daily: pd.Series, splits: pd.Series) -> pd.Series:
    """Yahoo counts restated for splits on their own dates, THEN one value per month (the median removes
    Yahoo's occasional spikes). Adjusting after the monthly step would miss a split later in the same month."""
    if daily.empty:
        return daily
    return _split_adjust(daily, splits).resample("ME").median().dropna()


_CIK_CACHE: dict[str, int] = {}


def _shares_edgar(ticker: str) -> pd.DataFrame:
    """Cover-page share counts from SEC filings: the count (val), the date it describes (as_of) and the
    date it was filed (filed). See _monthly_sec_shares."""
    global _CIK_CACHE
    empty = pd.DataFrame(columns=["val", "as_of", "filed"])
    try:
        if not _CIK_CACHE:
            j = requests.get("https://www.sec.gov/files/company_tickers.json",
                             headers=SEC_HEADERS, timeout=30).json()
            _CIK_CACHE = {v["ticker"]: int(v["cik_str"]) for v in j.values()}
        cik = _CIK_CACHE.get(ticker)
        if cik is None:
            return empty
        facts = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
                             headers=SEC_HEADERS, timeout=30).json()
        vals = facts["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"]
    except Exception:
        return empty
    df = pd.DataFrame(vals)
    filed = pd.to_datetime(df["filed"])
    as_of = pd.to_datetime(df["end"]) if "end" in df else filed
    return pd.DataFrame({"val": df["val"].astype(float), "as_of": as_of, "filed": filed})


def _monthly_sec_shares(filings: pd.DataFrame, splits: pd.Series) -> pd.Series:
    """SEC counts restated for splits using the date each count DESCRIBES, then dated by FILING date (when
    the count became public, so point in time), one value per month (the latest filing)."""
    if filings.empty:
        return pd.Series(dtype=float)
    adjusted = _split_adjust(pd.Series(filings["val"].to_numpy(), index=pd.DatetimeIndex(filings["as_of"])), splits)
    s = pd.Series(adjusted.to_numpy(), index=pd.DatetimeIndex(filings["filed"]))
    return s.sort_index().resample("ME").last().dropna()


def _split_adjust(s: pd.Series, splits: pd.Series) -> pd.Series:
    """Restate share counts on the same basis as Yahoo's split-adjusted prices.

    Yahoo divides prices before a split by its ratio (2.0 = 2-for-1, 0.2 = 1-for-5), so a
    count dated d is multiplied by every ratio dated after d and price x shares is
    unchanged. (Yahoo also books some spin-offs as 'splits', e.g. Gold Fields 2013;
    applying them the same way keeps price x shares equal to the true market value.)
    """
    if s.empty or splits.empty:
        return s
    factor = pd.Series(1.0, index=s.index)
    for d, ratio in splits.items():
        factor[s.index < d] *= ratio
    return s * factor


def _check_share_counts(yfs: pd.Series, sec: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Remove implausible monthly share counts, using only information available at each month-end.

    1. An SEC count 10x or more away from the latest earlier count of either source is rejected: a units
       error in the filing (e.g. Hecla's 2024 filings at 1,000x its real count), not a real change.
    2. A Yahoo count must be within 0.5x-2x of the latest SEC count filed so far, or, before any filing, of
       Yahoo's own median over the past 7 months (e.g. Barrick at 54m instead of ~1.1bn is removed).
    Returns the accepted (Yahoo, SEC) counts.
    """
    if not sec.empty:
        hist = pd.concat([yfs, sec]).sort_index()
        keep = [hist[hist.index < d].empty or 0.1 < v / hist[hist.index < d].iloc[-1] < 10
                for d, v in sec.items()]
        sec = sec[keep]
    if yfs.empty:
        return yfs, sec
    trailing = yfs.rolling(7, min_periods=1).median()            # this month and the six before: no future
    if sec.empty:
        ref = trailing
    else:
        ref = sec.reindex(yfs.index.union(sec.index)).sort_index().ffill().reindex(yfs.index).fillna(trailing)
    ratio = yfs / ref
    return yfs[(ratio > 0.5) & (ratio < 2.0)], sec


def _fill_share_counts(yfs: pd.Series, sec: pd.Series, months: pd.DatetimeIndex,
                       listed_later: bool) -> tuple[pd.Series, pd.Series]:
    """Monthly counts from the accepted Yahoo and SEC counts (Yahoo first), carried forward.

    Before the first known count: a company already trading when the replication starts gets its earliest
    count back-filled (Yahoo's share history starts years later for many companies; flagged as a disclosed
    look-ahead). A company that starts trading later (listed_later) gets no count, so no market cap, until its
    first count is known: it becomes selectable then, as in the Morningstar data.
    Returns (counts, back-filled flags) on `months`.
    """
    s = yfs.combine_first(sec).reindex(yfs.index.union(sec.index).union(months)).sort_index()
    known = s.ffill()
    if listed_later:
        return known.reindex(months), pd.Series(False, index=months)
    return known.bfill().reindex(months), known.isna().reindex(months).fillna(False)


def load_shares(tickers: list[str], months: pd.DatetimeIndex, start: str = START, end: str = END,
                last_price: dict | None = None,
                first_price: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Monthly share counts known at each month-end, on a split-adjusted basis.

    Priority: Yahoo where it has a plausible value that month, else SEC EDGAR, else the
    last known count carried forward. Before a ticker's first known count, its earliest
    count is back-filled if it was already trading when the replication starts; `flags` marks
    those cells (a disclosed look-ahead assumption). See _fill_share_counts.

    last_price: last month-end with a price, per ticker. For a stock whose Yahoo prices
    stop early (e.g. Polyus, cut off in 2022), splits after that date were never applied
    to its prices, so they are not applied to its share counts either.
    first_price: first month-end with a price, per ticker; a later first price than the
    replication's first month means the company listed later (no back-fill).
    """
    out, flags = {}, {}
    fetch_start = str(pd.Timestamp(start).year - 1) + "-01-01"
    stale = pd.Timestamp(end) - pd.DateOffset(months=2)
    for t in tickers:
        try:
            splits = yf.Ticker(t).splits
            splits.index = pd.to_datetime(splits.index).tz_localize(None)
        except Exception:
            splits = pd.Series(dtype=float)
        lp = (last_price or {}).get(t)
        if lp is not None and lp < stale:         # prices stopped early: later splits never applied
            splits = splits[splits.index <= lp]
        sec = _monthly_sec_shares(_shares_edgar(t), splits)
        yfs, sec = _check_share_counts(_monthly_yahoo_shares(_shares_yf(t, fetch_start, end), splits), sec)
        fp = (first_price or {}).get(t)
        out[t], flags[t] = _fill_share_counts(yfs, sec, months, listed_later=fp is not None and fp > months[1])
    return pd.DataFrame(out), pd.DataFrame(flags).fillna(False).astype(bool)


def load_rf(start: str = START, end: str = END) -> pd.Series:
    """Monthly risk-free return for month t+1, set from the T-bill yield at end of month t."""
    for attempt in range(4):
        raw = yf.download(RF_TICKER, start=pd.Timestamp(start) - pd.Timedelta(days=40), end=_yahoo_end(end),
                          auto_adjust=False, progress=False)
        if not raw.empty:
            break
        time.sleep(2 * (attempt + 1))
    else:
        raise RuntimeError(f"Yahoo returned no data for {RF_TICKER} after retries; please re-run in a minute.")
    irx = _month_end(raw["Close"].squeeze().to_frame()).squeeze()
    return (irx / 100 / 12).shift(1).rename("rf")


def _finish(mcap: pd.DataFrame, rets: pd.DataFrame, months: pd.DatetimeIndex,
            universe: pd.DataFrame = UNIVERSE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Common last steps for both sources: full column set, write-offs."""
    mcap = mcap.reindex(index=months, columns=universe.index)
    rets = rets.reindex(index=months, columns=list(universe.index) + list(BOND_ETFS) + BENCH_TICKERS
                        + list(COMPARATORS))
    for t, d in WRITE_OFFS.items():               # lost access: value -> 0, then excluded
        if t not in mcap.columns:
            continue
        d = pd.Timestamp(d)
        if d in rets.index:                       # only inside the loaded period (never adds a row)
            rets.loc[d, t] = -1.0
        rets.loc[rets.index > d, t] = np.nan
        mcap.loc[mcap.index >= d, t] = np.nan
    return mcap, rets


def _read_csv(csv: str) -> pd.DataFrame:
    src = io.StringIO(requests.get(csv, timeout=60).text) if csv.startswith("http") else csv
    return pd.read_csv(src, parse_dates=["date"])


def load_comparators(csv: str, months: pd.DatetimeIndex) -> pd.DataFrame:
    """Monthly returns of the peer funds in COMPARATORS (columns = labels)."""
    df = _read_csv(csv)
    df["date"] = df["date"] + pd.offsets.MonthEnd(0)
    df = df[df["label"].isin(list(COMPARATORS))]
    return (df.pivot_table(index="date", columns="label", values="ret_pct") / 100).reindex(months)


# --- Morningstar export ---------------------------------------------------------------
# Morningstar Direct export: every stock Morningstar classes as Gold, Silver or Other
# Precious Metals & Mining (active and delisted), plus ETF / fund / index rows, as wide
# monthly columns "Monthly Return YYYY-MM USD" (%) and "Market Cap (in Mil) - Monthly
# YYYY-MM USD". The candidate universe is built from these rows each month; the tables
# below are the only hand-made inputs, each with its reason.

# Non-stock rows (Morningstar SecId -> label used in the code).
MS_SERIES = {
    "FEUSA00038": "SHY", "FOUSA069WU": "IEI", "FEUSA00039": "IEF", "FOUSA069WX": "TLH", "FEUSA0003A": "TLT",
    "FEUSA04ABS": "AGG", "FOUSA06OEZ": "ACWI", "FEUSA04AD2": "GLD", "FEUSA04AFG": "GDX",
    "FOUSA00FQN": "VFISX", "FOUSA00FQM": "VFITX", "FOUSA00FTW": "VUSTX", "FOUSA00FQH": "VBMFX",
    "FOUSA06E46": "IDX_GLD", "XIUSA000JH": "IDX_ACWI_PR", "F0GBR04H0X": "KONWAVE",
}
MS_SERIES_BY_NAME = {"MSCI ACWI NR USD": "IDX_ACWI", "MSCI ACWI GR USD": "IDX_ACWI_GR"}
# Risk-free rate: a 3-month US Treasury-bill total-return index row in the export (any index whose
# name matches this pattern), used as the monthly risk-free return. Without it the 13-week T-bill
# yield is downloaded from Yahoo Finance.
MS_TBILL_PATTERN = (r"(?:3\s?M|3[- ]Mon).*(?:T-?Bill|Trsy Bill|Treasury Bill)"
                    r"|(?:T-?Bill|Treasury Bill).*(?:3\s?M|3[- ]Mon)")
# ACWI stand-in: the net-return index (as the ETF) from Jan-2001; for 2000 only the gross-return
# index exists (overstates by withholding tax on dividends, ~0.3%/yr); price index as last resort.

# Stocks that are in our own list above (SecId -> ticker), so their settings (royalty,
# silver, HQ, trading currency, AngloGold's HQ move, write-offs) carry over. Where the main
# export picked a late secondary listing, the primary listing (supplementary export) is
# listed first and takes precedence; the secondary one only fills months it lacks.
MS_TICKERS = {
    "0P000003WE": "NEM", "0P000067Y3": "AEM", "0P000067Z1": "B", "0P0000065C": "AU", "0P0000DLL3": "GFI",
    "0P00006846": "KGC", "0P00005S30": "AGI", "0P0000DLM3": "HMY", "0P0000681L": "EGO", "0P0000683E": "IAG",
    "0P0000BIJ0": "BTG", "0P00006887": "SSRM", "0P00009FWX": "EQX", "0P00006Y45": "NST.AX",
    "0P00006X20": "EVN.AX", "0P00006Y51": "PRU.AX", "0P0000NK8A": "RRL.AX", "0P00006WUO": "RMS.AX",
    "0P0000A13M": "GMD.AX", "0P00006WXN": "SBM.AX", "0P0000FZ4K": "CMM.AX", "0P00019B0B": "WGX.AX",
    "0P00005S05": "EDV.TO", "0P0001HFTM": "EDV.TO", "0P00005S70": "LUG.TO", "0P00005S2Z": "CG.TO",
    "0P000093VK": "OGC.TO", "0P00005RNV": "DPM.TO", "0P0000S2WE": "KNT.TO", "0P00005RRY": "WDO.TO",
    "0P0001IM2W": "GMIN.TO", "0P0000VPDO": "PLZL.ME", "0P0001XNDG": "2259.HK", "0P00006888": "WPM", "0P0000A2JG": "FNV",
    "0P000004QF": "RGLD", "0P00013635": "OR", "0P0001MJ1X": "TFPM", "0P00006862": "NG", "0P0000687Z": "SA",
    "0P0000686K": "PAAS", "0P000001C1": "CDE", "0P000002N3": "HL", "0P00005SQS": "AG", "0P00005SR7": "FSM",
    "0P000085VG": "EXK", "0P00005RZL": "SVM", "0P0000GFJ6": "AYA.TO", "0P000090T7": "HOC.L",
    "0P0000FVJ0": "FRES.L", "0P0000B0OL": "BVN", "0P00005SV3": "TXG.TO", "0P0001IIM9": "ARTG.TO",
    "0P00009CXD": "GG", "0P0000WUKN": "GG", "0P00007OST": "RRS", "0P000068AI": "AUY", "0P0001LZS6": "AUY",
    "0P00006WQO": "NCM", "0P00005S2X": "KL", "0P00007OJA": "KL", "0P000081DK": "DGC", "0P0001J75M": "DGC",
    "0P00006WWC": "SAR", "0P0000WVIE": "SAR", "0P00007O3H": "CEY", "0P0000EA6P": "CEY",
    "0P0000NGQO": "ACA", "0P0000TN5J": "ACA", "0P0000S0FM": "PVG", "0P0001HD6Z": "PVG", "0P00005S5M": "ASR",
    "0P00005RYR": "SMF", "0P0000EAP8": "SMF", "0P00009FWM": "SAND", "0P0001EC98": "SAND",
    "0P00005S0J": "MAG", "0P0001EK2R": "MAG", "0P0001KWYL": "GATO", "0P0000OOR9": "TAHO",
}
# Other companies whose main export row is a secondary listing (Frankfurt, Stuttgart, OTC, ...):
# secondary SecId -> primary (home-exchange) SecId from the supplementary export. Both become
# one column under the primary SecId; the primary's data take precedence.
MS_SAME = {
    "0P0000EJV8": "0P00006WFL",   # De Grey Mining (ASX DEG)
    "0P0000BCRK": "0P0000682F",   # AuRico Metals (TSX AMI)
    "0P0000VHJK": "0P0000RXMY",   # Teranga Gold (TSX TGZ)
    "0P0000PPZP": "0P00007OQJ",   # Petropavlovsk (LSE POG)
    "0P0000TAT3": "0P0000MQTV",   # Spartan Resources (ASX SPR)
    "0P00018DFE": "0P00005RQ8",   # Rupert Resources (TSX RUP)
    "0P0001CSF9": "0P0000A0Y3",   # Silver Lake Resources (ASX SLR)
    "0P0000AWXM": "0P00007OEX",   # Highland Gold (LSE HGM)
    "0P0000PR89": "0P0000NLNB",   # Medusa Mining / Ten Sixty Four (TSX MLL)
    "0P0000ENV9": "0P00007YQZ",   # Condor Gold (LSE CNR)
    "0P0001MJI9": "0P0001CECK",   # Tietto Minerals (ASX TIE)
    "0P0000WL5I": "0P0000GC1G",   # Primero Mining (TSX P)
    "0P0000EQ1E": "0P00005S0R",   # Battle North Gold (TSX BNAU)
    "0P0000T8YI": "0P00009PLT",   # Argonaut Gold (TSX AR)
    "0P000001KF": "0P00006815",   # Crystallex (TSX KRY)
    "0P0000POLY": "0P0000NQ4Q",   # Continental Gold (TSX CNL)
    "0P0001IF1X": "0P0000OQKW",   # Great Bear Resources (TSXV GBR)
    "0P0000T4RC": "0P000000PS",   # Banro (NYSE American BAA)
    "0P00000ADG": "0P0000689Y",   # Victoria Gold (TSX VGCX)
    "0P0000UFA7": "0P00005TJO",   # Roxgold (TSX ROXG)
    "0P00014KX9": "0P00005S0Y",   # Sabina Gold & Silver (TSX SBB)
    "0P00014KXR": "0P0000AQUL",   # Premier Gold Mines (TSX PG)
    "0P0001KFIU": "0P0001K0ZG",   # Nomad Royalty (TSX NSR)
    "0P0000E7RT": "0P0000688F",   # Atlantic Gold (TSXV AGB)
    "0P0000VWCH": "0P0001HJ9G",   # Pure Gold Mining (LSE PUR)
    "0P0000XPM0": "0P00006XYF",   # Gold Road Resources (ASX GOR)
    "0P0000AEP9": "0P0000BPIQ",   # Allied Nevada Gold (TSX ANV)
    "0P0000B991": "0P00005TBX",   # San Gold (TSXV SGR)
    "0P0000DLLD": "0P0000682W",   # Great Basin Gold (TSX GBG)
    "0P0001M6C4": "0P0000A142",   # Firefinch (ASX FFX)
    "0P0000BNJW": "0P00007NZ7",   # Avocet Mining (LSE AVM)
}

# "Other Precious Metals & Mining" mixes gold/silver miners with platinum, diamond, titanium,
# copper and rare-earth companies. Only these gold/silver names (all with a market cap of
# at least ~$1bn at some point, i.e. large enough to matter) are kept, besides those in our
# own list. Value = main metal.
MS_OTHER_PRECIOUS = {
    "0P0000TOVO": "gold",    # Perpetua Resources (gold-antimony developer, US)
    "0P00005RT1": "gold",    # Gabriel Resources (gold developer)
    "0P0000682F": "gold",    # AuRico Metals (royalties; TSX line)
    "0P0000BCRK": "gold",    # AuRico Metals (Stuttgart line)
    "0P0001K0ZG": "gold",    # Nomad Royalty (TSX line)
    "0P0001KFIU": "gold",    # Nomad Royalty (Frankfurt line)
    "0P000005KB": "gold",    # McEwen Mining
    "0P00005T2Y": "silver",  # AbraSilver Resource
    "0P00016TIB": "silver",  # SilverCrest Metals
    "0P000067YT": "silver",  # Avino Silver & Gold
    "0P0001VD65": "gold",    # Versamet Royalties
    "0P0000N9JB": "silver",  # GoGold Resources
    "0P000003YM": "gold",    # Northgate Minerals
    "0P00005SCE": "gold",    # Romarco Minerals
    "0P00005RX1": "gold",    # International Minerals
    "0P00005S1G": "gold",    # Rainy River Resources
    "0P0000N9FE": "gold",    # Metalla Royalty & Streaming
}
# Royalty / streaming companies not in our own list.
MS_ROYALTY = {"0P0000BCRK", "0P0001VD65", "0P0000N9FE", "0P0001KF60", "0P0000J06O",   # + Elemental, Gold Wheaton
              "0P0001LWHN", "0P0000C5X6",                                          # Gold Royalty, Euro Ressources
              "0P0000682F", "0P0001K0ZG", "0P0001KFIU"}                            # AuRico (TSX), Nomad

# Rows dropped entirely: duplicate share lines that carry the parent's whole market cap,
# non-precious businesses, and penny stocks whose market caps are database errors (tens of
# $bn for companies worth a few $m; each found by comparing the reported market cap with the
# previous month's market cap grown by the month's return).
MS_EXCLUDE = {
    "0P00005T3M": "Newmont Mining Corp of Canada: exchangeable shares, duplicate of Newmont",
    "0P00005SGM": "Barrick Gold Inc: exchangeable shares, duplicate of Barrick",
    "0P00009LLP": "Newmont Gold Co: majority-owned subsidiary, duplicate of Newmont (to 2000)",
    "0P00009KC9": "Dia Met Minerals: diamonds (Ekati)",
    "0P0000S9MH": "Gold n Futures Mineral: market cap error (up to $94bn)",
    "0P0000CO3Y": "Meadow Bay Gold: market cap error (up to $2.2bn)",
    "0P0000SJ1G": "EGR Exploration: market cap error (up to $6.8bn)",
    "0P0000MXI1": "Fire River Gold: market cap error (up to $2.8bn)",
    "0P00005SI2": "Pace Metals: market cap error (up to $1.1bn)",
    "0P000006TT": "Campbell Resources: market cap error (2000)",
    "0P00009LLU": "Nexland: internet hardware company, misclassified as gold",
    "0P0001DWW4": "Amigo Resources (Amigo Holdings): UK consumer lender, misclassified as gold",
    "0P0006IV13": "Abenojar Tungsten: tungsten",
    "0P0001XHPZ": "Pecoy Copper: copper",
    "0P0001BLMX": "Delta Lithium: lithium",
    "0P0001MSDB": "Polymetals Resources: silver-lead-zinc base-metal project",
    "0P0000KXRR": "Blusky AI: OTC shell",
    "0P000009T8": "Zhen Ding Resources: OTC shell, stale and erratic market cap",
    "0P00000758": "International Precious Minerals Group: OTC shell (2000-01)",
    "0P00016A0C": "Star Alliance International: OTC shell, one-off price spike",
    "0P0000K65W": "Affinity Gold: OTC shell, market cap error (2009)",
    "0P0000ARCT": "Gold Reserve: value is a Venezuelan arbitration award, not a mining business",
    "0P00005T3Q": "Rusoro Mining: value is a Venezuelan arbitration award after the 2011 expropriation",
    "0P0001R4CW": "Southern Cross Gold Pty: old Australian line, duplicate of the redomiciled Canadian company",
    "0P0001P0OV": "Southern Cross Gold Pty (ASX line): duplicate of the redomiciled Canadian company",
}
# Market caps above a limit (USD m) are errors for these companies (until the given date):
# those month-ends are blanked, so the company cannot be selected on them.
MS_MCAP_LIMIT = {
    "0P00005TFH": (2_000, "2012-12-31"),   # Aris Mining: $150-174bn in 2010-11
    "0P00005RY5": (600, None),             # St Andrew Goldfields: >$1bn in 2003-06
    "0P00007NWZ": (1_500, None),           # Allied Gold Mining: $4-5bn in 2010-11
    "0P0000ENV9": (400, None),             # Condor Gold: $1.6-2.7bn in 2010-13 (Frankfurt line)
    "0P00007YQZ": (400, None),             # Condor Gold: same errors on the LSE line
    "0P00006XTD": (1_000, None),           # Brightstar Resources: one-month spike 2025
    "0P0000WM3D": (1_000, None),           # Sinclair Gold: one-month spike 2026
    "0P0000PWGH": (1_000, None),           # Tesoro Gold: one-month spike 2025
    "0P000008R7": (100, None),             # Strategic Mining: $0.4bn spikes 2002-04 (normally ~$15m)
    "0P00005S05": (300, "2006-11-30"),     # Endeavour (TSX line, then Endeavour Financial): $0.7-1.6bn in
                                           # 2003-06, then -90% in a quarter with a -8% return
}
# HQ where Morningstar's "Business Country" (often where the mines are) differs from it.
MS_COUNTRY = {
    "0P000004DI": "Canada",      # Placer Dome (Vancouver)
    "0P0000PPZP": "Russia",      # Petropavlovsk: London-listed, mines and management in Russia (like Polymetal)
    "0P00007OQJ": "Russia",      # Petropavlovsk (LSE line)
    "0P0000AWXM": "Russia",      # Highland Gold: London-listed, run from Russia
    "0P00007OEX": "Russia",      # Highland Gold (LSE line)
    "0P00007OE6": "Kazakhstan",  # AltynGold: London-listed, run from Kazakhstan
}


def _resolve(path: str) -> str:
    """A URL, a local file (relative to the working folder or to this code), or the repository copy."""
    if path.startswith("http"):
        return path
    here = Path(globals().get("__file__", ".")).resolve().parent
    for base in (Path.cwd(), here):
        if (base / path).exists():
            return str(base / path)
    if REPO_RAW_URL:
        return REPO_RAW_URL.rstrip("/") + "/" + path.replace("\\", "/")
    raise FileNotFoundError(f"{path} not found locally and REPO_RAW_URL is not set")


GITHUB_HOSTS = {"raw.githubusercontent.com", "github.com", "api.github.com"}   # the only hosts sent the token


def _read_table(path: str) -> pd.DataFrame:
    """A .xlsx or .csv file from a local path or URL (private GitHub: token from GITHUB_TOKEN).

    The token is sent only over HTTPS to GitHub's own hosts, never to any other address."""
    path = _resolve(path)
    if path.startswith("http"):
        from urllib.parse import urlparse
        token = os.environ.get("GITHUB_TOKEN")
        url = urlparse(path)
        to_github = url.scheme == "https" and url.hostname in GITHUB_HOSTS
        headers = {"Authorization": f"token {token}"} if token and to_github else {}
        resp = requests.get(path, headers=headers, timeout=120)
        if resp.status_code == 404 and not token:
            raise PermissionError("The repository is private: set the GITHUB_TOKEN secret (see Section 1).")
        resp.raise_for_status()
        src = io.BytesIO(resp.content)
    else:
        src = path
    if path.lower().split("?")[0].endswith((".xlsx", ".xls")):
        return pd.read_excel(src)
    return pd.read_csv(src)


def _merge_repeated_secids(raw: pd.DataFrame) -> pd.DataFrame:
    """One row per SecId when several export files repeat a security (e.g. a supplement): merged field by
    field and month by month. A later file's value is used where it has one; earlier files fill the months
    and fields it lacks, so a partial supplement never blanks a security's history. Where both files have
    different values for the same month, the later file wins and a warning says how many cells differ."""
    if not raw["SecId"].duplicated().any():
        return raw
    rep = raw[raw["SecId"].duplicated(keep=False)]
    data_cols = [c for c in raw.columns if str(c).startswith(("Monthly Return", "Market Cap"))]
    vals = rep[["SecId"] + data_cols].copy()
    vals[data_cols] = vals[data_cols].apply(pd.to_numeric, errors="coerce")
    differ = int((vals.groupby("SecId")[data_cols].nunique() > 1).to_numpy().sum())
    if differ:
        warnings.warn(f"{differ} monthly value(s) differ between export files for the same security; "
                      "the later file's values are used.")
    merged = raw.groupby("SecId", sort=False, as_index=False).last()      # last non-missing value per field
    return merged[raw.columns]


def _ms_delisting_month_ends(info: pd.DataFrame, order: list[str], labels: pd.Index,
                             months: pd.DatetimeIndex) -> dict:
    """{label: month-end of its delisting month} for companies whose every line has a delisting date
    inside the loaded months (the latest date counts; dates outside the months, e.g. 1900, are ignored)."""
    if "Delisting Date" not in info.columns:
        return {}
    dates = pd.to_datetime(info["Delisting Date"].reindex(order), errors="coerce")
    by_label = pd.Series(dates.to_numpy(), index=labels).groupby(level=0)
    out = {}
    for lab, d in by_label:
        if d.notna().all():
            month_end = d.max() + pd.offsets.MonthEnd(0)
            if month_end in months:
                out[lab] = month_end
    return out


def _ms_wide(paths: str | list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read the export(s): static info per SecId, monthly returns and market caps (USD)."""
    paths = [paths] if isinstance(paths, str) else list(paths)
    raw = pd.concat([_read_table(p) for p in paths], ignore_index=True)
    raw = _merge_repeated_secids(raw)
    rc = [c for c in raw.columns if str(c).startswith("Monthly Return")]
    cc = [c for c in raw.columns if str(c).startswith("Market Cap")]

    def months_of(cols):
        return pd.to_datetime([re.search(r"\d{4}-\d{2}", c).group(0) for c in cols]) + pd.offsets.MonthEnd(0)

    def values(cols):
        return raw[cols].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float).T

    ids = raw["SecId"].to_numpy()
    rets = pd.DataFrame(values(rc) / 100, index=months_of(rc), columns=ids)
    mcap = pd.DataFrame(values(cc) * 1e6, index=months_of(cc), columns=ids)
    info = raw.drop(columns=rc + cc).set_index("SecId")
    return info, rets.sort_index(), mcap.sort_index()


def _ms_label(sid: str) -> str:
    """Column label of a stock row: our ticker, else the primary listing's SecId, else its own SecId."""
    if sid in MS_TICKERS:
        return MS_TICKERS[sid]
    primary = MS_SAME.get(sid, sid)
    return MS_TICKERS.get(primary, primary)


def _ms_order(ids) -> list[str]:
    """Row order in which listings take precedence: primary listings first, secondary ones after."""
    ids = list(ids)
    present = set(ids)
    first = [s for s in MS_TICKERS if s in present] + [s for s in MS_SAME.values() if s in present]
    seen = set(first)
    return first + [s for s in ids if s not in seen]


def ms_universe(info: pd.DataFrame) -> pd.DataFrame:
    """Candidate miners in the export: one row per label, same columns as UNIVERSE."""
    st = info[info["Investment Type"] == "Stock"]
    st = st.loc[_ms_order(st.index)]
    industry = st["Morningstar Industry"]
    keep = (industry.isin(["Gold", "Silver"]) | st.index.isin(list(MS_OTHER_PRECIOUS))
            | st.index.isin(list(MS_TICKERS))) & ~st.index.isin(list(MS_EXCLUDE))
    rows = {}
    for sid, r in st[keep].iterrows():
        label = _ms_label(sid)
        if label in rows:
            continue
        if label in UNIVERSE.index:                        # one of ours: keep our settings
            u = UNIVERSE.loc[label]
            rows[label] = {"name": u["name"], "country": u["country"], "currency": u["currency"],
                           "royalty": bool(u["royalty"]), "metal": u["metal"]}
        else:
            metal = MS_OTHER_PRECIOUS.get(sid, "silver" if industry[sid] == "Silver" else "gold")
            rows[label] = {"name": r["Name"], "country": MS_COUNTRY.get(sid, r["Business Country"]),
                           "currency": "USD" if r.get("Exchange Country") == "United States" else "local",
                           "royalty": sid in MS_ROYALTY, "metal": metal}
    u = pd.DataFrame.from_dict(rows, orient="index")
    u["developed"] = u["country"].isin(DEVELOPED_HQ)
    u["yahoo"] = False
    u.index.name = "ticker"
    return u


def load_morningstar(paths: str | list[str], start: str = START, end: str = END,
                     rf_fallback=None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Market caps (USD), monthly USD total returns and the candidate universe from the export.

    Returns (mcap, rets, universe); rets also holds the ETF / fund / index rows (with the
    pre-ETF stand-ins spliced in, see splice_proxies). Risk-free rate: the export's 3-month T-bill
    index if it covers every month, else `rf_fallback` (a Series, or a function returning one);
    it is stored in rets.attrs["rf"] and used by the GDX stand-in.
    """
    info, rets, mcap = _ms_wide(paths)
    for sid, (limit, until) in MS_MCAP_LIMIT.items():          # database errors (see above)
        if sid in mcap.columns:
            bad = mcap[sid] > limit * 1e6
            if until:
                bad &= mcap.index <= pd.Timestamp(until)
            mcap.loc[bad, sid] = np.nan
    universe = ms_universe(info)

    # Stocks: one column per label; a primary listing takes precedence over a secondary one,
    # which only fills months the primary lacks.
    order = [s for s in _ms_order(info.index) if s not in MS_EXCLUDE and _ms_label(s) in universe.index]
    labels = pd.Index([_ms_label(s) for s in order])
    stock_r = rets[order].T.groupby(labels, sort=False).first().T
    stock_m = mcap[order].T.groupby(labels, sort=False).first().T
    # After a takeover Morningstar often keeps a market cap with no return, or a frozen line
    # (return exactly 0, market cap unchanged). Such months count as "not trading": no
    # return, and no market cap, so the company cannot be selected (both known at t).
    frozen = (stock_r == 0) & (stock_m == stock_m.shift(1))
    stock_r = stock_r.mask(frozen)
    stock_m = stock_m.mask(stock_r.isna())
    # Delisted during the month: the month still has a (partial) return, but the company no longer
    # trades at the month-end, so that month-end's market cap is not used for selection (e.g. Homestake,
    # delisted 14 Dec 2001). A company counts as delisted only if every line has a delisting date (the
    # latest counts). Later months have no return and are already excluded above.
    gone = _ms_delisting_month_ends(info, order, labels, stock_m.index)
    for lab, month_end in gone.items():
        if lab in stock_m.columns:
            stock_m.loc[month_end, lab] = np.nan

    # Non-stock rows.
    names = info["Name"].astype(str)
    series = {sid: lab for sid, lab in MS_SERIES.items() if sid in info.index}
    series.update({sid: MS_SERIES_BY_NAME[n] for sid, n in names.items() if n in MS_SERIES_BY_NAME})
    tbill = names[names.str.contains(MS_TBILL_PATTERN, case=False, regex=True)
                  & (info["Investment Type"] == "Index")]
    if len(tbill):                                    # a 3-month T-bill index row, if exported
        series[tbill.index[0]] = "TBILL"
    other = rets[list(series)].rename(columns=series)
    notes = {}
    if "IDX_ACWI_GR" in other:                                  # gross index only where NR is missing
        nr = other["IDX_ACWI"] if "IDX_ACWI" in other else pd.Series(np.nan, index=other.index)
        gr_only = nr.isna() & other["IDX_ACWI_GR"].notna()
        other["IDX_ACWI"] = nr.combine_first(other["IDX_ACWI_GR"])
        if gr_only.any():
            notes["IDX_ACWI"] = (f"MSCI ACWI gross-return index used for {gr_only.sum()} month(s) before the "
                                 "net-return index starts (overstates by dividend withholding tax)")
    elif "IDX_ACWI" not in other and "IDX_ACWI_PR" in other:    # only the price index exported
        other["IDX_ACWI"] = other["IDX_ACWI_PR"]
        notes["IDX_ACWI"] = "MSCI ACWI price index (excludes dividends) used before ACWI launched"

    rets = pd.concat([stock_r, other], axis=1)
    keep = (rets.index >= pd.Timestamp(start) - pd.offsets.MonthEnd(1)) & (rets.index <= pd.Timestamp(end))
    rets = rets[keep]
    stock_m = stock_m[stock_m.index.isin(rets.index)]
    rf, from_export = None, False
    if "TBILL" in rets and rets["TBILL"].iloc[1:].notna().all():
        rf, from_export = rets["TBILL"], True
    elif rf_fallback is not None:
        rf = rf_fallback() if callable(rf_fallback) else rf_fallback
    rets = splice_proxies(rets, stock_m, universe, rf)
    rets.attrs.update({"notes": notes, "rf": rf, "rf_from_export": from_export})
    return stock_m, rets, universe


# Stand-ins used only BEFORE each benchmark/bond ETF existed; from its first month the real
# iShares/SPDR/VanEck ETF is used. All stand-ins are rows of the Morningstar export.
#  - Bond ETFs: long-running Vanguard funds (already net of their own fees).
#  - GLD / ACWI: the LBMA gold price and MSCI ACWI NR index (GR in 2000), minus the ETF's
#    expense ratio.
#  - GDX: built from the export itself, a market-cap-weighted index of all gold and silver
#    miners (weights = previous month-end market cap), minus GDX's expense ratio.
FUND_PROXIES = {"SHY": "VFISX", "IEI": "VFITX", "IEF": "VFITX", "TLH": "VUSTX", "TLT": "VUSTX", "AGG": "VBMFX"}
INDEX_PROXIES = {"GLD": "IDX_GLD", "ACWI": "IDX_ACWI"}
ETF_EXPENSE = {"GDX": 0.0051, "GLD": 0.0040, "SHY": 0.0015, "IEI": 0.0015, "IEF": 0.0015,
               "TLH": 0.0015, "TLT": 0.0015, "AGG": 0.0003, "ACWI": 0.0032}


def cap_weighted_index(rets: pd.DataFrame, mcap: pd.DataFrame, members: list[str],
                       rf: pd.Series | None = None) -> pd.Series:
    """Monthly return of a market-cap-weighted index of `members` (weights = previous month-end cap).

    A member held at the previous month-end (it had a market cap) but with no return this month (taken
    over, delisted, a data gap) earns the T-bill rate `rf` that month, as in the strategy (assumption #5);
    the weights are those of the month-end, not re-spread over the members that happen to have a return.
    Without `rf`, such members are left out of that month.
    """
    cols = [c for c in members if c in rets.columns and c in mcap.columns]
    w = mcap[cols].shift(1)
    r = rets[cols]
    if rf is not None:
        r = r.where(r.notna() | w.isna(), rf.reindex(r.index), axis=0)
    w = w.where(r.notna())
    return (w * r).sum(axis=1, min_count=1) / w.sum(axis=1, min_count=1)


def splice_proxies(rets: pd.DataFrame, mcap: pd.DataFrame | None = None,
                   universe: pd.DataFrame = UNIVERSE, rf: pd.Series | None = None) -> pd.DataFrame:
    """Fill each ETF's months before its first return with its stand-in (see above).

    rf: monthly T-bill return, used by the GDX stand-in for members without a return that month.
    Records the switch-over month per ETF in rets.attrs["proxy_until"] (None = stand-in only).
    """
    rets = rets.copy()
    stand_ins = {}
    for etf, fund in FUND_PROXIES.items():
        if fund in rets.columns:
            stand_ins[etf] = rets[fund]
    for etf, idx in INDEX_PROXIES.items():
        if idx in rets.columns:
            stand_ins[etf] = rets[idx] - ETF_EXPENSE[etf] / 12
    if mcap is not None:
        miners = [c for c in universe.index[universe["metal"].isin(["gold", "silver"])] if c in mcap.columns]
        if miners:
            stand_ins["GDX"] = cap_weighted_index(rets, mcap, miners, rf) - ETF_EXPENSE["GDX"] / 12
    until = {}
    for etf, proxy in stand_ins.items():
        if etf in rets.columns and rets[etf].notna().any():
            first = rets[etf].first_valid_index()
            fill = proxy[proxy.index < first]
            rets.loc[fill.index, etf] = fill
            if fill.notna().any():
                until[etf] = first
        else:
            rets[etf] = proxy
            until[etf] = None
    rets.attrs["proxy_until"] = until
    return rets


def load_data(start: str = START, end: str = END, source: str = DATA_SOURCE,
              morningstar_files: str | list[str] | None = MORNINGSTAR_FILES,
              comparator_csv: str | None = COMPARATOR_CSV) -> dict:
    """Download everything the backtest needs. Returns a dict of month-end DataFrames.

    source="yahoo": prices, share counts and FX from yfinance / SEC EDGAR; only miners in our
    list with Yahoo history can be selected. source="morningstar": returns, market caps and
    the candidate universe from the Morningstar export (includes delisted miners). The
    risk-free rate is from yfinance in both. data["universe"] describes the candidates.
    comparator_csv: optional peer-fund returns (see COMPARATORS).
    """
    if source == "yahoo" and pd.Timestamp(start) < pd.Timestamp(YAHOO_EARLIEST):
        raise ValueError(f"The Yahoo source supports start dates from {YAHOO_EARLIEST} (share counts and several "
                         "ETFs do not exist earlier). Use source='morningstar' for earlier starts.")
    months = pd.date_range(pd.Timestamp(start) - pd.offsets.MonthEnd(1), end, freq="ME")
    data = _load_source(start, end, source, morningstar_files, months)
    if comparator_csv:
        peers = load_comparators(comparator_csv, months)
        for c in peers.columns:
            data["returns"][c] = data["returns"][c].combine_first(peers[c])
    return data


def _load_source(start, end, source, morningstar_files, months) -> dict:
    if source == "morningstar":
        if not morningstar_files:
            raise ValueError("Set MORNINGSTAR_FILES to the export's URL(s) or path(s) to use source='morningstar'")
        mcap, rets, universe = load_morningstar(morningstar_files, start, end,
                                                rf_fallback=lambda: load_rf(start, end).reindex(months))
        proxy_until, notes = rets.attrs.get("proxy_until", {}), rets.attrs.get("notes", {})
        rf = rets.attrs.pop("rf").reindex(months).rename("rf")     # T-bill return of each month
        notes["rf"] = ("Risk-free rate: 3-month T-bill index from the Morningstar export"
                       if rets.attrs.pop("rf_from_export") else
                       "Risk-free rate: 13-week T-bill yield (^IRX) from Yahoo Finance")
        mcap, rets = _finish(mcap, rets, months, universe)
        none = pd.DataFrame(False, index=months, columns=universe.index)
        return {"mcap": mcap, "returns": rets, "rf": rf, "backfilled": none, "source": "morningstar",
                "universe": universe, "proxy_until": proxy_until, "notes": notes}

    rf = load_rf(start, end).reindex(months)
    miners = list(UNIVERSE.index[UNIVERSE["yahoo"]])
    px = load_prices(miners + list(BOND_ETFS) + BENCH_TICKERS, start, end)
    px = {k: v.reindex(months) for k, v in px.items()}
    last_price = {t: px["close"][t].last_valid_index() for t in miners}
    first_price = {t: px["close"][t].first_valid_index() for t in miners}     # a later first price = a new listing
    shares, backfilled = load_shares(miners, months, start, end, last_price, first_price)
    close_m = px["close"][miners]
    mcap = close_m * shares[miners].reindex(columns=miners)
    mcap = mcap.where(close_m.notna())            # no market cap without a traded price
    rets = px["adj"].pct_change(fill_method=None)
    mcap, rets = _finish(mcap, rets, months)
    backfilled = backfilled.reindex(columns=UNIVERSE.index, fill_value=False)
    return {"mcap": mcap, "shares": shares, "backfilled": backfilled, "returns": rets,
            "rf": rf, "close": px["close"], "adj": px["adj"], "source": "yahoo", "universe": UNIVERSE}


# --------------------------------------------------------------------------------------
# Strategy
# --------------------------------------------------------------------------------------
def select_top_n(mcap: pd.DataFrame, t: pd.Timestamp, n: int, eligible: list[str]) -> list[str]:
    """Return the tickers of the n largest eligible miners by market cap at month-end t.

    mcap: month-end market caps (rows = dates, columns = tickers); NaN = not trading.
    eligible: tickers allowed by the current settings (e.g. royalty companies on/off).
    Must use only information available at t.
    """
    caps = mcap.loc[t, eligible].dropna()    # row t only -> no look-ahead; NaN = not trading
    return caps.nlargest(n).index.tolist()   # fewer than n if not enough candidates


def rebalance_dates(months: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    """Month-ends on which the portfolio is reset to target weights."""
    if freq == "M":
        mask = np.ones(len(months), dtype=bool)
    elif freq == "Q":
        mask = months.month.isin([3, 6, 9, 12])
    elif freq == "A":
        mask = months.month == 12
    else:
        raise ValueError("freq must be 'M', 'Q' or 'A'")
    mask[0] = True                                 # always invest at the start
    return months[mask]


def asset_costs_bps(assets: list[str], us: float, intl: float, etf: float,
                    universe: pd.DataFrame = UNIVERSE) -> pd.Series:
    """One-way trading cost per asset, in bps of the amount traded."""
    assets = list(assets)
    currency = universe["currency"].reindex(assets).to_numpy()
    is_etf = np.isin(assets, list(BOND_ETFS))
    return pd.Series(np.where(is_etf, etf, np.where(currency == "USD", us, intl)).astype(float), index=assets)


def bond_sleeve(bond: str | dict | tuple) -> dict:
    """Normalize the bond sleeve: "IEF", {"SHY": 0.5, "TLT": 0.5} or (("SHY", 0.5), ...)."""
    mix = {bond: 1.0} if isinstance(bond, str) else dict(bond)
    mix = {k: float(v) for k, v in mix.items() if v > 0}
    total = sum(mix.values())
    return {k: v / total for k, v in mix.items()}


def eligible_at(t: pd.Timestamp, eligible: list[str], markets: str,
                universe: pd.DataFrame = UNIVERSE) -> list[str]:
    """Candidates allowed at date t. markets='developed' keeps developed-market HQs only."""
    if markets == "all":
        return eligible
    out = []
    for x in eligible:
        start = DEVELOPED_FROM.get(x)
        if (start is not None and t >= pd.Timestamp(start)) or (start is None and universe.loc[x, "developed"]):
            out.append(x)
    return out


def backtest(data: dict, miner_weight: float = 0.40, n: int = 10, bond: str | dict | tuple = "IEF",
             freq: str = "Q", weighting: str = "equal", include_royalty: bool = True,
             include_silver: bool = True, markets: str = MARKETS,
             cost_us_bps: float = COSTS_BPS["us"], cost_intl_bps: float = COSTS_BPS["intl"],
             cost_etf_bps: float = COSTS_BPS["etf"], fee_pa: float = MGMT_FEE) -> dict:
    """Run the strategy. Weights set at month-end t earn the returns of month t+1.

    weighting: "equal" (each miner miner_weight/N) or "mcap" (miner sleeve split in
    proportion to market caps at t). bond: one Treasury ETF or a mix, e.g.
    {"SHY": 0.5, "TLT": 0.5}. markets: "developed" (developed-market HQs only, default) or
    "all". include_silver / include_royalty: keep silver-focused miners / royalty and
    streaming companies in the universe.
    Costs: sum over assets of |weight change| x that asset's cost, charged at each
    rebalance. fee_pa: annual management fee, accrued monthly. Set costs and fee to 0
    for gross results.

    A held miner with no return in a month (delisted after a takeover, or a data gap) earns
    the T-bill rate that month, i.e. its value is treated as cash until the next rebalance.

    Returns: dict with monthly net returns, gross returns, turnover, costs, weights
    (start-of-month, after any rebalance) and the miners held after each rebalance (those with a
    positive weight: none at a 0% miner share).

    Implementation: the data are converted to NumPy arrays once and the monthly loop
    works on arrays only (fast enough for parameter studies). Sums use np.nansum, which
    adds in the same order as pandas' Series.sum, so results match a pandas loop exactly.
    """
    mcap = data["mcap"]
    months = mcap.index
    uni = data.get("universe", UNIVERSE)          # candidates of this data source
    is_royalty = uni["royalty"].astype(bool)
    keep = (include_royalty | ~is_royalty) & (include_silver | (uni["metal"] != "silver"))
    eligible = list(uni.index[keep.to_numpy()])
    bonds = bond_sleeve(bond)
    assets = eligible + list(bonds)
    n_elig, n_dec = len(eligible), len(months) - 1   # last month-end has no next month

    # Arrays: market caps of the eligible miners at each month-end, and the returns of
    # every asset in the following month (no return = the T-bill rate, see above).
    caps_all = mcap.loc[:, eligible].to_numpy(dtype=float)
    r_all = data["returns"].loc[months[1:], assets].to_numpy(dtype=float)
    rf_next = (data["rf"].reindex(months[1:]).fillna(0.0).to_numpy(dtype=float) if "rf" in data
               else np.zeros(len(months) - 1))
    r_all = np.where(np.isnan(r_all), rf_next[:, None], r_all)
    cost_rate = asset_costs_bps(assets, cost_us_bps, cost_intl_bps, cost_etf_bps, uni).to_numpy() / 1e4
    is_rb = months[:-1].isin(rebalance_dates(months[:-1], freq))
    if markets == "all":                           # same rule as eligible_at, for every month
        allowed = np.ones((len(months), n_elig), dtype=bool)
    else:
        developed = uni["developed"].reindex(eligible).to_numpy(dtype=bool)
        allowed = np.broadcast_to(developed, (len(months), n_elig)).copy()
        col = {x: j for j, x in enumerate(eligible)}
        for x, start in DEVELOPED_FROM.items():    # HQ moves: developed only from that date
            if x in col:
                allowed[:, col[x]] = months >= pd.Timestamp(start)
    candidates = allowed & ~np.isnan(caps_all)     # NaN market cap = not trading
    bond_pos = [(n_elig + k, share) for k, share in enumerate(bonds.values())]

    w = np.zeros(len(assets))                      # weights held going into next month
    out = np.zeros((n_dec, 4))                     # gross, net, turnover, cost
    w_hist = np.zeros((n_dec, len(assets)))
    holdings = {}
    for i in range(n_dec):
        turnover, cost = 0.0, 0.0
        if is_rb[i]:
            # n largest candidates by market cap at t; stable sort = pandas nlargest ties
            cand = np.flatnonzero(candidates[i])
            caps = caps_all[i, cand]
            top_pos = cand[np.argsort(-caps, kind="stable")][:n] if n > 0 else cand[:0]
            target = np.zeros(len(assets))
            bond_total = 1 - miner_weight if len(top_pos) else 1.0   # no miner data yet: all in bonds
            if len(top_pos):
                if weighting == "mcap":
                    c = caps_all[i, top_pos]
                    target[top_pos] = miner_weight * c / np.nansum(c)
                else:
                    target[top_pos] = miner_weight / len(top_pos)
            for p, share in bond_pos:
                target[p] = bond_total * share
            trade = np.abs(target - w)
            turnover = float(np.nansum(trade))
            cost = float(np.nansum(trade * cost_rate))
            w = target
            # held = a positive weight (at a 0% miner share the selected miners are not bought)
            holdings[months[i]] = [eligible[j] for j in top_pos if target[j] > 0]
        r_next = r_all[i]
        gross = float(np.nansum(w * r_next))
        net = (1 - cost) * (1 + gross) * (1 - fee_pa / 12) - 1
        out[i] = gross, net, turnover, cost
        w_hist[i] = w
        # let weights drift with returns until the next rebalance
        grown = w * (1 + r_next)
        total = np.nansum(grown)
        w = grown / total if total != 0 else w

    idx = pd.DatetimeIndex(months[1:], freq=None, name="date")
    return {"returns": pd.Series(out[:, 1], index=idx, name="Strategy"),
            "gross": pd.Series(out[:, 0], index=idx, name="gross"),
            "turnover": pd.Series(out[:, 2], index=idx, name="turnover"),
            "cost": pd.Series(out[:, 3], index=idx, name="cost"),
            "weights": pd.DataFrame(w_hist, index=idx, columns=assets), "holdings": holdings}


def mix_returns(r: pd.DataFrame, weights: dict, freq: str = "Q", rf: pd.Series | None = None) -> pd.Series:
    """Monthly returns of a fixed-weight mix, reset to its weights on the same month-ends as
    the strategy (rebalance_dates) and drifting with returns in between; no costs.

    rf: a component's missing month inside its history (a data gap) earns the T-bill rate, as a held
    asset does in the strategy; months before a component starts or after it ends stay blank."""
    cols = list(weights)
    target = np.array([weights[c] for c in cols], dtype=float)
    comp = r[cols]
    if rf is not None:
        gap = comp.isna() & comp.ffill().notna() & comp.bfill().notna()
        comp = comp.mask(gap, pd.DataFrame({c: rf.reindex(comp.index) for c in cols}))
    R = comp.to_numpy(dtype=float)
    reset_months = {"M": range(1, 13), "Q": (3, 6, 9, 12), "A": (12,)}[freq]
    reset = r.index.month.isin(reset_months)       # weights reset after these month-ends
    w, out = target.copy(), np.full(len(r), np.nan)
    for i in range(len(r)):
        if i > 0 and reset[i - 1]:
            w = target.copy()
        if np.isnan(R[i]).any():
            continue
        out[i] = w @ R[i]
        grown = w * (1 + R[i])
        w = grown / grown.sum()
    return pd.Series(out, index=r.index)


BENCH_FREQ = "Q"   # benchmark mixes rebalance on the same schedule as the strategy (quarterly)


def benchmarks(data: dict, index: pd.DatetimeIndex, freq: str = BENCH_FREQ) -> pd.DataFrame:
    """Monthly returns of the comparison portfolios. Mixes are rebalanced at `freq` (same
    month-ends as the strategy), with no costs; single ETFs are held as they are."""
    r = data["returns"].reindex(index)
    rf = data["rf"].reindex(index) if "rf" in data else None    # fills a component's data gaps
    out = pd.DataFrame({
        PRIMARY_BENCH: mix_returns(r, {"GDX": 0.4, "IEF": 0.6}, freq, rf),
        "GDX (VanEck Gold Miners)": r["GDX"],
        "Gold (GLD; LBMA gold before 2004)": r["GLD"],
        "60/40 ACWI/AGG": mix_returns(r, {"ACWI": 0.6, "AGG": 0.4}, freq, rf),
        "40/60 ACWI/AGG": mix_returns(r, {"ACWI": 0.4, "AGG": 0.6}, freq, rf),
        "100% IEF": r["IEF"],
    })
    for label, name in COMPARATORS.items():       # peer funds, when their data is loaded
        if label in r.columns and r[label].notna().any():
            out[name] = r[label]
    return out


STUDY_IN_START = "2010-01-01"   # parameter study: designs are ranked on 2010-2017 (the study's
STUDY_SPLIT = "2017-12-31"      # original Yahoo-era setup), checked from 2018 to END and on 2000-2009


def param_study(data: dict, grid: dict | None = None, split: str = STUDY_SPLIT,
                in_start: str = STUDY_IN_START, benchmark: str = PRIMARY_BENCH, **fixed) -> pd.DataFrame:
    """Backtest every combination of the design choices in `grid` (720 by default).

    grid: replaces the values of any of the default dimensions below (the others keep
    their defaults). fixed: other backtest settings shared by all runs (bond, freq,
    costs, fee). benchmark: a column of `benchmarks()` for alpha and its t-stat (only those two
    measures depend on it). For each run: Sharpe ratio, return, volatility, max drawdown, alpha
    and alpha t-stat over four periods (column suffix):
      full  the whole sample;
      in    in-sample, in_start <= date <= split (2010-2017): the ranking period;
      out   out-of-sample after the split (2018 to the end of the data);
      pre   out-of-sample before in_start (2000-2009; Morningstar data only, NaN when the
            data start later, e.g. Yahoo from 2010).
    rank_in: 1 = highest in-sample Sharpe ratio.
    """
    import itertools

    default = {
        "miner_weight": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
        "n": [5, 8, 10, 12, 15],
        "weighting": ["equal", "mcap"],
        "markets": ["developed", "all"],
        "include_silver": [True, False],
        "include_royalty": [True, False],
    }
    measures = {"sharpe": "Sharpe ratio", "cagr": "CAGR", "ann_vol": "Ann. volatility",
                "max_dd": "Max drawdown", "alpha": "Alpha (ann.)", "tstat": "Alpha t-stat"}
    grid = {**default, **(grid or {})}
    clash = set(grid) & set(fixed)
    if clash:
        raise ValueError(f"{sorted(clash)} given both in grid and as fixed settings")
    keys = list(grid)
    split, in_start = pd.Timestamp(split), pd.Timestamp(in_start)
    if in_start > split:
        raise ValueError("in_start must be before split")
    rows, bench, rf = [], None, None
    for combo in itertools.product(*grid.values()):
        params = dict(zip(keys, combo))
        r = backtest(data, **params, **fixed)["returns"]
        if bench is None or not bench.index.equals(r.index):
            all_bench = benchmarks(data, r.index, fixed.get("freq", BENCH_FREQ))
            if benchmark not in all_bench.columns:
                raise ValueError(f"unknown benchmark {benchmark!r}; choose from {list(all_bench.columns)}")
            bench = all_bench[benchmark]
            rf = data["rf"].reindex(r.index)
            idx = r.index
            periods = {"full": np.ones(len(r), dtype=bool),
                       "in": np.asarray((idx >= in_start) & (idx <= split)),
                       "out": np.asarray(idx > split),
                       "pre": np.asarray(idx < in_start)}
        row = dict(params)
        for p, mask in periods.items():
            if mask.sum() < 12:                    # under a year of data (e.g. no 2000s in Yahoo data)
                row.update({f"{k}_{p}": np.nan for k in measures})
                continue
            m = metrics(r[mask], bench[mask], rf[mask])
            row.update({f"{k}_{p}": m[name] for k, name in measures.items()})
        rows.append(row)
    out = pd.DataFrame(rows)
    out["rank_in"] = out["sharpe_in"].rank(ascending=False, method="first", na_option="bottom").astype(int)
    return out


def above_median_both(study: pd.DataFrame, metric: str = "sharpe",
                      periods: tuple[str, ...] = ("in", "out")) -> pd.DataFrame:
    """Designs of a param_study ranked in the better half in EVERY one of `periods`.

    metric: "sharpe", "tstat" (alpha t-stat), "alpha", ... (higher = better). periods: column
    suffixes, e.g. ("in", "out") or ("in", "out", "pre"). Adds rank_<period> on that metric
    (1 = best) and worst_rank = the worst of them; sorted by it, then rank_in. Choosing among
    these designs uses the out-of-sample periods too, so they are no longer out-of-sample tests.
    """
    s = study.copy()
    for p in periods:
        s[f"rank_{p}"] = s[f"{metric}_{p}"].rank(ascending=False, method="first", na_option="bottom").astype(int)
    ranks = [f"rank_{p}" for p in periods]
    both = s[(s[ranks] <= len(s) / 2).all(axis=1)]
    both = both.assign(worst_rank=both[ranks].max(axis=1))
    return both.sort_values(["worst_rank", ranks[0]])


# --------------------------------------------------------------------------------------
# Performance measures
# --------------------------------------------------------------------------------------
def _ols_alpha(y: np.ndarray, x: np.ndarray) -> tuple[float, float, float]:
    """OLS of y on a constant and x: (intercept, slope, t-stat of the intercept)."""
    n = len(y)
    xm, ym = x.mean(), y.mean()
    sxx = ((x - xm) ** 2).sum()
    if n < 3 or sxx == 0:                          # no estimate: too few months or a flat benchmark
        return np.nan, np.nan, np.nan
    beta = ((x - xm) * (y - ym)).sum() / sxx
    alpha = ym - beta * xm
    resid = y - alpha - beta * x
    s2 = (resid ** 2).sum() / (n - 2)
    se_alpha = np.sqrt(s2 * (1 / n + xm ** 2 / sxx))
    return alpha, beta, (alpha / se_alpha if se_alpha > 0 else np.nan)


def metrics(r: pd.Series, bench: pd.Series, rf: pd.Series) -> dict:
    """Annualized measures from monthly returns (months where r, bench and rf all exist).

    CAGR = compound annual growth rate (what $1 actually grew at). Mean return = mean
    monthly return x12 (arithmetic; higher than CAGR for volatile series). Volatility x
    sqrt(12). Sharpe = annualized mean excess return / annualized volatility of excess
    returns. Alpha and beta from OLS of excess returns on benchmark excess returns (alpha
    x12; beta NOT annualized; t-stat with the usual OLS standard error). Information
    ratio = annualized mean active return / annualized tracking error (active = r - bench).
    Max drawdown counts from the opening value of 1, so a fall in the first month is included.
    With fewer than 3 shared months nothing can be estimated: every measure is NaN.
    """
    df = pd.concat({"r": r, "b": bench, "rf": rf}, axis=1, sort=True).dropna()
    if len(df) < 3:
        return {**dict.fromkeys(METRIC_NAMES, np.nan), "Months": len(df)}
    ex, bx = df["r"] - df["rf"], df["b"] - df["rf"]
    active = df["r"] - df["b"]
    te = active.std() * np.sqrt(12)
    same = bool((active.abs() < 1e-12).all())      # the series is the benchmark itself
    alpha, beta, t_alpha = (0.0, 1.0, np.nan) if same else _ols_alpha(ex.to_numpy(), bx.to_numpy())
    wealth = (1 + df["r"]).cumprod()
    return {
        "CAGR": wealth.iloc[-1] ** (12 / len(df)) - 1,
        "Mean return (ann.)": df["r"].mean() * 12,
        "Ann. volatility": df["r"].std() * np.sqrt(12),
        "Sharpe ratio": ex.mean() * 12 / (ex.std() * np.sqrt(12)),
        "Alpha (ann.)": alpha * 12,
        "Alpha t-stat": t_alpha,
        "Beta": beta,
        "Tracking error": te,
        "Information ratio": active.mean() * 12 / te if te > 1e-12 else np.nan,   # a constant gap has none
        "Max drawdown": max_drawdown(df["r"]),
        "Months": len(df),
    }


METRIC_NAMES = ("CAGR", "Mean return (ann.)", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat",
                "Beta", "Tracking error", "Information ratio", "Max drawdown")


def max_drawdown(r: pd.Series) -> float:
    """Deepest fall from a previous peak, starting from an opening value of 1 (as in the drawdown chart)."""
    wealth = np.concatenate([[1.0], (1 + r.dropna()).cumprod().to_numpy()])
    return float((wealth / np.maximum.accumulate(wealth) - 1).min())


def t_critical(months: int, level: float = 0.05, tests: int = 1, two_sided: bool = True) -> float:
    """Exact Student-t cut-off for an alpha t-stat from `months` monthly observations (months - 2 degrees of
    freedom). tests > 1 applies the Bonferroni correction (level / tests)."""
    from scipy import stats
    if months < 3:
        return np.nan
    p = level / tests
    return float(stats.t.ppf(1 - p / 2 if two_sided else 1 - p, months - 2))


def extra_metrics(r: pd.Series, bench: pd.Series, rf: pd.Series) -> dict:
    """Additional risk/return measures (monthly data).

    Sortino = annualized mean excess return / annualized
    downside deviation (excess returns below 0). Calmar = CAGR / |max drawdown|. Up/down
    capture = mean return in months the benchmark rose/fell / benchmark's mean in those
    months. VaR 95% = 5th percentile of monthly returns (historical).
    """
    df = pd.concat({"r": r, "b": bench, "rf": rf}, axis=1, sort=True).dropna()
    if len(df) < 3:
        return dict.fromkeys(EXTRA_NAMES, np.nan)
    ex = df["r"] - df["rf"]
    downside = np.sqrt((np.minimum(ex, 0) ** 2).mean()) * np.sqrt(12)
    wealth = (1 + df["r"]).cumprod()
    mdd = max_drawdown(df["r"])                    # from the opening value of 1, as in metrics()
    cagr = wealth.iloc[-1] ** (12 / len(df)) - 1
    up, down = df["b"] > 0, df["b"] < 0
    return {
        "Sortino ratio": ex.mean() * 12 / downside if downside > 0 else np.nan,
        "Calmar ratio": cagr / abs(mdd) if mdd < 0 else np.nan,
        "Downside deviation": downside,
        "Best month": df["r"].max(),
        "Worst month": df["r"].min(),
        "% positive months": (df["r"] > 0).mean(),
        "VaR 95% (monthly)": df["r"].quantile(0.05),
        "Skewness": df["r"].skew(),
        "Excess kurtosis": df["r"].kurt(),
        "Correlation": df["r"].corr(df["b"]),
        "Up capture": df.loc[up, "r"].mean() / df.loc[up, "b"].mean() if up.any() else np.nan,
        "Down capture": df.loc[down, "r"].mean() / df.loc[down, "b"].mean() if down.any() else np.nan,
    }


EXTRA_NAMES = ("Sortino ratio", "Calmar ratio", "Downside deviation", "Best month", "Worst month",
               "% positive months", "VaR 95% (monthly)", "Skewness", "Excess kurtosis", "Correlation",
               "Up capture", "Down capture")


def performance_table(series: pd.DataFrame, bench: pd.Series, rf: pd.Series,
                      extended: bool = False) -> pd.DataFrame:
    """One row per return series, all measured against the same benchmark."""
    rows = {}
    for c in series.columns:
        m = metrics(series[c], bench, rf)
        if extended:
            m.update(extra_metrics(series[c], bench, rf))
        rows[c] = m
    return pd.DataFrame(rows).T


def cumulative(series: pd.DataFrame) -> pd.DataFrame:
    """Growth of 1, starting at 1 one month before each series' first return (blank before)."""
    wealth = (1 + series).cumprod()                # NaN months stay blank
    start = wealth.index[0] - pd.offsets.MonthEnd(1)
    out = pd.concat([pd.DataFrame(1.0, index=[start], columns=series.columns), wealth])
    for c in series.columns:                       # a series that starts later starts at 1 then
        first = series[c].first_valid_index()
        if first is not None and first != series.index[0]:
            pos = out.index.get_loc(first)
            out.iloc[:pos - 1, out.columns.get_loc(c)] = np.nan
            out.iloc[pos - 1, out.columns.get_loc(c)] = 1.0
    return out


def trailing_returns(series: pd.DataFrame, asof: pd.Timestamp | None = None) -> pd.DataFrame:
    """YTD, 1Y, 3Y, 5Y, 10Y and since inception (ITD) to `asof`; >1 year annualized.

    A window needs a return in every month (else blank); ITD runs from each series' own
    first return and is annualized over the months it actually has."""
    asof = series.index[-1] if asof is None else asof
    s = series.loc[:asof]
    out = {}
    windows = {"YTD": int(asof.month), "1Y": 12, "3Y": 36, "5Y": 60, "10Y": 120}
    for name, months in windows.items():
        if months > len(s):
            out[name] = pd.Series(np.nan, index=s.columns)
            continue
        growth = (1 + s.iloc[-months:]).prod(min_count=months)
        out[name] = growth ** (12 / months) - 1 if (months > 12 and name != "YTD") else growth - 1
    n = s.notna().sum()
    growth = (1 + s).prod()
    out["ITD"] = (growth ** (12 / n) - 1).where(n > 12, growth - 1)
    return pd.DataFrame(out)


def calendar_returns(series: pd.DataFrame) -> pd.DataFrame:
    """Compounded return per calendar year (rows = years). A partial first or last year
    is the return over the months available."""
    return (1 + series).groupby(series.index.year).prod(min_count=1) - 1


def drawdown_series(series: pd.DataFrame) -> pd.DataFrame:
    """Drawdown from the previous peak, starting from 1 (so the first month can be a drawdown)."""
    wealth = cumulative(series)
    return wealth / wealth.cummax() - 1


def drawdown_episodes(r: pd.Series, top: int | None = 5) -> pd.DataFrame:
    """Peak-to-recovery drawdown episodes, deepest first.

    Peak = last high before the fall; Trough = lowest point; Recovery = first month-end
    back at or above the peak (blank if not yet recovered). A series that starts late (a peer fund)
    starts from 1 the month before its first return; months without a return are skipped, so no
    peak, trough or recovery is placed on an unobserved month.
    """
    first = r.first_valid_index()
    r = r.loc[first:] if first is not None else r.iloc[:0]
    wealth = cumulative(r.to_frame("x"))["x"] if len(r) else pd.Series(dtype=float)
    if len(wealth) < 2:
        wealth = pd.Series(dtype=float)
    peak_val, peak_date = (wealth.iloc[0], wealth.index[0]) if len(wealth) else (np.nan, pd.NaT)
    episodes, cur = [], None
    for d, v in wealth.iloc[1:].items():
        if pd.isna(v):                             # no return this month: nothing observed
            continue
        if v >= peak_val:
            if cur is not None:
                cur["Recovery"] = d
                episodes.append(cur)
                cur = None
            peak_val, peak_date = v, d
        else:
            depth = v / peak_val - 1
            if cur is None:
                cur = {"Peak": peak_date, "Trough": d, "Recovery": pd.NaT, "Depth": depth}
            elif depth < cur["Depth"]:
                cur["Trough"], cur["Depth"] = d, depth
    if cur is not None:
        episodes.append(cur)
    if not episodes:
        return pd.DataFrame(columns=["Peak", "Trough", "Recovery", "Depth", "Months down",
                                     "Months to recover", "Total months"])
    ep = pd.DataFrame(episodes)

    def months(a, b):
        return (b.year - a.year) * 12 + (b.month - a.month)
    ep["Months down"] = [months(p, t) for p, t in zip(ep["Peak"], ep["Trough"])]
    ep["Months to recover"] = [months(t, rc) if pd.notna(rc) else np.nan
                               for t, rc in zip(ep["Trough"], ep["Recovery"])]
    ep["Total months"] = [months(p, rc) if pd.notna(rc) else np.nan
                          for p, rc in zip(ep["Peak"], ep["Recovery"])]
    ep = ep.sort_values("Depth").reset_index(drop=True)
    return ep.head(top) if top else ep
