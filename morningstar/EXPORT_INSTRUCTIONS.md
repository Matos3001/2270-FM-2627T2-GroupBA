# Morningstar Direct export → `morningstar_monthly.csv`

One export gives the backtest everything it needs from Morningstar: **every gold, silver and other
precious-metals stock that existed since 1999 (including delisted and acquired ones)**, plus the ETFs,
benchmark indices and peer fund. The code then builds the universe **from the data itself** each month, so
the results no longer depend on a hand-built list of miners (no survivorship bias from that list).

**Before publishing:** confirm that your Morningstar licence allows this data to be placed in a public
GitHub repository for coursework. Until then keep the file local: `morningstar/*.csv` is git-ignored and
`MORNINGSTAR_FILES` can point to local paths.

## Step 1: stock screen
1. **Universe:** Stocks, all countries. **Include obsolete / dead securities** (status Active + Obsolete).
   Pre-2010 this brings in miners acquired in the 2000s (e.g. Placer Dome, Homestake, Glamis, Normandy,
   Lihir) as well as later ones (Goldcorp, Randgold, Newcrest, ...).
2. **Main share only** (one row per company, not one per listing or exchange).
3. **Morningstar Industry = Gold OR Silver OR Other Precious Metals & Mining.**
   (Not "Other Industrial Metals & Mining": that is diversified/base-metal majors such as BHP and Rio Tinto.)
   "Other Precious Metals & Mining" also brings in platinum/palladium miners; the code excludes them unless
   we whitelist a name, and most are South African, so the developed-market filter drops them anyway.
4. **Size filter, to keep the file manageable:** market cap **≥ USD 300 million at any year-end from 1999**.
   If Direct can't filter on "any year-end", export everything; the code applies the cut. (Companies below
   this never make a top-10 by size; the cut-off is stated in the prospectus because momentum variants
   could otherwise pick smaller names.)

## Step 2: add the 16 non-stock rows to the same investment list
From [`securities.csv`](securities.csv):
- **etf** (9): GDX, GLD, ACWI, AGG, SHY, IEI, IEF, TLH, TLT.
- **peer fund** (1): Konwave Gold Equity B USD.
- **proxy fund** (4): Vanguard Short-, Intermediate- and Long-Term Treasury and Total Bond Market (IDs given).
  These stand in for the bond ETFs only before each ETF launched (2002-2007); from launch the iShares ETF is used.
- **index** (2): LBMA Gold Price PM USD (for GLD before Nov-2004) and MSCI ACWI NR USD (for ACWI before Mar-2008).
  No ID yet: search each by name in Direct and note the ID you used. If either has no data from 1999, tell me.

No GDX stand-in is needed: before GDX launched (May-2006) the code builds a market-cap-weighted index of all
gold and silver miners from the stock screen itself.
If these rows can't be added to the screen's list, export them separately with the same settings.

## Step 3: export
| Setting | Value |
|---|---|
| Period | **1999-12-31 to 2026-10-31**, **monthly** (month-end) |
| Currency | **USD** for everything |
| Time series 1 | **Monthly total return** (Morningstar "Monthly Return"), % per month |
| Time series 2 | **Market cap** at month-end, USD millions, company level (stocks only; blank for ETFs/indices/fund) |
| Static columns | SecId, Name, Ticker, Exchange, ISIN, **Business Country**, **Morningstar Industry**, **Status**, Investment type. Optional: a delisting field (e.g. "Delisting Date", "Obsolete Type" or "Last Price Date"); not required, the code takes each company's last month with data as its end |

**Before exporting, check that dead companies are really in the list:** search the screen results for Goldcorp,
Randgold or Newcrest. If they are missing, the "include obsolete" setting did not apply.

Save as `morningstar/morningstar_monthly.csv` (Excel is fine too). **Any layout works** (wide with one
column per month, or long with a date column); the loader will be adapted to the file you produce.

## Step 4 (added 2026-11-27): supplementary export
The first export (`morningstar_monthly.xlsx`) is good, but for several acquired companies Direct's "main
share" picked a secondary listing (Mexico, Frankfurt, London IOB) whose history starts years late. Please
export these **primary listings** with exactly the same columns and period, into a second sheet or file
(`morningstar/morningstar_supplement.xlsx`):

| Company | Listing | SecId | Missing in first export |
|---|---|---|---|
| Goldcorp | TSX `G` | 0P00009CXD | 2000-2012 (top-3 miner) |
| Yamana Gold | TSX `YRI` | 0P000068AI | 2003-2022 |
| Kirkland Lake Gold | TSX `KL` | 0P00005S2X | 2016-2022 market cap |
| Detour Gold | TSX `DGC` | 0P000081DK | everything (2007-2020) |
| Endeavour Mining | TSX `EDV` | 0P00005S05 | 2010-2019 |
| Pretium Resources | TSX `PVG` | 0P0000S0FM | 2012-2019 |
| Centamin | LSE `CEY` | 0P00007O3H | 2006-2013 market cap |
| Sandstorm Gold (now "17411979 Canada Inc") | TSX `SSL` | 0P00009FWM | missing entirely |
| Lihir Gold | ASX `LGL` | 0P00006WNM | missing entirely |
| Normandy Mining | ASX `NDY` | 0P0001D1B1 | missing entirely |
| **MSCI ACWI GR USD** if it has data from 2000, else **MSCI World NR USD** | index | search in Direct | ACWI NR starts too late; the export has the price index (no dividends) |

A second screen (all companies with a market cap of at least $0.5bn) found more acquired companies kept on a secondary
line (Frankfurt, Stuttgart, OTC, London IOB). Please add these primary listings too (same export):

| Company | Primary listing | SecId | | Company | Primary listing | SecId |
|---|---|---|---|---|---|---|
| Acacia Mining | LSE ACA | 0P0000NGQO | | Primero Mining | TSX P | 0P0000GC1G |
| SEMAFO | TSX SMF | 0P00005RYR | | Battle North Gold | TSX BNAU | 0P00005S0R |
| Saracen Mineral | ASX SAR | 0P00006WWC | | Argonaut Gold | TSX AR | 0P00009PLT |
| De Grey Mining | ASX DEG | 0P00006WFL | | Crystallex | TSX KRY | 0P00006815 |
| MAG Silver | TSX MAG | 0P00005S0J | | Continental Gold | TSX CNL | 0P0000NQ4Q |
| AuRico Metals | TSX AMI | 0P0000682F | | Great Bear Resources | TSXV GBR | 0P0000OQKW |
| Teranga Gold | TSX TGZ | 0P0000RXMY | | Banro | NYSE Mkt BAA | 0P000000PS |
| Petropavlovsk | LSE POG | 0P00007OQJ | | Victoria Gold | TSX VGCX | 0P0000689Y |
| Spartan Resources | ASX SPR | 0P0000MQTV | | Roxgold | TSX ROXG | 0P00005TJO |
| Rupert Resources | TSX RUP | 0P00005RQ8 | | Sabina Gold & Silver | TSX SBB | 0P00005S0Y |
| Silver Lake Resources | ASX SLR | 0P0000A0Y3 | | Premier Gold Mines | TSX PG | 0P0000AQUL |
| Highland Gold | LSE HGM | 0P00007OEX | | Nomad Royalty | TSX NSR | 0P0001K0ZG |
| Medusa Mining / Ten Sixty Four | TSX MLL | 0P0000NLNB | | Atlantic Gold | TSXV AGB | 0P0000688F |
| Condor Gold | LSE CNR | 0P00007YQZ | | Southern Cross Gold | ASX SXG | 0P0001P0OV |
| Tietto Minerals | ASX TIE | 0P0001CECK | | Pure Gold Mining | LSE PUR | 0P0001HJ9G |

Not found by the ID lookup; please search by name in Direct and add the home listing if it exists: Gold Road
Resources (ASX GOR), Allied Nevada Gold (NYSE ANV), San Gold (TSX SGR), Great Basin Gold (TSX GBG), Firefinch
(ASX FFX), Avocet Mining (LSE AVM).

Known limits that a re-export will not fix: some companies' market caps start a few years after their returns on
the correct home listing (Kinross from Dec-2003, Alamos 2004, Novagold 2002, Seabridge 2003, Eldorado 2001). Before
that they cannot be ranked; this is stated in the notebook.

Spot checks: Goldcorp Dec-2010 market cap ~$34bn; Yamana Dec-2010 ~$9.5bn.

## Step 5 (added 2026-12-02): DONE 2026-12-03 as a full export (`morningstar_monthly_v3.csv`)
Received: the T-bill index (FTSE Treasury Bill 3 Mon USD), FTSE Gold Mines TR USD, Bloomberg US Treasury 7-10 Yr TR USD,
the old AngloGold ADR, Kinross NYSE (market caps still from Dec-2003), Polyus DRs (returns, no market caps) and one
Polymetal DR (2007-2012). Not available in Morningstar: Normandy, Franco-Nevada Mining Corp and TVX Gold (empty), and
Sons of Gwalia's market caps. The list below is kept for reference.

Same columns and period as the main export (monthly total return USD and market cap, 2000 to the latest month).
Save in `morningstar/` and tell Claude the file name.

| Item | What to pick in Direct | Why |
|---|---|---|
| **3-month US T-bill index** | One total-return USD index starting 2000 or earlier, e.g. *ICE BofA US 3M Trsy Bill TR USD* or *FTSE Treasury Bill 3 Mon USD* (search "3M Treasury Bill" / "Treasury Bill 3 Mon"). The name must contain "3M" or "3 Mon" and "T-Bill", "Trsy Bill" or "Treasury Bill", and its Investment Type must be Index, so the loader finds it. | Risk-free rate from Morningstar instead of Yahoo (assumption #18, review item #34) |
| **FTSE Gold Mines TR USD** | Index | To test as the GDX stand-in before Jun-2006 (assumption #17) and as the study's peer stand-in |
| Polyus | London GDR, or any line with USD returns (the Moscow line 0P0000VPDO is empty) | Emerging-HQ variants; Russia write-off (#6, #7) |
| Polymetal | LSE line | Emerging-HQ variants (#7) |
| AngloGold Ashanti (old ADR) | 0P000000FX | History before the 2023 restructuring |
| Franco-Nevada Mining Corp (original) | 0P0001I5SU | Missing 2000-02 developed miner (#7) |
| TVX Gold | 0P00009MDB | Missing 2000-02 developed miner (#7) |
| Sons of Gwalia | 0P00006WXF | Missing 2000-04 developed miner; failed in 2004 (#7) |
| Normandy Mining | 0P0001I4N4 | Missing 2000-01 developed miner (#7) |
| Kinross Gold (NYSE line) | 0P0000035H | Market caps before Dec-2003 (#7) |
| *Optional:* Bloomberg US Treasury 7-10 Year TR USD | Index | A closer pre-2002 stand-in for IEF than the Vanguard fund (#17) |

## What the code does with it
- Each month: candidates = stocks with a market cap that month; **silver** if Industry = Silver; **developed /
  emerging** from Business Country (MSCI classification); platinum/palladium names excluded.
- Kept by hand in `core.py`, because a screen can't know them: which companies are **royalty/streaming**,
  AngloGold's Sept-2023 HQ move, and the Polyus write-off (Feb-2022).
- Before each ETF launched: Vanguard funds for the bond ETFs (already net of fees), except IEF (Bloomberg US Treasury
  7-10 Year index); LBMA gold, MSCI ACWI and FTSE Gold Mines for GLD, ACWI and GDX (each index minus the ETF's
  expense ratio). From each ETF's first month the real ETF is used.
- Coverage is checked in the notebook itself (the table of miners that were ever among the 15 largest
  developed-HQ candidates). The earlier `check_universe.py` script was removed on 2026-12-02 (review #42).

## Checks after export
- Acquired miners have data up to about their acquisition month (e.g. Goldcorp to Apr-2019, Newcrest to Nov-2023).
- Newmont Jan-2010: return about -9.4%, market cap about $20.6bn.
- Spot-check 3-4 month-end market caps against the Morningstar website.
