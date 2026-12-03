"""Gold-miner / Treasury strategy: the data, the ranking, the backtest and the performance numbers.

This one file is the single source of truth. The Streamlit app imports it, and build_notebook.py pastes it
unchanged into the notebook (spread over four consecutive code cells, cut at the section banners "Data",
"Strategy" and "Performance measures"), so the app and the notebook always compute the same numbers.

The strategy in one paragraph (default settings): at the end of each quarter we look at the largest gold and
silver mining companies (the kind of companies held by the GDX fund) that have their headquarters in a
developed country, take the N largest by market cap, and split the "miner share" of the portfolio equally
between them. The rest of the portfolio is put in iShares US Treasury bond ETFs (funds that hold US government
bonds).

Words used in this file:
  market cap     share price x number of shares: the value of a company on the stock market. Used to rank size.
  point-in-time  only information that was known on that date is used, never anything from the future.
  ETF            a fund that trades on the stock exchange like a share.
  Morningstar    the main data source: month-end market caps and returns taken from a Morningstar Direct export.
  Yahoo          a free data source, used for a second, API-only check of the results (market cap there =
                 price adjusted for splits x the latest share count).
"""
from __future__ import annotations

# Python's standard tools: reading text and files, the operating system, text patterns, pausing, warnings.
import io
import os
import re
import time
import warnings
from pathlib import Path

# Outside tools: numbers (numpy), tables (pandas), web downloads (requests), Yahoo Finance data (yfinance).
import numpy as np
import pandas as pd
import requests
import yfinance as yf

# pandas and yfinance announce changes planned for future versions; these notices do not affect the
# results and would only clutter the output.
warnings.filterwarnings("ignore", category=FutureWarning)

# --------------------------------------------------------------------------------------
# Parameters
# --------------------------------------------------------------------------------------
# --- The sample period ----------------------------------------------------------------------------------------
# Rankings are made on the last day of a month and earn the NEXT month's return. So the first ranking is on
# 2000-01-31 (the Morningstar export starts in January 2000) and the first return is February 2000.
START = "2000-02-01"   # main sample (Morningstar)
END = "2026-10-31"     # last full month-end available
# Free Yahoo data is not credible before 2010 (share counts, ETFs), so the Yahoo replication cannot start earlier.
# YAHOO_START is the same date: the start used for the API-only (Yahoo) replication.
YAHOO_EARLIEST = "2010-01-01"
YAHOO_START = YAHOO_EARLIEST

# --- The candidate companies ----------------------------------------------------------------------------------
# UNIVERSE is our own list of candidate companies, one row per company, built in pieces and joined into one
# table further down: gold miners and royalty companies that Yahoo has data for, silver miners that Yahoo has
# data for, then gold and silver companies that only Morningstar has (see below). The Yahoo replication picks
# only from this list. With Morningstar data the candidates are read from the export instead (see "Morningstar
# export" below), and this table supplies the settings (name, HQ country, currency, royalty, metal) of the
# companies that are on it.
# Columns of the final table:
#   ticker     the short code of the share on the stock exchange (this is the row label)
#   name       company name
#   country    country of the headquarters, not of the mines (mine locations are only noted in comments)
#   currency   currency of the price series we use: USD where the company has a US listing (or ADR),
#              otherwise its home exchange, converted to US dollars with the table FX_TICKERS below
#   royalty    True for royalty / streaming companies: instead of running mines they pay for a share of
#              a mine's output, so they have lower costs and less operating risk
#   metal      "gold" or "silver" (what the company mainly earns from)
#   yahoo      True if Yahoo has the price history (so the Yahoo replication may use it)
#   developed  True if the headquarters country is on the developed-market list (see DEVELOPED_HQ below)
# The list follows GDX's eligibility rule: gold and silver miners and royalty/streaming companies (most
# revenue from gold and silver, or projects that will be).
# "New listing": only a candidate once it has a price history. "Developer": a company with no mine in production yet.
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
        ("2259.HK", "Zijin Gold International",    "Hong Kong",     "HKD", False),   # new listing, Sep-2025
        ("WPM",     "Wheaton Precious Metals",     "Canada",        "USD", True),
        ("FNV",     "Franco-Nevada",               "Canada",        "USD", True),
        ("RGLD",    "Royal Gold",                  "United States", "USD", True),
        ("OR",      "OR Royalties",                "Canada",        "USD", True),
        ("TFPM",    "Triple Flag Precious Metals", "Canada",        "USD", True),
        ("NG",      "Novagold Resources",          "Canada",        "USD", False),   # developer: no mine yet
        ("SA",      "Seabridge Gold",              "Canada",        "USD", False),   # developer: no mine yet
    ],
    columns=["ticker", "name", "country", "currency", "royalty"],
).set_index("ticker").assign(metal="gold")

# Silver miners: for most of the sample silver is their main source of revenue.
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

# Companies that are in the Morningstar export but have no Yahoo history: they were bought out or merged
# during the sample, or Yahoo does not have them. They can only be chosen when Morningstar is the data source.
# Survivorship bias: if only companies that still exist today are used, results look better than they really
# were, because the ones that were bought out or failed are missing. Including these companies avoids that.
# The yahoo column is False for them.
MORNINGSTAR_ONLY = pd.DataFrame(
    [   # currency = where an investor would trade it ("USD" = US listing or ADR, else local)
        # the comment at the end of a row says who bought the company and when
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
        ("POLY",   "Polymetal (Solidcore)",    "Jersey",         "GBp", False),   # run from Russia/Kazakhstan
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

# --- Which headquarters count as developed -------------------------------------------------------------------
# DEVELOPED_HQ: the countries MSCI (an index provider) calls developed markets. Everything else (South
# Africa, Russia, Mexico, Peru, China, ...) counts as emerging. Polymetal is registered in Jersey but was run
# from Russia and then Kazakhstan, so it is treated as emerging (Jersey is not on the list). Hong Kong is
# developed (MSCI), so e.g. Zijin Gold International (listed 2025) is a candidate although its parent is
# mainland Chinese.
DEVELOPED_HQ = {"United States", "Canada", "United Kingdom", "Ireland", "Australia", "New Zealand",
                "Hong Kong", "Singapore", "Japan", "Israel", "Austria", "Belgium", "Denmark", "Finland",
                "France", "Germany", "Italy", "Netherlands", "Norway", "Portugal", "Spain", "Sweden",
                "Switzerland"}
# True where the headquarters country is on that list (the date rule below is applied later, in the strategy).
UNIVERSE["developed"] = UNIVERSE["country"].isin(DEVELOPED_HQ)
# DEVELOPED_FROM: exceptions by date. AngloGold ("AU") moved its HQ from Johannesburg to the US/UK in
# September 2023, so it only counts as developed from that month-end on.
DEVELOPED_FROM = {"AU": "2023-09-30"}
# MARKETS: the default filter. "developed" keeps only developed-market HQs; "all" keeps every company.
MARKETS = "developed"

# --- Currency conversion --------------------------------------------------------------------------------------
# FX_TICKERS: for each non-dollar currency (our currency code), the Yahoo code of its exchange rate: US dollars
# per one unit of that currency. USD needs no entry. RUB is only needed for Polyus.
# FX_SCALE: London shares are quoted in pence (GBp) and 100 pence = 1 pound, so those prices are multiplied
# by 0.01 (divided by 100) before the pound exchange rate is applied.
FX_TICKERS = {"AUD": "AUDUSD=X", "CAD": "CADUSD=X", "RUB": "RUBUSD=X", "GBp": "GBPUSD=X", "MXN": "MXNUSD=X",
              "HKD": "HKDUSD=X"}
FX_SCALE = {"GBp": 0.01}

# --- Shares that could not be sold ----------------------------------------------------------------------------
# WRITE_OFFS: ticker -> the month-end at which the holding is written off. These are holdings a foreign investor
# lost access to. The month ending on that date earns -100% (the position is written down to zero; MSCI removed
# Russian stocks at an effectively zero price in March 2022) and the stock is no longer a candidate from then on.
WRITE_OFFS = {"PLZL.ME": "2022-02-28"}

# --- The bond funds and benchmarks ---------------------------------------------------------------------------
# BOND_ETFS: the iShares ETFs that hold US Treasury bonds, one per range of maturity (years until the bonds are
# repaid). The longer the maturity, the more the price moves when interest rates change. The default is IEF.
BOND_ETFS = {
    "SHY": "iShares 1-3 Year Treasury Bond",
    "IEI": "iShares 3-7 Year Treasury Bond",
    "IEF": "iShares 7-10 Year Treasury Bond",
    "TLH": "iShares 10-20 Year Treasury Bond",
    "TLT": "iShares 20+ Year Treasury Bond",
}
# BENCH_TICKERS: funds used as yardsticks: GDX (gold miners), GLD (physical gold), ACWI (global equities,
# iShares MSCI ACWI) and AGG (the broad US bond market).
BENCH_TICKERS = ["GDX", "GLD", "ACWI", "AGG"]
# RF_TICKER: the 13-week US Treasury bill yield (% per year). It is the "risk-free" return, what an investor
# earns with almost no risk, and is used in ratios such as the Sharpe ratio (return per unit of risk).
RF_TICKER = "^IRX"
# PRIMARY_BENCH: the label of the main benchmark, a plain mix of 40% GDX and 60% IEF (the strategy's own
# weights). It must match the mix built in the function `benchmarks`.
PRIMARY_BENCH = "40% GDX / 60% IEF"

# --- Trading costs ------------------------------------------------------------------------------------------
# COSTS_BPS: one-way trading costs in "bps" (basis points: 1 bp = 0.01%) of the amount traded, "one-way" meaning
# charged on every purchase and every sale. They are institutional estimates of commission + half-spread
# (half the gap between the price you pay and the price you receive):
#   us    US-listed large caps
#   intl  non-US shares (wider spreads, local-market access, FX conversion)
#   etf   Treasury ETFs (very tight spreads)
# Market impact (the effect of our own trades on the price) is not modelled: the capacity limit keeps
# trades small (assumptions #3, #13). Benchmarks carry none.
COSTS_BPS = {"us": 5.0, "intl": 15.0, "etf": 1.0}

# --- Fund fee ---------------------------------------------------------------------------------------------------
# The fund fee covers management, custody (safekeeping), administration and audit. It is accrued monthly
# (fee/12 of assets). The numbers in FEE_CLASSES are stored as decimals per year: 0.0008 = 0.08% a year, and
# they are only the fund fee: the other costs inside the all-in label are already in the returns.
# Group decision (2026-11-28): share classes are priced ALL-IN, i.e. fund fee + the bond ETF's
# own fee inside its returns (IEF 0.15% x 60% = 0.09%) + trading costs (about 0.03% a year).
#   Institutional (headline): 0.20% all-in -> fund fee 0.08%
#   Standard: 0.30% all-in -> fund fee 0.18%, between the DIY cost of the benchmark (0.25% with UCITS ETFs,
#             0.29% with US ETFs) and the earlier 0.35%
#   Retail: 0.45% all-in -> fund fee 0.33%
# The real fund (an Irish UCITS) would hold 7-10 year US Treasuries directly, with no ETF fee layer, so it could
# charge about 0.15% for the same 0.20% all-in (assumption #14). Competitor ETFs (Morningstar, prospectus net
# expense ratio): GDX 0.51%, GDXJ 0.52%, SGDM 0.46%, RING 0.39%. Benchmark ETF returns are already net of their
# own expense ratios, and peer-fund returns are net of their fees.
FEE_CLASSES = {"Institutional (0.20% all-in)": 0.0008, "Standard (0.30% all-in)": 0.0018,
               "Retail (0.45% all-in)": 0.0033}
MGMT_FEE = FEE_CLASSES["Institutional (0.20% all-in)"]   # the headline fund fee, used unless another class is chosen

# SEC_HEADERS: the SEC (the US financial regulator) asks automated programs to say who they are when they use
# EDGAR, its free database of company filings. Only the Yahoo replication uses it, to get share counts.
# The e-mail address is a placeholder, not a real person.
SEC_HEADERS = {"User-Agent": "FM-coursework-backtest research@example.com"}

# --- Where the data comes from ---------------------------------------------------------------------------------
# DATA_SOURCE: "morningstar" (main results) = monthly returns and market caps from a Morningstar Direct
# export: every gold, silver and other precious-metals stock since 2000, including delisted ones, so the
# universe is built from the data (see "Morningstar export" below). "yahoo" = API-only replication from 2010
# (yfinance + SEC EDGAR), which cannot see acquired miners (survivorship bias).
DATA_SOURCE = "morningstar"
# MORNINGSTAR_FILES: the export, kept in the project's private GitHub repository (allowed by the instructors;
# the licence allows sharing within a small group). None = not set; otherwise one file path or a list of paths,
# inside the repository. It is a .csv converted from Direct's .xlsx by morningstar/convert_export.py:
# identical data, loads ~20x faster. (The ": str | list[str] | None" is only a label for readers and tools.)
MORNINGSTAR_FILES: str | list[str] | None = "morningstar/morningstar_monthly_v3.csv"
# REPO_RAW_URL: where the repository's raw files are served, used when the file is not found locally (e.g. in
# Colab). Private repository: a read-only access token is read from the GITHUB_TOKEN environment
# variable (in Colab: a notebook secret), never stored in the code.
REPO_RAW_URL: str | None = "https://raw.githubusercontent.com/Matos3001/2270-FM-2627T2-GroupBA/main"

# COMPARATORS: real, actively managed peer funds shown as extra comparators next to the strategy, for context
# (monthly USD total returns, net of fund fees, from Morningstar). The key is the code used in the data file,
# the value is the name shown on charts.
COMPARATORS = {"KONWAVE": "Konwave Gold Equity (B USD)"}
# COMPARATOR_CSV: the file with those returns. CSV columns: date, label, ret_pct. Skipped if not set
# (None: the app looks for its own file). A raw GitHub URL or a local path.
COMPARATOR_CSV: str | None = None

# --- Chart styles -----------------------------------------------------------------------------------------------
# One fixed style per series, shared by the Streamlit app and the notebook figures, so a line looks the same
# everywhere (colour-blind-checked palette: the strategy in blue, the benchmark in neutral ink, context series
# in distinct hues, and the traditional allocations in one grey told apart by dash pattern).
# Each entry is  name: (colour in light mode, colour in dark mode, dash style, line width, short label).
# There are two colours because the app can be viewed in light or dark mode.
SERIES = {
    "Strategy":                          ("#2A78D6", "#3987E5", "solid",    2.5,  "Strategy"),
    PRIMARY_BENCH:                       ("#3D3C39", "#C3C2B7", "solid",    2.0,  "Benchmark"),
    "GDX (VanEck Gold Miners)":          ("#E34948", "#E66767", "solid",    1.5,  "GDX"),
    "Gold (GLD; LBMA gold before 2004)": ("#EDA100", "#E09A00", "solid",    1.5,  "Gold"),
    "Konwave Gold Equity (B USD)":       ("#1BAF7A", "#199E70", "dashdot",  1.5,  "Konwave"),
    "60/40 ACWI/AGG":                    ("#898781", "#898781", "dash",     1.25, "60/40 ACWI/AGG"),
    "40/60 ACWI/AGG":                    ("#898781", "#898781", "dot",      1.25, "40/60 ACWI/AGG"),
    "100% IEF":                          ("#898781", "#898781", "longdash", 1.25, "IEF"),
}
# SERIES_ORDER: the order the lines are drawn in, and the order their colours are used.
SERIES_ORDER = list(SERIES)
# OTHER_SERIES: the style for any line not listed above (e.g. a benchmark the user picks) - same five fields
# as in SERIES. Always grey, so a surprise colour never appears.
OTHER_SERIES = ("#898781", "#898781", "dash", 1.25, None)


def log_ticks(lo: float, hi: float) -> list:
    """Choose the dollar marks on the side of a growth chart that uses a log scale.

    A log scale gives equal room to equal percentage changes, so the marks are not evenly spaced.
    lo / hi: the lowest and highest values shown on the chart.
    On long charts we use the usual marks (0.25, 0.5, ... 64). On a short period fewer than three of them
    would fall inside the chart, so we use finer, evenly spaced marks instead (the first step size that gives
    at most 6 marks).
    """
    # The usual marks that fall inside the chart.
    coarse = [0.25, 0.5, 0.75, 1, 1.5, 2, 4, 8, 16, 32, 64]
    inside = [v for v in coarse if lo <= v <= hi]
    if len(inside) >= 3:
        return inside
    # Short period: try finer and finer steps and keep the first one that gives at most 6 marks.
    # The 1e-9 is a tiny margin: it stops computer rounding from dropping a mark that sits exactly on the edge.
    for step in (0.02, 0.05, 0.1, 0.2, 0.25, 0.5):
        ticks = np.arange(np.ceil(lo / step - 1e-9) * step, hi + 1e-9, step)
        if len(ticks) <= 6:
            return [round(float(t), 2) for t in ticks]
    return inside   # no step fits: fall back to the usual marks, even if there are fewer than three


def spread_labels(ends: pd.Series, lo: float, hi: float, min_gap: float = 0.06) -> dict:
    """Decide where to write the name at the end of each line so that no two names overlap.

    ends: the final value of each line (its name is the label).
    lo / hi: bottom and top of the chart axis (on a log axis, give the log10 of them).
    min_gap: the least distance between two labels, as a share of the axis height (0.06 = 6%).
    Steps: sort the lines from lowest to highest; each label goes at its line's end value, or just far enough
    above the label below it to keep the minimum distance. If this pushes the top label above the chart, every
    label is moved down by the same amount. Returns {name: position}, in axis units.
    """
    # Step 1: the least distance between two labels, in axis units (an empty axis height counts as 1).
    min_distance = min_gap * ((hi - lo) or 1.0)
    # Step 2: go from the lowest line to the highest, pushing a label up if it is too close to the one below.
    positions = {}
    previous_position = -np.inf
    for name, end_value in ends.sort_values().items():
        positions[name] = max(float(end_value), previous_position + min_distance)
        previous_position = positions[name]
    # Step 3: if the top label ended up above the chart, move all labels down together.
    shift = max(0.0, max(positions.values(), default=hi) - hi - min_distance)
    return {name: position - shift for name, position in positions.items()}


# --- Chart colours and styles -----------------------------------------------------------------------------------
# SEMANTIC: colours for text, lines and signs, once for light mode and once for dark mode.
#   pos / neg = gain (green) / loss (red)      neutral = ordinary grey
#   text, text2, muted = main, secondary and faint text
#   grid, axis, border = chart gridlines, axis lines, box outlines
#   surface = card background     track = empty part of a bar     accent = highlight blue
SEMANTIC = {"light": {"pos": "#006300", "neg": "#B42318", "neutral": "#52514E", "text": "#1B1B19",
                      "text2": "#52514E", "muted": "#6F6D66", "grid": "#ECEBE5", "axis": "#C3C2B7",
                      "border": "#E1E0D9", "surface": "#FFFFFF", "track": "#F0EFEC", "accent": "#1C5CAB"},
            "dark":  {"pos": "#3FB950", "neg": "#F97066", "neutral": "#C3C2B7", "text": "#F0EFEC",
                      "text2": "#C3C2B7", "muted": "#9C9A92", "grid": "#2A2A27", "axis": "#45453F",
                      "border": "#2E2E2B", "surface": "#1A1A19", "track": "#262624", "accent": "#5598E7"}}
# DIVERGING: for values that can be negative or positive (two colours meeting at a pale middle):
# orange (negative) -> pale (zero) -> blue (positive).
DIVERGING = ["#B35806", "#E3A36B", "#F0EFEC", "#86B6EF", "#2A78D6"]
# SEQUENTIAL: for values from low to high (one colour getting darker): light blue -> dark blue.
SEQUENTIAL = ["#EAF2FC", "#9EC5F4", "#5598E7", "#1C5CAB", "#0D366B"]
# MPL_RC: the look of the notebook's matplotlib figures (matplotlib is the drawing library; a plain dict, so no
# matplotlib import is needed here). Groups, in order: size and sharpness; fonts; titles; axis lines and
# gridlines; tick marks; line style and legend.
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
# This section downloads prices, the T-bill rate and the number of shares of each miner from free
# sources (Yahoo Finance and the US Securities and Exchange Commission, SEC). Market value (market cap)
# = price x number of shares, and the strategy ranks miners by market value, so the share counts matter
# as much as the prices. Free sources are messy, so share counts are cleaned with a few simple rules
# (explained at each function below).
def _month_end(df: pd.DataFrame) -> pd.DataFrame:
    """Last available observation in each calendar month, indexed by month-end.

    The strategy works with monthly data only. Each month keeps the value of its last trading day,
    labelled with the month's last calendar day.
    """
    return df.resample("ME").last()


def _yahoo_end(end: str) -> str:
    """Date to give Yahoo so that the model's last day (END) is included.

    Yahoo stops BEFORE the end date it is given, but END is the last day we want. So we ask for one day
    later (END = 31 Oct 2026 -> Yahoo is asked for 1 Nov 2026) and still get 31 Oct.
    """
    return (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")


def load_prices(tickers: list[str], start: str = START, end: str = END) -> dict[str, pd.DataFrame]:
    """Download daily prices from Yahoo and keep one price per month-end, in US dollars.

    Two price tables are returned, months down the rows and tickers across the columns:
      "close" = price adjusted for share splits only. Used for market value.
      "adj"   = price adjusted for splits AND dividends (a "total return" price). Used for returns.
    Stocks listed in another currency are converted to dollars with Yahoo's month-end exchange rates, so
    returns are what a US investor earned (the share's move and the currency's move combined).
    """
    # Step 1: download daily prices (plus exchange rates for non-dollar stocks), keep the last value of
    # each month. The download starts 40 days before START so that the month-end just before START has a
    # price: the first month's return is measured from it.
    fx_needed = sorted({FX_TICKERS[c] for t, c in UNIVERSE["currency"].items()
                        if t in tickers and c != "USD"})
    download_from = pd.Timestamp(start) - pd.Timedelta(days=40)
    download = yf.download(tickers + fx_needed, start=download_from, end=_yahoo_end(end),
                           auto_adjust=False, progress=False, threads=True)
    close = _month_end(download["Close"])          # split-adjusted only -> for market cap
    adj_close = _month_end(download["Adj Close"])  # split + dividend adjusted -> for returns

    # Step 2: Yahoo occasionally drops a ticker from a batch download; retry those one by one so a
    # transient failure never silently changes the results. Up to three tries, waiting 2, 4 and 6
    # seconds before them.
    for attempt in range(3):
        tickers_without_data = [t for t in tickers + fx_needed if t not in close or close[t].isna().all()]
        if not tickers_without_data:
            break
        time.sleep(2 * (attempt + 1))
        for ticker in tickers_without_data:
            single_download = yf.download(ticker, start=download_from, end=_yahoo_end(end),
                                          auto_adjust=False, progress=False)
            if not single_download.empty:
                close[ticker] = _month_end(single_download["Close"]).squeeze()
                adj_close[ticker] = _month_end(single_download["Adj Close"]).squeeze()

    # Step 3: bonds, benchmarks and exchange rates are needed for every result, so stop if one is
    # missing. A missing miner only drops out of the run: warn.
    must_have = [t for t in list(BOND_ETFS) + BENCH_TICKERS + fx_needed if t in tickers + fx_needed]
    still_missing = [t for t in must_have if t not in close or close[t].isna().all()]
    if still_missing:
        raise RuntimeError(f"Yahoo returned no data for {still_missing} after retries; please re-run in a minute.")
    lost_miners = [t for t in tickers if t not in close or close[t].isna().all()]
    if lost_miners:
        warnings.warn(f"No Yahoo price data for {lost_miners}; they cannot be selected in this run.")
        for ticker in lost_miners:
            close[ticker], adj_close[ticker] = np.nan, np.nan

    # Step 4: convert non-dollar prices to dollars: price in local currency x US dollars per unit of
    # local currency = price in US dollars. FX_SCALE fixes London prices quoted in pence (GBp):
    # 100 pence = 1 pound.
    for ticker, currency in UNIVERSE["currency"].items():
        if ticker in tickers and currency != "USD":
            usd_per_local_unit = close[FX_TICKERS[currency]] * FX_SCALE.get(currency, 1.0)
            close[ticker] = close[ticker] * usd_per_local_unit
            adj_close[ticker] = adj_close[ticker] * usd_per_local_unit

    # Step 5: keep the requested tickers, and the months from the month-end just before START (its price
    # starts the first month's return); drop anything earlier.
    close, adj_close = close[tickers], adj_close[tickers]
    inside_period = close.index >= pd.Timestamp(start) - pd.offsets.MonthEnd(1)
    return {"close": close.loc[inside_period], "adj": adj_close.loc[inside_period]}


def _shares_yf(ticker: str, start: str, end: str) -> pd.Series:
    """Number of shares Yahoo reports for a company, on the dates Yahoo reports them (irregular dates).

    Many companies have no history on Yahoo; then an empty series is returned and the SEC is used
    instead. See _monthly_yahoo_shares.
    """
    try:
        counts = yf.Ticker(ticker).get_shares_full(start=start, end=_yahoo_end(end))
    except Exception:
        # Yahoo gives no share history for many tickers: treat that as "no data", never stop the run.
        return pd.Series(dtype=float)
    if counts is None or counts.empty:
        return pd.Series(dtype=float)
    counts.index = pd.to_datetime(counts.index).tz_localize(None)
    return counts.astype(float).sort_index()


def _split_adjust(counts: pd.Series, splits: pd.Series) -> pd.Series:
    """Put old share counts on the same footing as Yahoo's split-adjusted prices.

    A share split changes the number of shares but not the company's value. Yahoo rewrites old PRICES to
    match (after a 2-for-1 split, every earlier price is halved). To keep price x shares correct, old
    COUNTS must be rewritten the opposite way (every earlier count is doubled).
    `splits` holds Yahoo's ratios by date: 2.0 = 2-for-1, 0.2 = 1-for-5 (a consolidation).
    A count dated d is multiplied by every ratio dated after d, so price x shares is unchanged.
    (Yahoo also books some spin-offs as 'splits', e.g. Gold Fields 2013; applying them the same way
    keeps price x shares equal to the true market value.)
    """
    if counts.empty or splits.empty:
        return counts
    multiplier = pd.Series(1.0, index=counts.index)
    for split_date, ratio in splits.items():
        multiplier[counts.index < split_date] *= ratio
    return counts * multiplier


def _monthly_yahoo_shares(daily: pd.Series, splits: pd.Series) -> pd.Series:
    """One Yahoo share count per month.

    Yahoo counts are restated for splits on their own dates, THEN reduced to one value per month.
    Adjusting after the monthly step would miss a split later in the same month. The median removes
    Yahoo's occasional one-day wrong values (spikes).
    """
    if daily.empty:
        return daily
    return _split_adjust(daily, splits).resample("ME").median().dropna()


# CIK = the SEC's numeric company ID. The ticker -> CIK list is downloaded once and kept here.
_CIK_CACHE: dict[str, int] = {}


def _shares_edgar(ticker: str) -> pd.DataFrame:
    """Share counts from the SEC (the US regulator), as a table with three columns.

    Every US quarterly or annual report states the number of shares on its cover page:
      val   = the number of shares,
      as_of = the date that number describes,
      filed = the date the report was filed (published).
    The table is empty if the SEC has no data for the company (non-US companies, for example).
    See _monthly_sec_shares.
    """
    empty = pd.DataFrame(columns=["val", "as_of", "filed"])
    try:
        # 1. Look up the company's SEC id (the list is downloaded only the first time).
        if not _CIK_CACHE:
            company_list = requests.get("https://www.sec.gov/files/company_tickers.json",
                                        headers=SEC_HEADERS, timeout=30).json()
            _CIK_CACHE.update({entry["ticker"]: int(entry["cik_str"]) for entry in company_list.values()})
        cik = _CIK_CACHE.get(ticker)
        if cik is None:
            return empty
        # 2. Download all the facts the company has reported.
        company_facts = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
                                     headers=SEC_HEADERS, timeout=30).json()
        # 3. Pick "shares outstanding" from the cover page.
        reported_counts = company_facts["facts"]["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"]
    except Exception:
        return empty
    filings_table = pd.DataFrame(reported_counts)
    filed = pd.to_datetime(filings_table["filed"])
    # Some filings lack the "date described" field: then use the filing date instead.
    as_of = pd.to_datetime(filings_table["end"]) if "end" in filings_table else filed
    return pd.DataFrame({"val": filings_table["val"].astype(float), "as_of": as_of, "filed": filed})


def _monthly_sec_shares(filings: pd.DataFrame, splits: pd.Series) -> pd.Series:
    """One SEC share count per month, using only what was public at the time.

    Split adjustment uses the date the count DESCRIBES (as_of), because that is what the split changed.
    The month is then decided by the FILING date, because before that date nobody could have known the
    number. This is "point in time": at each month-end, use only information available on that date.
    If several reports are filed in a month, the latest one wins.
    """
    if filings.empty:
        return pd.Series(dtype=float)
    adjusted_counts = _split_adjust(pd.Series(filings["val"].to_numpy(), index=pd.DatetimeIndex(filings["as_of"])),
                                    splits)
    counts_by_filing_date = pd.Series(adjusted_counts.to_numpy(), index=pd.DatetimeIndex(filings["filed"]))
    return counts_by_filing_date.sort_index().resample("ME").last().dropna()


def _check_share_counts(yahoo: pd.Series, sec: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Throw out share counts that are clearly wrong, using only information known at each month-end.

    Why check at all: free data contains units mistakes and glitches. A wrong count would give a company
    a wildly wrong market value and could wrongly put it in, or out of, the top 10.

    Rule 1 (SEC): an SEC count 10x or more away from the latest earlier count of either source is
    rejected: a units error in the filing (e.g. Hecla's 2024 filings at 1,000x its real count), not a
    real change.
    Rule 2 (Yahoo): a Yahoo count must be within 0.5x-2x of the latest SEC count filed so far, or, before
    any filing, of Yahoo's own median over the past 7 months (e.g. Barrick at 54m instead of ~1.1bn is
    removed). The SEC is the reference because it is the company's own filing.
    Both references look only at the past, so the check cannot use future information.
    Returns the accepted (Yahoo, SEC) counts.
    """
    if not sec.empty:
        all_counts = pd.concat([yahoo, sec]).sort_index()
        accepted = []
        for filed, count in sec.items():
            earlier_counts = all_counts[all_counts.index < filed]
            if earlier_counts.empty:
                accepted.append(True)           # nothing earlier to compare with: accept
            else:
                accepted.append(0.1 < count / earlier_counts.iloc[-1] < 10)
        sec = sec[accepted]
    if yahoo.empty:
        return yahoo, sec
    yahoo_trailing_median = yahoo.rolling(7, min_periods=1).median()   # this month and the six before: no future
    if sec.empty:
        reference = yahoo_trailing_median
    else:
        # Spread the latest SEC count forward month by month; where no SEC count exists yet, use
        # Yahoo's own trailing median.
        reference = sec.reindex(yahoo.index.union(sec.index))
        reference = reference.sort_index().ffill()
        reference = reference.reindex(yahoo.index).fillna(yahoo_trailing_median)
    ratio = yahoo / reference
    return yahoo[(ratio > 0.5) & (ratio < 2.0)], sec


def _fill_share_counts(yahoo: pd.Series, sec: pd.Series, months: pd.DatetimeIndex,
                       listed_later: bool) -> tuple[pd.Series, pd.Series]:
    """Build one share count per month from the accepted Yahoo and SEC counts.

    Yahoo comes first, SEC fills where Yahoo has none, and the last known count is carried forward in
    between (a company's share count changes slowly).

    What happens before the first known count:
      Company already trading when the replication starts (normal case): the earliest known count is
        copied backwards. Yahoo's share history starts years later for many companies, and without a
        count the company could not be ranked at all. This uses a later number for an earlier date (a
        disclosed look-ahead), so those months are flagged.
      Company that starts trading later (listed_later=True): no count, so no market cap, until its first
        count is known: it becomes selectable then, as in the Morningstar data. Copying backwards would
        let the model buy it before the data existed.
    Returns (counts, back-filled flags) on `months`.
    """
    combined = yahoo.combine_first(sec).reindex(yahoo.index.union(sec.index).union(months)).sort_index()
    carried_forward = combined.ffill()
    if listed_later:
        # No back-fill: months before the first count stay empty and nothing is flagged.
        return carried_forward.reindex(months), pd.Series(False, index=months)
    # Back-fill: the flag marks the months that had no count before the first known one.
    return carried_forward.bfill().reindex(months), carried_forward.isna().reindex(months).fillna(False)


def load_shares(tickers: list[str], months: pd.DatetimeIndex, start: str = START, end: str = END,
                last_price_month: dict | None = None,
                first_price_month: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Number of shares of each company at each month-end, split-adjusted, point in time.

    Priority: Yahoo where it has a plausible value that month, else SEC EDGAR, else the
    last known count carried forward. Before a ticker's first known count, its earliest
    count is back-filled if it was already trading when the replication starts; the returned
    flags mark those cells (a disclosed look-ahead assumption). See _fill_share_counts.

    last_price_month: last month-end with a price, per ticker. For a stock whose Yahoo prices
    stop early (e.g. Polyus, cut off in 2022), splits after that date were never applied
    to its prices, so they are not applied to its share counts either.
    first_price_month: first month-end with a price, per ticker; a later first price than the
    replication's first month means the company listed later (no back-fill).
    Returns (counts, back-filled flags).
    """
    share_counts, backfilled_flags = {}, {}
    # Fetch Yahoo's share history from 1 January of the year before START, so the first months
    # already have a count.
    fetch_start = str(pd.Timestamp(start).year - 1) + "-01-01"
    # A stock whose last price is older than this (two months before END) has stopped trading on Yahoo.
    stale = pd.Timestamp(end) - pd.DateOffset(months=2)
    for ticker in tickers:
        # a. Splits (Yahoo).
        try:
            splits = yf.Ticker(ticker).splits
            splits.index = pd.to_datetime(splits.index).tz_localize(None)
        except Exception:
            splits = pd.Series(dtype=float)
        # b. Ignore splits after the price history ends.
        last_price_date = (last_price_month or {}).get(ticker)
        if last_price_date is not None and last_price_date < stale:   # prices stopped early
            splits = splits[splits.index <= last_price_date]
        # c. SEC counts by month.
        sec = _monthly_sec_shares(_shares_edgar(ticker), splits)
        # d. Yahoo counts by month, then check both sets.
        yahoo, sec = _check_share_counts(_monthly_yahoo_shares(_shares_yf(ticker, fetch_start, end), splits), sec)
        # e. Fill each month (back-fill or not). months[0] is the month before START and months[1] the
        # first month of the replication: a first price after that means the company listed during the
        # test (e.g. Zijin Gold, Sep 2025), so it is not back-filled.
        first_price_date = (first_price_month or {}).get(ticker)
        listed_later = first_price_date is not None and first_price_date > months[1]
        share_counts[ticker], backfilled_flags[ticker] = _fill_share_counts(yahoo, sec, months,
                                                                            listed_later=listed_later)
    return pd.DataFrame(share_counts), pd.DataFrame(backfilled_flags).fillna(False).astype(bool)


def load_rf(start: str = START, end: str = END) -> pd.Series:
    """Monthly risk-free return (the return on a safe investment: US Treasury bills).

    Yahoo gives the 13-week T-bill yield (^IRX) per YEAR in percent: /100 makes a decimal, /12 a monthly
    rate. The yield seen at the end of month t is earned during month t+1 (point in time), so the series
    is shifted one month.
    """
    # Up to four tries, waiting 2, 4 and 6 seconds between them; `else` runs when every try failed.
    for attempt in range(4):
        download = yf.download(RF_TICKER, start=pd.Timestamp(start) - pd.Timedelta(days=40), end=_yahoo_end(end),
                               auto_adjust=False, progress=False)
        if not download.empty:
            break
        time.sleep(2 * (attempt + 1))
    else:
        raise RuntimeError(f"Yahoo returned no data for {RF_TICKER} after retries; please re-run in a minute.")
    # squeeze().to_frame() makes a one-column table and .squeeze() turns it back into a single series:
    # this copes with the different column layouts of yfinance versions.
    bill_yield_percent = _month_end(download["Close"].squeeze().to_frame()).squeeze()
    return (bill_yield_percent / 100 / 12).shift(1).rename("rf")


def _finish(mcap: pd.DataFrame, rets: pd.DataFrame, months: pd.DatetimeIndex,
            universe: pd.DataFrame = UNIVERSE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Last steps shared by both data sources: full set of columns and months, then write-offs.

    Both tables get every column of the universe and every month. Then WRITE_OFFS are applied: stocks we
    lost access to (e.g. a company that stopped trading with no exit price). On the write-off date the
    stock's return is set to -100 % (we lose everything); afterwards it has no return and no market value,
    so it cannot be selected again.
    """
    mcap = mcap.reindex(index=months, columns=universe.index)
    rets = rets.reindex(index=months, columns=list(universe.index) + list(BOND_ETFS) + BENCH_TICKERS
                        + list(COMPARATORS))
    for ticker, write_off_date in WRITE_OFFS.items():    # lost access: value -> 0, then excluded
        if ticker not in mcap.columns:
            continue
        write_off = pd.Timestamp(write_off_date)
        if write_off in rets.index:               # only inside the loaded period (never adds a row)
            rets.loc[write_off, ticker] = -1.0
        rets.loc[rets.index > write_off, ticker] = np.nan
        mcap.loc[mcap.index >= write_off, ticker] = np.nan
    return mcap, rets


def _read_csv(csv: str) -> pd.DataFrame:
    """Read a table from a web link (starts with "http") or from a file on disk."""
    src = io.StringIO(requests.get(csv, timeout=60).text) if csv.startswith("http") else csv
    return pd.read_csv(src, parse_dates=["date"])


def load_comparators(csv: str, months: pd.DatetimeIndex) -> pd.DataFrame:
    """Monthly returns of the peer funds in COMPARATORS, one column per fund (columns = labels).

    The file stores percent; the returns here are decimals.
    """
    # The file has one row per fund and month: align dates to month-end, keep only the funds listed in
    # COMPARATORS, turn rows into columns and convert percent to decimals.
    df = _read_csv(csv)
    df["date"] = df["date"] + pd.offsets.MonthEnd(0)
    df = df[df["label"].isin(list(COMPARATORS))]
    return (df.pivot_table(index="date", columns="label", values="ret_pct") / 100).reindex(months)


# --- Morningstar export ---------------------------------------------------------------
# Where the data come from. We downloaded a file from Morningstar Direct: one row per security, and
# one column per month for its return ("Monthly Return 2015-03 USD", in %) and its market cap
# ("Market Cap (in Mil) - Monthly 2015-03 USD", in millions of US dollars). It holds every stock
# Morningstar classes as Gold, Silver or Other Precious Metals & Mining (including companies that
# were later taken over or delisted), plus ETFs, funds and indices. The list of candidate miners is
# rebuilt from these rows every month.
#
# SecId: Morningstar's own ID code for ONE security, that is, one share line on one stock exchange
# (stock SecIds start with "0P"; in our file fund, ETF and index SecIds start with "F" or "X"). One
# company can have several SecIds (say a Toronto line and a Frankfurt line). The tables below are the only
# hand-made inputs; each one exists to fix a known problem in the raw export:
#   - relabel:  give a SecId our own ticker or a readable label (MS_SERIES, MS_TICKERS);
#   - merge:    several SecIds of one company become one column (MS_TICKERS, MS_SAME);
#   - exclude:  drop rows that are not gold/silver miners or whose data are wrong (MS_EXCLUDE,
#               MS_MCAP_LIMIT);
#   - correct:  fill in a field the export gets wrong or lacks (MS_COUNTRY, MS_ROYALTY, MS_OTHER_PRECIOUS).

# Rows that are NOT single stocks: ETFs, mutual funds and indices. Left: Morningstar SecId. Right: the
# label used in the rest of the code.
#   SHY, IEI, IEF, TLH, TLT: US Treasury bond ETFs of increasing maturity (the bond part of the strategy);
#   AGG: broad US bond ETF;   ACWI: world stock ETF;   GLD: gold ETF;   GDX: gold-miners ETF;
#   VFISX, VFITX, VUSTX, VBMFX: old Vanguard bond funds, used as stand-ins before the ETFs existed;
#   IDX_GLD: gold price series;   IDX_ACWI_PR: MSCI ACWI price index (no dividends);
#   IDX_FTSE_GOLD: FTSE Gold Mines index (gold miners worldwide), GDX's stand-in before GDX existed;
#   IDX_UST710: Bloomberg US Treasury 7-10 Year index (the bonds IEF holds), IEF's stand-in before IEF existed;
#   KONWAVE: a gold-equity fund we compare ourselves with.
MS_SERIES = {
    "FEUSA00038": "SHY", "FOUSA069WU": "IEI", "FEUSA00039": "IEF", "FOUSA069WX": "TLH", "FEUSA0003A": "TLT",
    "FEUSA04ABS": "AGG", "FOUSA06OEZ": "ACWI", "FEUSA04AD2": "GLD", "FEUSA04AFG": "GDX",
    "FOUSA00FQN": "VFISX", "FOUSA00FQM": "VFITX", "FOUSA00FTW": "VUSTX", "FOUSA00FQH": "VBMFX",
    "FOUSA06E46": "IDX_GLD", "XIUSA000JH": "IDX_ACWI_PR", "F0GBR04H0X": "KONWAVE",
    "F00000MC1M": "IDX_FTSE_GOLD", "F00001EM5E": "IDX_UST710",
}
# Two indices are recognised by their name rather than by a SecId (they were added to the export by a name
# search; see morningstar/EXPORT_INSTRUCTIONS.md).
MS_SERIES_BY_NAME = {"MSCI ACWI NR USD": "IDX_ACWI", "MSCI ACWI GR USD": "IDX_ACWI_GR"}
# Risk-free rate: a 3-month US Treasury-bill total-return index row in the export (any index whose
# name matches this pattern), used as the monthly risk-free return. Without it the 13-week T-bill
# yield is downloaded from Yahoo Finance. (T-bill: short-term US government debt; its return is our
# risk-free rate.)
MS_TBILL_PATTERN = (r"(?:3\s?M|3[- ]Mon).*(?:T-?Bill|Trsy Bill|Treasury Bill)"
                    r"|(?:T-?Bill|Treasury Bill).*(?:3\s?M|3[- ]Mon)")

# Companies we already know by ticker (SecId -> our ticker). Through this table they keep the settings we
# gave them in our own list (royalty or not, silver, HQ country, trading currency, AngloGold's HQ move,
# write-offs).
# A ticker may appear twice (e.g. "GG"): two share lines of the SAME company. ORDER MATTERS: the line listed
# first has priority, and a later line is only used for months the first has no data. We list the
# home-exchange line first where the main export picked a secondary line. Do not re-sort this table.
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
    # Further share lines of companies above; each only fills months its company's first line lacks.
    "0P000000FX": "AU",                       # AngloGold Ashanti, old ADR (2000-2023)
    "0P0000035H": "KGC",                      # Kinross Gold, NYSE line
    "0P000093GS": "PLZL.ME", "0P0001B7AP": "PLZL.ME", "0P0001B8EW": "PLZL.ME",   # Polyus DRs: returns, no caps
    "0P000093JZ": "POLY", "0P0000Q4RS": "POLY",                                  # Polymetal DRs: 2007-2012 only
}
# Same idea for companies we do not track by ticker: a secondary share line (Frankfurt, Stuttgart, OTC...)
# is mapped to the company's home-exchange line, taken from the supplementary export.
# Format: {secondary SecId: primary SecId}. Both end up in ONE column named after the primary line; the
# primary's data win, the secondary only fills months the primary lacks.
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

# Morningstar's "Other Precious Metals & Mining" group also holds platinum, diamond, titanium, copper and
# rare-earth companies. Only the gold and silver names below are kept (each reached a market cap of about
# $1bn at some point, so it could matter for the strategy), besides those already in our own list.
# SecId -> main metal.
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
# Royalty / streaming companies (they own a share of other miners' output instead of running mines) that are
# not in our own list. These get royalty = True, which the strategy's "royalty" choice then uses.
# Companies, in order: AuRico (Stuttgart line), Versamet, Metalla (these three are also in
# MS_OTHER_PRECIOUS above); then Elemental and Gold Wheaton; Gold Royalty and Euro Ressources; and last
# AuRico (TSX line) and Nomad (TSX and Frankfurt lines).
MS_ROYALTY = {"0P0000BCRK", "0P0001VD65", "0P0000N9FE", "0P0001KF60", "0P0000J06O",
              "0P0001LWHN", "0P0000C5X6",
              "0P0000682F", "0P0001K0ZG", "0P0001KFIU"}

# Rows dropped completely, each with its reason (the reasons are shown in the notebook):
#   - duplicate share lines that carry the parent's whole market cap (would count one company twice);
#   - businesses that are not gold or silver mining;
#   - penny stocks with impossible market caps (tens of billions for a company worth a few million). Each was
#     found by comparing the reported market cap with last month's market cap grown by this month's return.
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
# Market-cap ceilings for companies whose database values are clearly wrong. Format:
#   SecId: (ceiling in USD millions, last date the ceiling applies or None = always).
# Any month-end above the ceiling is blanked, so the company cannot be picked on that bad number.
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
    """Find a data file and return its path or web address.

    Order: a web address is used as given; else a copy next to the notebook (the current folder) or next
    to this code; else the file in our GitHub repository (via REPO_RAW_URL)."""
    if path.startswith("http"):
        return path
    # `__file__` (this file's own location) does not exist in Colab, hence the default ".".
    here = Path(globals().get("__file__", ".")).resolve().parent
    for base in (Path.cwd(), here):
        if (base / path).exists():
            return str(base / path)
    if REPO_RAW_URL:
        return REPO_RAW_URL.rstrip("/") + "/" + path.replace("\\", "/")
    raise FileNotFoundError(f"{path} not found locally and REPO_RAW_URL is not set")


# The token used below is a password for our private GitHub repository. It is sent ONLY to these three
# GitHub addresses, so it can never leak to any other website.
GITHUB_HOSTS = {"raw.githubusercontent.com", "github.com", "api.github.com"}


def _read_table(path: str) -> pd.DataFrame:
    """Read a .xlsx or .csv file from a local path or a web address and return it as a table.

    If the address is in our private GitHub repository, a personal access token (a GitHub password) is read
    from the environment variable GITHUB_TOKEN and sent with the request. The token is sent only over HTTPS
    and only to GitHub's own hosts (GITHUB_HOSTS), never to any other address."""
    # Step 1: find the file. Step 2: download it if it is a web address. Step 3: read it as Excel or CSV.
    path = _resolve(path)
    if path.startswith("http"):
        from urllib.parse import urlparse
        token = os.environ.get("GITHUB_TOKEN")
        parsed_url = urlparse(path)
        to_github = parsed_url.scheme == "https" and parsed_url.hostname in GITHUB_HOSTS
        headers = {"Authorization": f"token {token}"} if token and to_github else {}
        response = requests.get(path, headers=headers, timeout=120)
        if response.status_code == 404 and not token:
            raise PermissionError("The repository is private: set the GITHUB_TOKEN secret (see Section 1).")
        response.raise_for_status()
        file_or_bytes = io.BytesIO(response.content)
    else:
        file_or_bytes = path
    # Ignore any "?query" part of a web address, then look at the file ending.
    if path.lower().split("?")[0].endswith((".xlsx", ".xls")):
        return pd.read_excel(file_or_bytes)
    return pd.read_csv(file_or_bytes)


def _merge_repeated_secids(raw: pd.DataFrame) -> pd.DataFrame:
    """Make sure each SecId appears once, even when several export files list the same security.

    A supplementary file may repeat some companies. The files are combined cell by cell: for every field and
    month the LATEST file's value is used when it has one; otherwise the earlier file's value is kept. A
    partial supplement therefore never erases history. If two files give different values for the same cell,
    the later one wins and a warning gives the number of cells."""
    if not raw["SecId"].duplicated().any():
        return raw
    repeated_rows = raw[raw["SecId"].duplicated(keep=False)]
    data_columns = [c for c in raw.columns if str(c).startswith(("Monthly Return", "Market Cap"))]
    numeric_values = repeated_rows[["SecId"] + data_columns].copy()
    numeric_values[data_columns] = numeric_values[data_columns].apply(pd.to_numeric, errors="coerce")
    n_differing_cells = int((numeric_values.groupby("SecId")[data_columns].nunique() > 1).to_numpy().sum())
    if n_differing_cells:
        warnings.warn(f"{n_differing_cells} monthly value(s) differ between export files for the same security; "
                      "the later file's values are used.")
    # For each SecId, `last()` takes the last non-missing value of each field, that is, the latest file's
    # value where it has one and the earlier file's value otherwise.
    merged = raw.groupby("SecId", sort=False, as_index=False).last()
    return merged[raw.columns]


def _ms_delisting_month_ends(info: pd.DataFrame, order: list[str], labels: pd.Index,
                             months: pd.DatetimeIndex) -> dict:
    """Find companies that stopped trading, and return {label: month-end of the delisting month}.

    A company counts only if EVERY one of its share lines has a delisting date inside the loaded months (the
    latest of them is used). Dates outside the loaded months (for example the placeholder 1900) are ignored.
    `order` lists the SecIds, `labels` the column label of each (same length)."""
    if "Delisting Date" not in info.columns:
        return {}
    dates = pd.to_datetime(info["Delisting Date"].reindex(order), errors="coerce")
    by_label = pd.Series(dates.to_numpy(), index=labels).groupby(level=0)
    delisting_month_end = {}
    for label, line_dates in by_label:
        if line_dates.notna().all():
            # MonthEnd(0) moves a date to the end of its own month.
            month_end = line_dates.max() + pd.offsets.MonthEnd(0)
            if month_end in months:
                delisting_month_end[label] = month_end
    return delisting_month_end


def _ms_wide(paths: str | list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read the export file(s) and return three tables.

    info: one row per SecId, with fixed facts (name, country, type, delisting date...);
    rets: monthly returns, one column per SecId, as fractions (the file has percent: 5 means 0.05);
    mcap: monthly market caps, one column per SecId, in US dollars (the file has millions)."""
    paths = [paths] if isinstance(paths, str) else list(paths)
    raw = pd.concat([_read_table(p) for p in paths], ignore_index=True)
    # Morningstar ends an export with a summary footer (a blank row, "Summary Statistics" and percentile rows),
    # which has no SecId: drop those rows.
    raw = raw[raw["SecId"].notna()]
    raw = _merge_repeated_secids(raw)
    return_cols = [c for c in raw.columns if str(c).startswith("Monthly Return")]
    mcap_cols = [c for c in raw.columns if str(c).startswith("Market Cap")]

    def month_ends_of(cols):
        # Each column name holds its month as "YYYY-MM"; turn it into that month's last day.
        return pd.to_datetime([re.search(r"\d{4}-\d{2}", c).group(0) for c in cols]) + pd.offsets.MonthEnd(0)

    def numbers_of(cols):
        # The columns as plain numbers, with months down the rows and one column per security.
        return raw[cols].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float).T

    ids = raw["SecId"].to_numpy()
    rets = pd.DataFrame(numbers_of(return_cols) / 100, index=month_ends_of(return_cols), columns=ids)
    mcap = pd.DataFrame(numbers_of(mcap_cols) * 1e6, index=month_ends_of(mcap_cols), columns=ids)
    info = raw.drop(columns=return_cols + mcap_cols).set_index("SecId")
    return info, rets.sort_index(), mcap.sort_index()


def _ms_label(sid: str) -> str:
    """Give the column name a stock gets.

    (1) our ticker if we know the SecId; (2) else its company's home-exchange SecId if it is a secondary
    line; (3) else its own SecId."""
    if sid in MS_TICKERS:
        return MS_TICKERS[sid]
    primary = MS_SAME.get(sid, sid)
    return MS_TICKERS.get(primary, primary)


def _ms_order(ids) -> list[str]:
    """Put the SecIds in order of priority: lines we know by ticker, then home-exchange lines, then the rest.

    Order matters because when two lines of one company disagree, the earlier line is used."""
    ids = list(ids)
    present = set(ids)
    primary_first = [s for s in MS_TICKERS if s in present] + [s for s in MS_SAME.values() if s in present]
    already_placed = set(primary_first)
    return primary_first + [s for s in ids if s not in already_placed]


def ms_universe(info: pd.DataFrame) -> pd.DataFrame:
    """List the candidate miners found in the export: one row per company.

    The columns are name, HQ country, trading currency, royalty flag and main metal (the same as our own
    list UNIVERSE).

    A stock is kept if Morningstar classes it as Gold or Silver, or it is on our whitelist (MS_OTHER_PRECIOUS)
    or in our own list (MS_TICKERS), and it is not in MS_EXCLUDE. Companies in our own list keep our settings;
    others get theirs from the export (HQ: the Morningstar country unless MS_COUNTRY overrides it)."""
    stocks = info[info["Investment Type"] == "Stock"]
    stocks = stocks.loc[_ms_order(stocks.index)]
    industry = stocks["Morningstar Industry"]
    is_gold_or_silver = industry.isin(["Gold", "Silver"])
    is_whitelisted = stocks.index.isin(list(MS_OTHER_PRECIOUS)) | stocks.index.isin(list(MS_TICKERS))
    is_excluded = stocks.index.isin(list(MS_EXCLUDE))
    keep_row = (is_gold_or_silver | is_whitelisted) & ~is_excluded
    rows = {}
    for sec_id, row in stocks[keep_row].iterrows():
        label = _ms_label(sec_id)
        if label in rows:
            continue
        if label in UNIVERSE.index:                        # one of ours: keep our settings
            our_row = UNIVERSE.loc[label]
            rows[label] = {"name": our_row["name"], "country": our_row["country"], "currency": our_row["currency"],
                           "royalty": bool(our_row["royalty"]), "metal": our_row["metal"]}
        else:
            default_metal = "silver" if industry[sec_id] == "Silver" else "gold"
            metal = MS_OTHER_PRECIOUS.get(sec_id, default_metal)
            if row.get("Exchange Country") == "United States":
                currency = "USD"                           # this line trades in the US
            else:
                currency = "local"
            rows[label] = {"name": row["Name"], "country": MS_COUNTRY.get(sec_id, row["Business Country"]),
                           "currency": currency, "royalty": sec_id in MS_ROYALTY, "metal": metal}
    universe = pd.DataFrame.from_dict(rows, orient="index")
    universe["developed"] = universe["country"].isin(DEVELOPED_HQ)
    universe["yahoo"] = False
    universe.index.name = "ticker"
    return universe


def load_morningstar(paths: str | list[str], start: str = START, end: str = END,
                     rf_fallback=None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Market caps (USD), monthly USD total returns and the candidate universe from the export.

    Returns (mcap, rets, universe); rets also holds the ETF / fund / index rows (with the
    pre-ETF stand-ins spliced in, see splice_proxies). Risk-free rate: the export's 3-month T-bill
    index if it covers every month, else `rf_fallback` (a Series, or a function returning one);
    it is stored in rets.attrs["rf"] and used by the GDX stand-in.
    """
    # Step 1: read the export and blank the market caps that are obvious database errors.
    raw_info, raw_rets, raw_mcap = _ms_wide(paths)
    for sid, (limit, until_date) in MS_MCAP_LIMIT.items():          # database errors (see above)
        if sid in raw_mcap.columns:
            too_big = raw_mcap[sid] > limit * 1e6
            if until_date:
                too_big &= raw_mcap.index <= pd.Timestamp(until_date)
            raw_mcap.loc[too_big, sid] = np.nan
    universe = ms_universe(raw_info)

    # Step 2: stocks, one column per label; a primary listing takes precedence over a secondary one,
    # which only fills months the primary lacks.
    sec_id_order = [s for s in _ms_order(raw_info.index) if s not in MS_EXCLUDE and _ms_label(s) in universe.index]
    labels = pd.Index([_ms_label(s) for s in sec_id_order])
    stock_rets = raw_rets[sec_id_order].T.groupby(labels, sort=False).first().T
    stock_mcap = raw_mcap[sec_id_order].T.groupby(labels, sort=False).first().T

    # Step 3: months with frozen data count as "not trading".
    # After a takeover Morningstar often keeps a market cap with no return, or a frozen line
    # (return exactly 0, market cap unchanged: the price did not move at all and the company is worth
    # exactly the same as last month, so the data feed has stopped). Such months count as "not trading": no
    # return, and no market cap, so the company cannot be selected (both known at t).
    frozen = (stock_rets == 0) & (stock_mcap == stock_mcap.shift(1))
    stock_rets = stock_rets.mask(frozen)
    stock_mcap = stock_mcap.mask(stock_rets.isna())

    # Step 4: delisting month. Delisted during the month: the month still has a (partial) return, but the
    # company no longer trades at the month-end, so that month-end's market cap is not used for selection
    # (e.g. Homestake, delisted 14 Dec 2001). A company counts as delisted only if every line has a delisting
    # date (the latest counts). Later months have no return and are already excluded above.
    # Every delisted label is a column of stock_mcap (the labels come from the same list), so no check is needed.
    gone = _ms_delisting_month_ends(raw_info, sec_id_order, labels, stock_mcap.index)
    for label, month_end in gone.items():
        stock_mcap.loc[month_end, label] = np.nan

    # Step 5: the non-stock rows (ETFs, funds, indices).
    # (a) the SecIds we know, (b) rows found by their name, (c) the 3-month T-bill index found by its name.
    export_names = raw_info["Name"].astype(str)
    benchmark_labels = {sid: label for sid, label in MS_SERIES.items() if sid in raw_info.index}
    benchmark_labels.update({sid: MS_SERIES_BY_NAME[n] for sid, n in export_names.items() if n in MS_SERIES_BY_NAME})
    tbill_rows = export_names[export_names.str.contains(MS_TBILL_PATTERN, case=False, regex=True)
                              & (raw_info["Investment Type"] == "Index")]
    if len(tbill_rows):                               # a 3-month T-bill index row, if exported
        benchmark_labels[tbill_rows.index[0]] = "TBILL"
    benchmark_rets = raw_rets[list(benchmark_labels)].rename(columns=benchmark_labels)
    notes = {}
    # World-stock benchmark. We want the net-return index ("NR": dividends after withholding tax), which is
    # what the ETF earns. For 2000 only the gross-return index exists; it overstates slightly (it ignores the
    # withholding tax on dividends). If neither exists, fall back to the price index.
    if "IDX_ACWI_GR" in benchmark_rets:                         # gross index only where NR is missing
        net_return = (benchmark_rets["IDX_ACWI"] if "IDX_ACWI" in benchmark_rets
                      else pd.Series(np.nan, index=benchmark_rets.index))
        gross_only_months = net_return.isna() & benchmark_rets["IDX_ACWI_GR"].notna()
        benchmark_rets["IDX_ACWI"] = net_return.combine_first(benchmark_rets["IDX_ACWI_GR"])
        if gross_only_months.any():
            notes["IDX_ACWI"] = (f"MSCI ACWI gross-return index used for {gross_only_months.sum()} month(s) before the "
                                 "net-return index starts (overstates by dividend withholding tax)")
    elif "IDX_ACWI" not in benchmark_rets and "IDX_ACWI_PR" in benchmark_rets:    # only the price index exported
        benchmark_rets["IDX_ACWI"] = benchmark_rets["IDX_ACWI_PR"]
        notes["IDX_ACWI"] = "MSCI ACWI price index (excludes dividends) used before ACWI launched"

    # Step 6: cut to the backtest window, choose the risk-free series, add the pre-ETF stand-ins.
    rets = pd.concat([stock_rets, benchmark_rets], axis=1)
    in_window = (rets.index >= pd.Timestamp(start) - pd.offsets.MonthEnd(1)) & (rets.index <= pd.Timestamp(end))
    rets = rets[in_window]
    stock_mcap = stock_mcap[stock_mcap.index.isin(rets.index)]
    risk_free, rf_from_export = None, False
    # iloc[1:] ignores the first row (the month-end just before `start`): no return is earned in that month,
    # so its T-bill rate is not needed.
    if "TBILL" in rets and rets["TBILL"].iloc[1:].notna().all():
        risk_free, rf_from_export = rets["TBILL"], True
    elif rf_fallback is not None:
        risk_free = rf_fallback() if callable(rf_fallback) else rf_fallback
    rets = splice_proxies(rets, stock_mcap, universe, risk_free)
    rets.attrs.update({"notes": notes, "rf": risk_free, "rf_from_export": rf_from_export})
    return stock_mcap, rets, universe


# Proxy (stand-in): a substitute series used for the months before a benchmark ETF existed, so the backtest
# can start in 2000. From the ETF's first real month the real ETF return is used (iShares, SPDR or VanEck);
# before it, the proxy is spliced in (see splice_proxies). All proxies come from the Morningstar export:
#  - Bond ETFs: long-running Vanguard funds (Short-, Intermediate- and Long-Term Treasury; Total Bond
#    Market), already net of their own fees; except IEF, which uses the index it tracks (next point);
#  - GLD, ACWI, GDX and IEF: an index minus the ETF's expense ratio: the LBMA gold price, the MSCI ACWI NR
#    index (GR in 2000), the FTSE Gold Mines index and the Bloomberg US Treasury 7-10 Year index. These two
#    track GDX and IEF far more closely than the earlier stand-ins (measured where both exist, assumption #17).
#    If an export lacks them, GDX falls back to a market-cap-weighted index of all gold and silver miners in
#    the export (weights = previous month-end market cap) and IEF to the Vanguard Intermediate-Term fund.
# ETF -> its stand-in fund (a row of the export)
FUND_PROXIES = {"SHY": "VFISX", "IEI": "VFITX", "IEF": "VFITX", "TLH": "VUSTX", "TLT": "VUSTX", "AGG": "VBMFX"}
# ETF -> its stand-in index; where the export has the index, it is used instead of the fund above
INDEX_PROXIES = {"GLD": "IDX_GLD", "ACWI": "IDX_ACWI", "GDX": "IDX_FTSE_GOLD", "IEF": "IDX_UST710"}
# Yearly fee of each ETF (expense ratio) as a fraction: 0.0040 = 0.40% a year. Where the stand-in is an index
# (GLD, ACWI, GDX, IEF), the fee is deducted monthly (fee / 12), because an index earns the fee-free return
# (the fund stand-ins are already net of their fees). The app also uses the bond ETFs' fees in its all-in fee.
ETF_EXPENSE = {"GDX": 0.0051, "GLD": 0.0040, "SHY": 0.0015, "IEI": 0.0015, "IEF": 0.0015,
               "TLH": 0.0015, "TLT": 0.0015, "AGG": 0.0003, "ACWI": 0.0032}


def cap_weighted_index(rets: pd.DataFrame, mcap: pd.DataFrame, members: list[str],
                       rf: pd.Series | None = None) -> pd.Series:
    """Monthly return of an index of `members` in which bigger companies count for more.

    Weights: each company's market cap at the PREVIOUS month-end, divided by the total. Example: A (cap 90)
    and B (cap 10) returning +10% and 0% give 0.9*10% + 0.1*0% = 9%.
    A member that had a market cap at the previous month-end but has no return this month (taken over,
    delisted, a data gap) earns the T-bill rate `rf` that month, as in the strategy (assumption #5); its
    weight is not handed to the others. Without `rf`, such members are left out of that month.
    """
    columns = [c for c in members if c in rets.columns and c in mcap.columns]
    weights = mcap[columns].shift(1)
    member_rets = rets[columns]
    if rf is not None:
        member_rets = member_rets.where(member_rets.notna() | weights.isna(), rf.reindex(member_rets.index), axis=0)
    weights = weights.where(member_rets.notna())
    return (weights * member_rets).sum(axis=1, min_count=1) / weights.sum(axis=1, min_count=1)


def splice_proxies(rets: pd.DataFrame, mcap: pd.DataFrame | None = None,
                   universe: pd.DataFrame = UNIVERSE, rf: pd.Series | None = None) -> pd.DataFrame:
    """Fill each ETF's history before it existed with its stand-in (see the proxy tables above).

    rf: monthly T-bill return, used by the fallback GDX stand-in for members without a return that month.
    Records the switch-over month per ETF in rets.attrs["proxy_until"] (None = stand-in only).
    """
    rets = rets.copy()
    # Step 1: build the stand-in series of each ETF: a fund first, replaced by an index where the export has one.
    stand_ins = {}
    for etf, fund in FUND_PROXIES.items():
        if fund in rets.columns:
            stand_ins[etf] = rets[fund]
    for etf, index_row in INDEX_PROXIES.items():
        if index_row in rets.columns:
            stand_ins[etf] = rets[index_row] - ETF_EXPENSE[etf] / 12
    # Fallback for GDX when the export has no FTSE Gold Mines index: build one from the miners' own market caps.
    if "GDX" not in stand_ins and mcap is not None:
        miners = [c for c in universe.index[universe["metal"].isin(["gold", "silver"])] if c in mcap.columns]
        if miners:
            stand_ins["GDX"] = cap_weighted_index(rets, mcap, miners, rf) - ETF_EXPENSE["GDX"] / 12
    # Step 2: fill the months before each ETF's first real return, and note when the real ETF takes over.
    switch_over = {}
    for etf, proxy in stand_ins.items():
        if etf in rets.columns and rets[etf].notna().any():
            first_real_month = rets[etf].first_valid_index()
            months_to_fill = proxy[proxy.index < first_real_month]
            rets.loc[months_to_fill.index, etf] = months_to_fill
            if months_to_fill.notna().any():
                switch_over[etf] = first_real_month
        else:
            rets[etf] = proxy
            switch_over[etf] = None
    # Step 3: record the switch-over months.
    rets.attrs["proxy_until"] = switch_over
    return rets


def load_data(start: str = START, end: str = END, source: str = DATA_SOURCE,
              morningstar_files: str | list[str] | None = MORNINGSTAR_FILES,
              comparator_csv: str | None = COMPARATOR_CSV) -> dict:
    """Download everything the backtest needs. Returns a dict of month-end DataFrames.

    The keys: "mcap" (market cap of each candidate), "returns" (monthly returns of candidates, ETFs and
    indices), "rf" (monthly risk-free rate), "backfilled" (share counts that had to be estimated; Yahoo
    only), "universe" (list of candidates), "source" ("yahoo" or "morningstar"); the Morningstar source
    also gives "notes" and "proxy_until", the Yahoo source "shares", "close" and "adj".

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
    """Load the month-end tables from the chosen source (Morningstar export or Yahoo Finance)."""
    # Morningstar branch: everything comes from the export, apart from a fallback risk-free rate.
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
        no_backfill = pd.DataFrame(False, index=months, columns=universe.index)
        return {"mcap": mcap, "returns": rets, "rf": rf, "backfilled": no_backfill, "source": "morningstar",
                "universe": universe, "proxy_until": proxy_until, "notes": notes}

    # Yahoo branch: prices and share counts are downloaded, and market cap = price x shares.
    rf = load_rf(start, end).reindex(months)
    miners = list(UNIVERSE.index[UNIVERSE["yahoo"]])
    prices = load_prices(miners + list(BOND_ETFS) + BENCH_TICKERS, start, end)
    prices = {k: v.reindex(months) for k, v in prices.items()}
    last_price_month = {t: prices["close"][t].last_valid_index() for t in miners}
    # A later first price means a new listing.
    first_price_month = {t: prices["close"][t].first_valid_index() for t in miners}
    shares, backfilled = load_shares(miners, months, start, end, last_price_month, first_price_month)
    miner_close = prices["close"][miners]
    mcap = miner_close * shares[miners]
    mcap = mcap.where(miner_close.notna())            # no market cap without a traded price
    rets = prices["adj"].pct_change(fill_method=None)
    mcap, rets = _finish(mcap, rets, months)
    backfilled = backfilled.reindex(columns=UNIVERSE.index, fill_value=False)
    return {"mcap": mcap, "shares": shares, "backfilled": backfilled, "returns": rets,
            "rf": rf, "close": prices["close"], "adj": prices["adj"], "source": "yahoo", "universe": UNIVERSE}


# --------------------------------------------------------------------------------------
# Strategy
# --------------------------------------------------------------------------------------
# How the strategy works, in plain words. At each rebalance (by default the end of every quarter):
#   1. Look at the miners that are trading and allowed (developed-market headquarters, royalty and silver switches).
#   2. Keep the N largest by market value. Only information known on that day is used ("point-in-time").
#   3. Give them the miner share (default 40%), in equal parts (or in proportion to size); the rest goes to Treasuries.
#   4. Pay trading costs on whatever has to be bought or sold to reach those weights.
#   5. Hold until the next rebalance, earning each month's returns, less the monthly management fee.
# Between rebalances nothing is traded: winners simply grow into a bigger share of the portfolio ("drift").
def select_top_n(mcap: pd.DataFrame, t: pd.Timestamp, n: int, eligible: list[str]) -> list[str]:
    """Return the tickers of the n largest eligible miners by market cap at month-end t.

    This is the readable version of the selection rule. `backtest` does the same thing inside its monthly
    loop, with plain arrays, for speed; the tests check `backtest` against the original version of this rule,
    kept in tests/test_core.py.

    mcap: month-end market caps (rows = dates, columns = tickers); NaN = not trading.
    eligible: tickers allowed by the current settings (e.g. royalty companies on/off).
    Must use only information available at t.
    """
    caps = mcap.loc[t, eligible].dropna()    # row t only -> no look-ahead; NaN = not trading
    return caps.nlargest(n).index.tolist()   # fewer than n if not enough candidates


def rebalance_dates(months: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    """Month-ends on which the portfolio is reset to target weights.

    freq: "M" every month, "Q" every quarter (Mar, Jun, Sep, Dec), "A" once a year (Dec).
    The first month is always included, because that is when we first invest.
    """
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
    """One-way trading cost per asset, in bps of the amount traded (1 bp = 0.01%).

    Treasury ETFs pay `etf`; shares quoted in US dollars pay `us`; shares quoted in other currencies pay `intl`.
    """
    assets = list(assets)
    currency = universe["currency"].reindex(assets).to_numpy()
    is_etf = np.isin(assets, list(BOND_ETFS))
    cost = np.where(currency == "USD", us, intl)    # shares: by the currency they are quoted in
    cost = np.where(is_etf, etf, cost)              # Treasury ETFs: their own rate
    return pd.Series(cost.astype(float), index=assets)


def bond_sleeve(bond: str | dict | tuple) -> dict:
    """The Treasury part of the portfolio as {fund: share}, with the shares adding up to 1.

    Accepts one fund ("IEF"), a mix such as {"SHY": 0.5, "TLT": 0.5}, or pairs (("SHY", 0.5), ...).
    Funds with zero weight are dropped, and the rest are scaled so that they add up to 1.
    """
    mix = {bond: 1.0} if isinstance(bond, str) else dict(bond)
    mix = {k: float(v) for k, v in mix.items() if v > 0}
    total = sum(mix.values())
    return {k: v / total for k, v in mix.items()}


def eligible_at(t: pd.Timestamp, eligible: list[str], markets: str,
                universe: pd.DataFrame = UNIVERSE) -> list[str]:
    """Candidates allowed at date t. markets='developed' keeps developed-market HQs only.

    This is the readable version of the headquarters rule. `backtest` applies the same rule to all dates at
    once (`_allowed_miners`); the tests check both against the original version kept in tests/test_core.py.
    """
    if markets == "all":
        return eligible
    allowed = []
    for ticker in eligible:
        developed_from = DEVELOPED_FROM.get(ticker)    # set only for a company that moved its headquarters
        if (developed_from is not None and t >= pd.Timestamp(developed_from)) or (
                developed_from is None and universe.loc[ticker, "developed"]):
            allowed.append(ticker)
    return allowed


def _allowed_miners(months: pd.DatetimeIndex, eligible: list[str], universe: pd.DataFrame,
                    markets: str) -> np.ndarray:
    """Which miners the headquarters rule allows in each month: a True/False table with one row per month-end
    and one column per miner.

    markets="all" allows every miner. markets="developed" allows only miners headquartered in a developed market;
    a company that moved its headquarters (DEVELOPED_FROM) counts as developed only from the date of the move.
    This is the rule of eligible_at, worked out for every month at once.
    """
    if markets == "all":
        return np.ones((len(months), len(eligible)), dtype=bool)
    developed = universe["developed"].reindex(eligible).to_numpy(dtype=bool)
    allowed = np.broadcast_to(developed, (len(months), len(eligible))).copy()   # the same answer every month ...
    column_of = {miner: j for j, miner in enumerate(eligible)}
    for miner, moved_on in DEVELOPED_FROM.items():                               # ... except for an HQ move
        if miner in column_of:
            allowed[:, column_of[miner]] = months >= pd.Timestamp(moved_on)
    return allowed


def backtest(data: dict, miner_weight: float = 0.40, n: int = 10, bond: str | dict | tuple = "IEF",
             freq: str = "Q", weighting: str = "equal", include_royalty: bool = True,
             include_silver: bool = True, markets: str = MARKETS,
             cost_us_bps: float = COSTS_BPS["us"], cost_intl_bps: float = COSTS_BPS["intl"],
             cost_etf_bps: float = COSTS_BPS["etf"], fee_pa: float = MGMT_FEE) -> dict:
    """Run the strategy month by month and return its results.

    The recipe, at each rebalance date (`freq`: "Q" = every quarter-end, the fund's design; "M" monthly; "A" yearly):
      1. Candidates: the miners of this data source, without royalty and streaming companies if include_royalty is
         False and without silver-focused miners if include_silver is False; of those, the ones the headquarters
         rule allows (`markets`: "developed", the default, or "all") and that have a market cap that month.
      2. Selection: the `n` largest candidates by market cap on that date. Only figures known on that date are used.
      3. Weights: the miners share `miner_weight` equally (weighting="equal": miner_weight / N each) or in proportion
         to their market caps (weighting="mcap"). The rest goes to the Treasury ETF(s) in `bond`: one ETF such as
         "IEF", or a mix such as {"SHY": 0.5, "TLT": 0.5}.
      4. Trading costs: the sum over all assets of |change in weight| x that asset's cost rate, paid at the rebalance.
    Every month: the weights set at month-end t earn the returns of month t+1, less one twelfth of the annual fee
    `fee_pa`. Between rebalances nothing is traded, so the weights drift with returns. Set the costs and the fee
    to 0 for gross results.

    A held miner with no return in a month (delisted after a takeover, or a data gap) earns the T-bill rate that
    month, i.e. its value is treated as cash until the next rebalance.

    Returns a dict: monthly net returns ("returns"), gross returns, turnover, costs, the weights at the start of each
    month after any rebalance ("weights"), and the miners held after each rebalance ("holdings": those with a
    positive weight, so none at a 0% miner share).
    """
    # Step 1: the candidates of this data source, after the royalty and silver switches.
    mcap = data["mcap"]
    months = mcap.index
    universe = data.get("universe", UNIVERSE)
    is_royalty = universe["royalty"].astype(bool)
    keep = (include_royalty | ~is_royalty) & (include_silver | (universe["metal"] != "silver"))
    eligible = list(universe.index[keep.to_numpy()])
    bond_mix = bond_sleeve(bond)                       # e.g. {"IEF": 1.0}
    assets = eligible + list(bond_mix)                 # the miners first, then the Treasury ETF(s)
    n_eligible = len(eligible)
    n_months = len(months) - 1                         # months that earn a return: the last month-end has no next month

    # Step 2: put the data into plain arrays once, so the monthly loop below is fast (the parameter study runs it
    # hundreds of times). Row i holds month-end i's market caps and the returns of the FOLLOWING month. The sums use
    # np.nansum, which adds in the same order as pandas' Series.sum, so the results match a pandas loop exactly.
    caps = mcap.loc[:, eligible].to_numpy(dtype=float)
    next_returns = data["returns"].loc[months[1:], assets].to_numpy(dtype=float)
    if "rf" in data:
        tbill_next = data["rf"].reindex(months[1:]).fillna(0.0).to_numpy(dtype=float)
    else:
        tbill_next = np.zeros(len(months) - 1)
    next_returns = np.where(np.isnan(next_returns), tbill_next[:, None], next_returns)   # no return: T-bill rate
    cost_rate = asset_costs_bps(assets, cost_us_bps, cost_intl_bps, cost_etf_bps, universe).to_numpy() / 1e4
    is_rebalance = months[:-1].isin(rebalance_dates(months[:-1], freq))
    # A miner can be bought at month-end i if the headquarters rule allows it and it is trading (has a market cap).
    candidates = _allowed_miners(months, eligible, universe, markets) & ~np.isnan(caps)
    bond_positions = [(n_eligible + k, share) for k, share in enumerate(bond_mix.values())]

    weights = np.zeros(len(assets))                    # weights held going into the next month
    results = np.zeros((n_months, 4))                  # each month: gross return, net return, turnover, cost
    weights_history = np.zeros((n_months, len(assets)))
    holdings = {}
    for i in range(n_months):
        turnover, cost = 0.0, 0.0
        if is_rebalance[i]:
            # Step 3: the n largest candidates by market cap on this date. The stable sort keeps the data's order
            # between equal market caps, as pandas' nlargest does.
            buyable = np.flatnonzero(candidates[i])
            if n > 0:
                largest_first = np.argsort(-caps[i, buyable], kind="stable")
                chosen = buyable[largest_first][:n]
            else:
                chosen = buyable[:0]                   # n = 0: no miners
            # Step 4: target weights. With no miner data yet (the very start), everything goes into Treasuries.
            target = np.zeros(len(assets))
            if len(chosen):
                bond_total = 1 - miner_weight
                if weighting == "mcap":
                    chosen_caps = caps[i, chosen]
                    target[chosen] = miner_weight * chosen_caps / np.nansum(chosen_caps)
                else:
                    target[chosen] = miner_weight / len(chosen)
            else:
                bond_total = 1.0
            for position, share in bond_positions:
                target[position] = bond_total * share
            # Step 5: trade to the targets, paying each asset's cost rate on the amount bought or sold.
            trade = np.abs(target - weights)
            turnover = float(np.nansum(trade))
            cost = float(np.nansum(trade * cost_rate))
            weights = target
            # held = a positive weight (at a 0% miner share the selected miners are not bought)
            holdings[months[i]] = [eligible[j] for j in chosen if target[j] > 0]
        # Step 6: earn the next month's returns: pay the trading cost, earn the gross return, pay one month's fee.
        r_next = next_returns[i]
        gross = float(np.nansum(weights * r_next))
        net = (1 - cost) * (1 + gross) * (1 - fee_pa / 12) - 1
        results[i] = gross, net, turnover, cost
        weights_history[i] = weights
        # Step 7: until the next rebalance nothing is traded: each holding grows with its own return ("drift").
        grown = weights * (1 + r_next)
        total = np.nansum(grown)
        if total != 0:
            weights = grown / total

    dates = pd.DatetimeIndex(months[1:], freq=None, name="date")     # the month each return was earned in
    return {"returns": pd.Series(results[:, 1], index=dates, name="Strategy"),
            "gross": pd.Series(results[:, 0], index=dates, name="gross"),
            "turnover": pd.Series(results[:, 2], index=dates, name="turnover"),
            "cost": pd.Series(results[:, 3], index=dates, name="cost"),
            "weights": pd.DataFrame(weights_history, index=dates, columns=assets), "holdings": holdings}


def mix_returns(returns: pd.DataFrame, weights: dict, freq: str = "Q", rf: pd.Series | None = None) -> pd.Series:
    """Monthly returns of a fixed-weight mix, reset to its weights on the same month-ends as
    the strategy (rebalance_dates) and drifting with returns in between; no costs.

    rf: a component's missing month inside its history (a data gap) earns the T-bill rate, as a held
    asset does in the strategy; months before a component starts or after it ends stay blank."""
    parts = list(weights)                                  # the funds in the mix, e.g. ["GDX", "IEF"]
    target_weights = np.array([weights[part] for part in parts], dtype=float)
    part_returns = returns[parts]
    if rf is not None:
        # A gap = a missing month with data both before and after it. It earns the T-bill rate.
        is_data_gap = part_returns.isna() & part_returns.ffill().notna() & part_returns.bfill().notna()
        tbill_per_part = pd.DataFrame({part: rf.reindex(part_returns.index) for part in parts})
        part_returns = part_returns.mask(is_data_gap, tbill_per_part)
    return_values = part_returns.to_numpy(dtype=float)
    reset_months = {"M": range(1, 13), "Q": (3, 6, 9, 12), "A": (12,)}[freq]
    reset_after = returns.index.month.isin(reset_months)   # weights reset after these month-ends
    current = target_weights.copy()
    mix_result = np.full(len(returns), np.nan)
    for month in range(len(returns)):
        if month > 0 and reset_after[month - 1]:
            current = target_weights.copy()
        if np.isnan(return_values[month]).any():
            continue                                       # a part has no return this month: leave it blank
        mix_result[month] = current @ return_values[month]
        grown = current * (1 + return_values[month])       # drift: winners grow into a bigger share
        current = grown / grown.sum()
    return pd.Series(mix_result, index=returns.index)


BENCH_FREQ = "Q"   # benchmark mixes rebalance on the same schedule as the strategy (quarterly)


def benchmarks(data: dict, index: pd.DatetimeIndex, freq: str = BENCH_FREQ) -> pd.DataFrame:
    """Monthly returns of the comparison portfolios. Mixes are rebalanced at `freq` (same
    month-ends as the strategy), with no costs; single ETFs are held as they are."""
    r = data["returns"].reindex(index)
    rf = data["rf"].reindex(index) if "rf" in data else None    # fills a component's data gaps
    # The comparison portfolios; the first is the main one the strategy is judged against.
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


# Parameter study: designs are ranked on 2010-2017 (the study's original Yahoo-era setup), then checked from 2018
# to END and on 2000-2009.
STUDY_IN_START = "2010-01-01"   # first day of the in-sample (ranking) period
STUDY_SPLIT = "2017-12-31"      # last day of the in-sample period; later dates are out-of-sample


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
    import itertools    # (imported here, where it is used)

    default = {
        "miner_weight": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
        "n": [5, 8, 10, 12, 15],
        "weighting": ["equal", "mcap"],
        "markets": ["developed", "all"],
        "include_silver": [True, False],
        "include_royalty": [True, False],
    }
    # Short column code -> name of the measure returned by metrics(). The names are looked up there: keep them.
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
        # Step 1: run the strategy with this combination of design choices.
        params = dict(zip(keys, combo))
        r = backtest(data, **params, **fixed)["returns"]
        # Step 2: the benchmark, the T-bill rate and the period masks only depend on the dates, which are the same
        # in every run of the same data, so they are built on the first run and reused (rebuilt only if the dates
        # change).
        if bench is None or not bench.index.equals(r.index):
            all_bench = benchmarks(data, r.index, fixed.get("freq", BENCH_FREQ))
            if benchmark not in all_bench.columns:
                raise ValueError(f"unknown benchmark {benchmark!r}; choose from {list(all_bench.columns)}")
            bench = all_bench[benchmark]
            rf = data["rf"].reindex(r.index)
            idx = r.index
            periods = {"full": np.ones(len(r), dtype=bool),                    # the whole sample
                       "in": np.asarray((idx >= in_start) & (idx <= split)),   # in-sample: in_start to split
                       "out": np.asarray(idx > split),                         # out-of-sample: after split
                       "pre": np.asarray(idx < in_start)}                      # out-of-sample: before in_start
        # Step 3: score the run over each period; the measures are stored as columns such as sharpe_in.
        row = dict(params)
        for period, in_period in periods.items():
            if in_period.sum() < 12:               # under a year of data (e.g. no 2000s in Yahoo data)
                row.update({f"{short}_{period}": np.nan for short in measures})
                continue
            period_metrics = metrics(r[in_period], bench[in_period], rf[in_period])
            row.update({f"{short}_{period}": period_metrics[label] for short, label in measures.items()})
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
    ranked = study.copy()
    for period in periods:
        ranked[f"rank_{period}"] = ranked[f"{metric}_{period}"].rank(
            ascending=False, method="first", na_option="bottom").astype(int)
    rank_columns = [f"rank_{period}" for period in periods]
    # len(ranked) / 2 is the median position: a design is kept if its rank is in the better half in every period.
    survivors = ranked[(ranked[rank_columns] <= len(ranked) / 2).all(axis=1)]
    survivors = survivors.assign(worst_rank=survivors[rank_columns].max(axis=1))
    return survivors.sort_values(["worst_rank", rank_columns[0]])


# --------------------------------------------------------------------------------------
# Performance measures
# --------------------------------------------------------------------------------------
# Column labels of the metrics() table, in display order. Also used to fill NaN when there is too little data.
METRIC_NAMES = ("CAGR", "Mean return (ann.)", "Ann. volatility", "Sharpe ratio", "Alpha (ann.)", "Alpha t-stat",
                "Beta", "Tracking error", "Information ratio", "Max drawdown")

# Column labels of the extra_metrics() table, in display order.
EXTRA_NAMES = ("Sortino ratio", "Calmar ratio", "Downside deviation", "Best month", "Worst month",
               "% positive months", "VaR 95% (monthly)", "Skewness", "Excess kurtosis", "Correlation",
               "Up capture", "Down capture")


def _ols_alpha(y: np.ndarray, x: np.ndarray) -> tuple[float, float, float]:
    """Fit a straight line of the fund's excess returns (y) on the benchmark's (x): alpha, beta, t-stat of alpha.

    This is ordinary least squares (OLS). Excess return = return minus the risk-free rate (what was earned
    above cash).
    Beta: how many percent the fund moves when the benchmark moves 1% (1.0 = moves one-for-one).
    Alpha: the monthly return left over when the benchmark's excess return is zero, i.e. what the fund
    earned beyond what its benchmark exposure explains.
    t-stat of alpha: alpha divided by its standard error. Far from 0 (roughly beyond 2) means the alpha is
    unlikely to be luck.
    Returns three NaN when fewer than 3 months exist or the benchmark never moves.
    """
    months = len(y)
    bench_mean, fund_mean = x.mean(), y.mean()
    bench_variation = ((x - bench_mean) ** 2).sum()
    if months < 3 or bench_variation == 0:         # no estimate: too few months or a flat benchmark
        return np.nan, np.nan, np.nan
    # beta = how the two series move together / how much the benchmark moves on its own
    beta = ((x - bench_mean) * (y - fund_mean)).sum() / bench_variation
    # alpha = fund average minus beta x benchmark average
    alpha = fund_mean - beta * bench_mean
    # residuals = what the line fails to explain each month
    residuals = y - alpha - beta * x
    # resid_variance = average squared residual (months - 2 because two numbers were fitted)
    resid_variance = (residuals ** 2).sum() / (months - 2)
    alpha_std_error = np.sqrt(resid_variance * (1 / months + bench_mean ** 2 / bench_variation))
    if alpha_std_error > 0:
        t_stat = alpha / alpha_std_error
    else:
        t_stat = np.nan
    return alpha, beta, t_stat


def max_drawdown(r: pd.Series) -> float:
    """Largest fall from a previous high, as a negative number (-0.30 = down 30%).

    Worked out on the growth of 1, which starts at 1 so a loss in the first month counts
    (as in the drawdown chart).
    """
    # growth of 1, starting at 1
    growth_of_1 = np.concatenate([[1.0], (1 + r.dropna()).cumprod().to_numpy()])
    # each month's value / best value so far - 1 = distance below the previous high
    return float((growth_of_1 / np.maximum.accumulate(growth_of_1) - 1).min())


def metrics(r: pd.Series, bench: pd.Series, rf: pd.Series) -> dict:
    """Headline risk and return figures from monthly returns, for the months where r, bench and rf all exist.

    CAGR: the steady yearly growth rate that turns 1 into the final value (compound return).
    Mean return (ann.): average monthly return x 12. Higher than CAGR when returns are bumpy.
    Ann. volatility: how much monthly returns swing (standard deviation) x square root of 12.
    Sharpe ratio: return per unit of risk = annualised average excess return / annualised volatility of the
        excess return (excess = return minus the risk-free rate).
    Alpha (ann.): yearly return beyond what the benchmark exposure explains (monthly alpha x 12).
    Alpha t-stat: alpha divided by its standard error; |t| above about 2 suggests it is not luck.
    Beta: sensitivity to the benchmark (1.0 = moves one-for-one). Not annualised.
    Tracking error: how much the gap to the benchmark (return minus benchmark) swings,
        annualised: standard deviation x square root of 12.
    Information ratio: annualised average gap to the benchmark / tracking error.
    Max drawdown: the worst fall from a previous high, counted from the starting value of 1
        (so a fall in the first month counts).
    Months: number of months used.
    With fewer than 3 shared months nothing can be estimated and every measure is NaN.

    12 = months per year: returns scale with time, volatility scales with the square root of time.
    """
    # Step 1: keep only the months where all three series exist
    shared = pd.concat({"r": r, "b": bench, "rf": rf}, axis=1, sort=True).dropna()
    if len(shared) < 3:
        return {**dict.fromkeys(METRIC_NAMES, np.nan), "Months": len(shared)}
    # Step 2: excess return = return minus the risk-free rate; "active" = gap to the benchmark
    excess = shared["r"] - shared["rf"]
    bench_excess = shared["b"] - shared["rf"]
    active = shared["r"] - shared["b"]
    tracking_error = active.std() * np.sqrt(12)
    is_benchmark = bool((active.abs() < 1e-12).all())      # the series is the benchmark itself
    # Step 3: regression of excess return on benchmark excess return (the benchmark itself: alpha 0, beta 1)
    if is_benchmark:
        alpha, beta, t_alpha = 0.0, 1.0, np.nan
    else:
        alpha, beta, t_alpha = _ols_alpha(excess.to_numpy(), bench_excess.to_numpy())
    # Step 4: growth of 1; CAGR below = final value ** (12 / months) - 1
    growth_of_1 = (1 + shared["r"]).cumprod()
    # No information ratio when the gap to the benchmark is constant (tracking error 0)
    if tracking_error > 1e-12:
        information_ratio = active.mean() * 12 / tracking_error
    else:
        information_ratio = np.nan
    return {
        "CAGR": growth_of_1.iloc[-1] ** (12 / len(shared)) - 1,
        "Mean return (ann.)": shared["r"].mean() * 12,
        "Ann. volatility": shared["r"].std() * np.sqrt(12),
        "Sharpe ratio": excess.mean() * 12 / (excess.std() * np.sqrt(12)),
        "Alpha (ann.)": alpha * 12,
        "Alpha t-stat": t_alpha,
        "Beta": beta,
        "Tracking error": tracking_error,
        "Information ratio": information_ratio,
        "Max drawdown": max_drawdown(shared["r"]),
        "Months": len(shared),
    }


def t_critical(months: int, level: float = 0.05, tests: int = 1, two_sided: bool = True) -> float:
    """How large an alpha t-stat must be to count as statistically significant, for `months` monthly observations.

    It is the Student-t cut-off with months - 2 degrees of freedom (exact, not a rule of thumb).
    level: the chance of a false alarm we accept (0.05 = 5%).
    two_sided: count both positive and negative alpha.
    tests > 1: the Bonferroni correction. When many variants are tried, the level is divided by the number of
    tries (level / tests), so a lucky one does not look significant.
    NaN with fewer than 3 months.
    """
    from scipy import stats        # imported here so scipy is only needed when this is called
    if months < 3:
        return np.nan
    level_per_test = level / tests
    if two_sided:
        tail_probability = 1 - level_per_test / 2
    else:
        tail_probability = 1 - level_per_test
    return float(stats.t.ppf(tail_probability, months - 2))


def extra_metrics(r: pd.Series, bench: pd.Series, rf: pd.Series) -> dict:
    """Further risk and return measures from monthly data, for the same months as metrics().

    Sortino ratio: like Sharpe but only bad months count as risk = annualised mean excess return /
        downside deviation.
    Calmar ratio: CAGR / size of the max drawdown (return per unit of worst fall).
    Downside deviation: like volatility, but only months with a negative excess return count (the others
        count as 0), annualised.
    Best month / Worst month: highest and lowest monthly return.
    % positive months: share of months with a return above zero.
    VaR 95% (monthly): value at risk; only 5% of months had a worse return than this
        (5th percentile of monthly returns, historical).
    Skewness: lopsidedness of returns (negative = occasional big losses).
    Excess kurtosis: how fat the tails are compared with a normal bell curve (0 = normal).
    Correlation: how closely the fund moves with the benchmark (-1 to +1).
    Up capture / Down capture: average fund return in months the benchmark rose (fell) divided by the
        benchmark's average return in those months. Up above 1 and down below 1 is good.
    """
    shared = pd.concat({"r": r, "b": bench, "rf": rf}, axis=1, sort=True).dropna()
    if len(shared) < 3:
        return dict.fromkeys(EXTRA_NAMES, np.nan)
    excess = shared["r"] - shared["rf"]
    downside = np.sqrt((np.minimum(excess, 0) ** 2).mean()) * np.sqrt(12)
    growth_of_1 = (1 + shared["r"]).cumprod()
    worst_drawdown = max_drawdown(shared["r"])         # from the opening value of 1, as in metrics()
    cagr = growth_of_1.iloc[-1] ** (12 / len(shared)) - 1      # same CAGR as in metrics()
    bench_up_months, bench_down_months = shared["b"] > 0, shared["b"] < 0
    if downside > 0:
        sortino = excess.mean() * 12 / downside
    else:
        sortino = np.nan
    if worst_drawdown < 0:
        calmar = cagr / abs(worst_drawdown)
    else:
        calmar = np.nan
    if bench_up_months.any():
        up_capture = shared.loc[bench_up_months, "r"].mean() / shared.loc[bench_up_months, "b"].mean()
    else:
        up_capture = np.nan
    if bench_down_months.any():
        down_capture = shared.loc[bench_down_months, "r"].mean() / shared.loc[bench_down_months, "b"].mean()
    else:
        down_capture = np.nan
    return {
        "Sortino ratio": sortino,
        "Calmar ratio": calmar,
        "Downside deviation": downside,
        "Best month": shared["r"].max(),
        "Worst month": shared["r"].min(),
        "% positive months": (shared["r"] > 0).mean(),
        "VaR 95% (monthly)": shared["r"].quantile(0.05),
        "Skewness": shared["r"].skew(),
        "Excess kurtosis": shared["r"].kurt(),
        "Correlation": shared["r"].corr(shared["b"]),
        "Up capture": up_capture,
        "Down capture": down_capture,
    }


def performance_table(series: pd.DataFrame, bench: pd.Series, rf: pd.Series,
                      extended: bool = False) -> pd.DataFrame:
    """Table with one row per return series, every row measured against the same benchmark and risk-free rate.

    extended=True adds the further measures from extra_metrics().
    """
    rows_by_series = {}
    for name in series.columns:
        measures = metrics(series[name], bench, rf)
        if extended:
            measures.update(extra_metrics(series[name], bench, rf))
        rows_by_series[name] = measures
    return pd.DataFrame(rows_by_series).T


def cumulative(series: pd.DataFrame) -> pd.DataFrame:
    """Growth of 1 over time: what 1 invested at the start would be worth after each month.

    The path starts at 1 one month before the first return. A series that begins later (for example a newer
    fund) is blank until the month before its first return, where it starts at 1.
    """
    growth_of_1 = (1 + series).cumprod()           # NaN months stay blank
    start = growth_of_1.index[0] - pd.offsets.MonthEnd(1)
    growth = pd.concat([pd.DataFrame(1.0, index=[start], columns=series.columns), growth_of_1])
    for name in series.columns:                    # a series that starts later starts at 1 then
        first_valid = series[name].first_valid_index()      # first month with a return for this series
        if first_valid is not None and first_valid != series.index[0]:
            first_row = growth.index.get_loc(first_valid)
            # blank everything before the starting row (the row above the first return) ...
            growth.iloc[:first_row - 1, growth.columns.get_loc(name)] = np.nan
            # ... and the starting row itself is 1
            growth.iloc[first_row - 1, growth.columns.get_loc(name)] = 1.0
    return growth


def trailing_returns(series: pd.DataFrame, asof: pd.Timestamp | None = None) -> pd.DataFrame:
    """Returns over the last months ending at `asof`, one column per window.

    YTD = since 1 January; 1Y/3Y/5Y/10Y = last 12/36/60/120 months; ITD = since inception, i.e. since the
    series' own first return (annualised over the months it actually has). Windows longer than one year are
    shown per year (compound annual); shorter ones are total returns. A window with a missing month is blank.
    """
    asof = series.index[-1] if asof is None else asof
    returns_to_date = series.loc[:asof]
    results = {}
    windows = {"YTD": int(asof.month), "1Y": 12, "3Y": 36, "5Y": 60, "10Y": 120}
    for name, months in windows.items():
        if months > len(returns_to_date):
            results[name] = pd.Series(np.nan, index=returns_to_date.columns)
            continue
        window_growth = (1 + returns_to_date.iloc[-months:]).prod(min_count=months)
        if months > 12 and name != "YTD":
            results[name] = window_growth ** (12 / months) - 1
        else:
            results[name] = window_growth - 1
    months_available = returns_to_date.notna().sum()
    total_growth = (1 + returns_to_date).prod()
    # more than 12 months: annualised; otherwise the plain total return
    results["ITD"] = (total_growth ** (12 / months_available) - 1).where(months_available > 12, total_growth - 1)
    return pd.DataFrame(results)


def calendar_returns(series: pd.DataFrame) -> pd.DataFrame:
    """Total return of each calendar year (one row per year), by compounding the monthly returns.

    A first or last year with fewer than 12 months is the return over the months available.
    """
    # 1 + return per month, multiplied within each year, minus 1
    return (1 + series).groupby(series.index.year).prod(min_count=1) - 1


def drawdown_series(series: pd.DataFrame) -> pd.DataFrame:
    """For every month, how far below its previous high the series is (0 at a new high, -0.2 = 20% below).

    The growth path starts at 1, so a loss in the first month counts.
    """
    growth_of_1 = cumulative(series)
    return growth_of_1 / growth_of_1.cummax() - 1


def drawdown_episodes(r: pd.Series, top: int | None = 5) -> pd.DataFrame:
    """List of the worst drawdown episodes, deepest first.

    An episode runs from a peak (the last high before the fall) to the trough (the lowest point) and ends at
    the recovery (first month-end back at or above the peak; blank if not yet recovered).
    Depth = fall from peak to trough. Months down = peak to trough; Months to recover = trough to recovery;
    Total months = peak to recovery.
    A series that starts late (a peer fund) starts from 1 the month before its first return; months without
    a return are skipped, so no peak, trough or recovery is placed on an unobserved month.
    """
    def whole_months_between(earlier_date, later_date):
        return (later_date.year - earlier_date.year) * 12 + (later_date.month - earlier_date.month)

    # Step 1: growth of 1 for the months this series has
    first_date = r.first_valid_index()
    if first_date is not None:
        r = r.loc[first_date:]
    else:
        r = r.iloc[:0]
    if len(r):
        growth_of_1 = cumulative(r.to_frame("x"))["x"]
    else:
        growth_of_1 = pd.Series(dtype=float)       # no returns: nothing to find
    if len(growth_of_1) < 2:
        growth_of_1 = pd.Series(dtype=float)       # only the starting 1: nothing to find
    if len(growth_of_1):
        peak_value, peak_date = growth_of_1.iloc[0], growth_of_1.index[0]
    else:
        peak_value, peak_date = np.nan, pd.NaT
    # Step 2: walk forward month by month, tracking the highest value so far
    episodes, open_episode = [], None
    for date, value in growth_of_1.iloc[1:].items():
        if pd.isna(value):                         # no return this month: nothing observed
            continue
        if value >= peak_value:
            # new high: any open episode ends here (recovery)
            if open_episode is not None:
                open_episode["Recovery"] = date
                episodes.append(open_episode)
                open_episode = None
            peak_value, peak_date = value, date
        else:
            # below the peak: start an episode, or deepen the open one
            depth = value / peak_value - 1
            if open_episode is None:
                open_episode = {"Peak": peak_date, "Trough": date, "Recovery": pd.NaT, "Depth": depth}
            elif depth < open_episode["Depth"]:
                open_episode["Trough"], open_episode["Depth"] = date, depth
    if open_episode is not None:
        episodes.append(open_episode)
    if not episodes:
        return pd.DataFrame(columns=["Peak", "Trough", "Recovery", "Depth", "Months down",
                                     "Months to recover", "Total months"])
    # Step 3: turn the episodes into a table with month counts (blank where not yet recovered)
    episodes_table = pd.DataFrame(episodes)
    months_down, months_to_recover, total_months = [], [], []
    for peak, trough, recovery in zip(episodes_table["Peak"], episodes_table["Trough"], episodes_table["Recovery"]):
        months_down.append(whole_months_between(peak, trough))
        if pd.notna(recovery):
            months_to_recover.append(whole_months_between(trough, recovery))
            total_months.append(whole_months_between(peak, recovery))
        else:                                      # not yet recovered
            months_to_recover.append(np.nan)
            total_months.append(np.nan)
    episodes_table["Months down"] = months_down
    episodes_table["Months to recover"] = months_to_recover
    episodes_table["Total months"] = total_months
    episodes_table = episodes_table.sort_values("Depth").reset_index(drop=True)
    if top:
        return episodes_table.head(top)            # only the `top` deepest
    return episodes_table
