# Gold Miners & Treasuries: visual redesign

Scope: the look of `code/app.py` (Streamlit 1.67, plotly 7.2) and of the matplotlib figures in `build_notebook.py` / `FM_backtest.ipynb`. Design only: no strategy, data or method changes. The static mockup is `mockup.html` in this folder; it uses placeholder data.

Today the app runs in Streamlit's default dark theme. Its charts use plotly's default colorway, so all eight series are drawn with equal weight in unrelated colours, and one series can change colour from tab to tab. Controls sit in one long sidebar. The notebook uses matplotlib defaults, black/grey bars and a `Greys` or `RdYlGn` colour map. The redesign below treats the app as an asset-manager factsheet that can also be explored.

---

## (a) Principles

1. **Strategy versus benchmark first, everything else on request.** Every view opens with only two series, the Strategy (blue) and its 40/60 benchmark (neutral ink). Other series are added deliberately with "Compare with" pills.
2. **One series, one look, everywhere.** A series keeps the same colour, dash and short label in every chart, table key, app tab and notebook figure, in light and dark mode. Colours belong to entities, never to rank or position.
3. **The headline is a finding, not a label.** Each chart title states what it shows in numbers ("The strategy compounded at 8.2% a year, 0.9 pp ahead of its benchmark"). Titles are computed, so they stay correct when the settings change. A muted subtitle gives the measure, scale and period.
4. **Quiet structure, precise numbers.** Hairline horizontal gridlines only, no chart borders, no background fills. Numbers use tabular figures, consistent decimals and a real minus sign. Colour is reserved for data and for good/bad deltas.
5. **Honest framing.** The page carries a "Simulated past performance" chip, a disclaimer footer and a clear "Fund default / Custom design" state. Research views (the parameter study) are labelled as research, not results.

---

## (b) Theme: `.streamlit/config.toml`

Streamlit 1.67 supports `[theme.light]` and `[theme.dark]`. With both sections, the viewer's light/dark setting picks one. All keys below are checked against `.venv/Lib/site-packages/streamlit/config.py`.

```toml
# code/.streamlit/config.toml
[theme]
font = "Inter:https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap, sans-serif"
headingFont = "Source Serif 4:https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,600&display=swap, serif"
codeFont = "monospace"
baseFontSize = 14
baseRadius = "small"          # 6-8 px corners, factsheet-like, not pill-shaped
showWidgetBorder = true
showSidebarBorder = true

[theme.light]
primaryColor = "#1C5CAB"              # widget accent (slider, active tab, toggles); 4.5:1+ on white
backgroundColor = "#FBFBF9"           # warm paper
secondaryBackgroundColor = "#F3F2EE"  # sidebar, inputs, code
textColor = "#1B1B19"
linkColor = "#1C5CAB"
borderColor = "#E1E0D9"
dataframeBorderColor = "#E8E7E1"
dataframeHeaderBackgroundColor = "#F3F2EE"
greenColor = "#006300"                # st.metric positive delta
redColor = "#B42318"                  # st.metric negative delta
chartCategoricalColors = ["#2A78D6", "#3D3C39", "#E34948", "#EDA100", "#1BAF7A", "#898781"]

[theme.dark]
primaryColor = "#5598E7"
backgroundColor = "#121211"
secondaryBackgroundColor = "#1F1F1D"
textColor = "#F0EFEC"
linkColor = "#5598E7"
borderColor = "#2E2E2B"
dataframeBorderColor = "#2A2A27"
dataframeHeaderBackgroundColor = "#1F1F1D"
greenColor = "#3FB950"
redColor = "#F97066"
chartCategoricalColors = ["#3987E5", "#C3C2B7", "#E66767", "#E09A00", "#199E70", "#898781"]
```

Dark-mode notes: the dark values are separate choices, not an automatic inversion. Strategy blue is lifted to `#3987E5`. The benchmark's ink grey becomes light grey `#C3C2B7`. The page is near-black `#121211` rather than pure black, so hairlines stay visible. If the Google font URLs are unwelcome (offline marking, privacy), put the `.woff2` files in `code/static/`, set `server.enableStaticServing = true` and declare them with `[[theme.fontFaces]]`. The fallback (`sans-serif`, `serif`) is acceptable.

---

## (c) Colour system

### Series: one fixed style per series

The palette was checked with the dataviz palette validator (lightness band, chroma, colour-vision-deficiency (CVD) separation, normal-vision separation, contrast). Eight saturated hues cannot all be told apart under CVD, so the design uses three tiers:

* **Hero:** the Strategy, in saturated blue.
* **Benchmark:** the 40/60 benchmark, in neutral ink. A colourless line cannot be confused with any hue.
* **Context:** four coloured comparison series, plus three traditional allocations in one grey that differ by dash pattern.

The four coloured series (Strategy, GDX, Gold, Konwave) pass all-pairs checks in light mode. Their worst CVD pair is ΔE 6.9, which is legal only with a second cue, so each series also has a **direct end-of-line label** and, for Konwave, a dash pattern.

| Series (exact name in `core.benchmarks`) | Short label | Light | Dark | Line | Tier |
|---|---|---|---|---|---|
| `Strategy` | Strategy | `#2A78D6` | `#3987E5` | solid 2.5 px | hero |
| `40% GDX / 60% IEF` | Benchmark | `#3D3C39` | `#C3C2B7` | solid 2.0 px | benchmark |
| `GDX (VanEck Gold Miners)` | GDX | `#E34948` | `#E66767` | solid 1.5 px | context |
| `GLD (LBMA gold proxy)` | Gold | `#EDA100` | `#E09A00` | solid 1.5 px | context |
| `Konwave Gold Equity (B USD)` | Konwave | `#1BAF7A` | `#199E70` | dash-dot 1.5 px | context (peer) |
| `60/40 ACWI/AGG` | 60/40 ACWI/AGG | `#898781` | `#898781` | dash 1.25 px | context (grey) |
| `40/60 ACWI/AGG` | 40/60 ACWI/AGG | `#898781` | `#898781` | dot 1.25 px | context (grey) |
| `100% IEF` | IEF | `#898781` | `#898781` | long-dash 1.25 px | context (grey) |

Validator caveats: Gold `#EDA100` (2.1:1), Konwave `#1BAF7A` (2.7:1) and GDX are below 3:1 contrast on white. The rule this triggers is that they must never carry text and always need a direct label or a table view, and both are part of the spec. Dark Gold `#E09A00` sits slightly above the dark lightness band (it reads bright), which suits gold. Text is never set in a series colour. Labels, legends and values use text colours, and a coloured swatch beside them carries identity.

When the bond sleeve mixes two ETFs, or a new peer is added, do **not** generate a new hue. Draw it in context grey with a new dash, or put it in a table.

### Semantic colours (reserved, never used for a series)

| Role | Light | Dark | Use |
|---|---|---|---|
| Positive delta text | `#006300` on `#E7F3E7` | `#3FB950` on `#16301C` | KPI deltas, "Diff." columns |
| Negative delta text | `#B42318` on `#FBEAE8` | `#F97066` on `#3A1A17` | same |
| Neutral delta | `#52514E` on `#EFEEE9` | `#C3C2B7` on `#2A2A27` | volatility, beta, "not significant" |
| Diverging, negative pole | `#B35806` (ochre) | `#D97A2B` | calendar-year heat map, excess-return bars |
| Diverging, midpoint | `#F0EFEC` | `#383835` | 0% |
| Diverging, positive pole | `#2A78D6` | `#3987E5` | same |
| Sequential (magnitude) | `#EAF2FC → #9EC5F4 → #5598E7 → #1C5CAB → #0D366B` | reversed lightness | parameter-study heat map, membership grid |
| Drawdown | Strategy area `rgba(42,120,214,.16)` + 2 px line; benchmark line only | `rgba(57,135,229,.22)` | drawdown chart |
| Simulation / warning chip | `#8A5A00` on `#FDF3DC` | `#F0B429` on `#3A2E12` | "Simulated past performance" |

Red and green never fill chart areas. They appear only as delta text, so they cannot be confused with GDX red. `RdYlGn` is removed everywhere because it fails for red-green colour blindness.

### Neutrals

| Token | Light | Dark |
|---|---|---|
| page | `#FBFBF9` | `#121211` |
| card / chart surface | `#FFFFFF` (in charts: transparent) | `#1A1A19` |
| text primary | `#1B1B19` | `#F0EFEC` |
| text secondary | `#52514E` | `#C3C2B7` |
| muted (axis ticks, captions) | `#6F6D66` | `#9C9A92` |
| gridline (hairline) | `#ECEBE5` | `#2A2A27` |
| axis line | `#C3C2B7` | `#45453F` |
| border | `#E1E0D9` | `#2E2E2B` |

---

## (d) Typography and number formatting

**Faces.** Inter for UI, body, tables and chart text. Source Serif 4 (600) **only** for the page title and the notebook title, which gives a research-house masthead feel. Streamlit draws `st.dataframe` on a canvas with the theme font. For HTML snippets, add `font-variant-numeric: tabular-nums`.

**Sizes (app).** Page title 32-34 px serif. Eyebrow line 12 px uppercase with letter-spacing .06em, muted. Lede 14.5 px secondary. Tab labels 14 px. KPI value 26 px semibold. KPI label and compare line 12 px. Chart title 15 px semibold (plotly 14). Chart subtitle 12.5 px muted. Axis ticks 11 px muted. Captions 12 px muted.

**Number rules (app and notebook, one helper module):**

| Quantity | Format | Example |
|---|---|---|
| Returns, volatility, alpha, drawdown, TE | 1 dp % | `8.2%`, `−33.7%` |
| Differences of percentages | signed, 1 dp, **pp** | `+0.9 pp`, `−0.5` in tables headed "Diff., pp" |
| Sharpe, Sortino, IR, beta, capture, correlation | 2 dp | `0.45`, `0.99` |
| t-statistics | 2 dp, labelled "t-stat" in the delta line | `t-stat 1.69` |
| Growth of $1 | `$` + 2 dp in hover; axis `$1 $2 $4 $8` | `$8.21` |
| Market cap | `$` + 1 dp + `bn` | `$54.3bn` |
| Costs | bps integer, or % to 2 dp | `5 bps`, `0.07%` |
| Turnover | 0 dp % | `38% a year` |
| Months | integer | `51` |
| Dates | `Mon YYYY`; full date only for "as of" | `Feb 2000`, `31 Oct 2026` |
| Missing | en dash `–`; "not yet" for unrecovered drawdowns | |

* Use the Unicode minus `−` (U+2212), never a hyphen: `f"{x:.1%}".replace("-", "−")`.
* Right-align numbers, left-align names. No colour on plain table numbers except "Diff." columns (green/red text) and the calendar heat map.
* Write the Strategy row in bold. List rows in the fixed series order (Strategy, benchmark, then the table order above), never sorted by value.

---

## (e) App information architecture

### First screen (above the fold, desktop)

1. **Masthead.** Eyebrow "Systematic equity & Treasury strategy · Nova SBE 2270 Financial Modeling", serif title "Gold Miners & Treasuries", then a one-sentence lede generated from the settings, as today's caption but shorter. The fee and period move to chips.
2. **Chips row.** `✓ Fund default design` (green) or `Custom design · Reset` (amber) · `Simulated past performance` · `Feb 2000 – Oct 2026 · monthly, USD` · `Net of 0.15% fee and trading costs`.
3. **KPI strip, six bordered tiles.** CAGR · Volatility · Sharpe · Alpha (annual) · Beta · Max drawdown. Each tile shows the **strategy value large**, then "Bmk x" with a delta chip. Use Alpha's compare line for the t-stat with a "not sig. at 5%" chip when |t| < 1.96. Volatility and beta deltas are neutral grey. Use a horizontal wrapping container: 6 tiles across on desktop, 3 on a laptop, 2 on a phone. One caption below names the benchmark.
4. **Tabs**, Overview open by default.

### Sidebar vs top controls

* **Sidebar = "Strategy design"**, the settings that change the fund. Group them in expanders, with the first two open:
  * Portfolio: miner share, N, weighting.
  * Universe: HQ markets, silver, royalty.
  * Bond sleeve (collapsed).
  * Rebalancing, fees & costs (collapsed; trading costs nested).
  * Analysis settings (collapsed): alpha benchmark, data source.

  Put a full-width **"Reset to fund defaults"** button at the top.
* **In-page controls = "view" settings** that never change results: period (segmented control `1Y 3Y 5Y 10Y Since 2000`), log scale toggle, and "Compare with" pills. They sit in one row above each chart. The sidebar `Series shown` multiselect is replaced by these pills and stored in `st.session_state["compare"]`, so the choice carries across tabs.
* The **start-date select_slider** is replaced by the segmented control. A free start date can live in a small `st.popover("Custom start")` for power users.

### Tabs (order, names, content)

| # | Tab | Was | Default-visible | Opt-in |
|---|---|---|---|---|
| 1 | **Overview** | Performance | Growth of $1 (log, since 2000, Strategy + Benchmark); Fund facts card; trailing returns (Strategy / Bmk / Diff) | comparison pills, period |
| 2 | **Returns** | Returns | Trailing returns table (all compared series); calendar-year heat-map table; Strategy-minus-benchmark-by-year bars | — |
| 3 | **Risk & drawdowns** | Drawdowns | Drawdown chart (Strategy shaded + benchmark line); five deepest drawdowns side by side | GDX/others via pills |
| 4 | **Benchmarks & peers** | Compare | Measures table, with a segmented control switching column groups *Return · Risk · Relative*; risk/return scatter (Vol × CAGR) | axis choice in a popover |
| 5 | **Portfolio** | Holdings & costs | Current holdings (weight as an in-cell bar); turnover and cost tiles; membership timeline | — |
| 6 | **Design research** | Parameter study | Banner "Research, not results"; heat map with the current design outlined; ranking table | metric/period/axes in an expander |
| 7 | **Methodology** | Data & limitations | Data, stand-ins, cleaning, definitions (moved from the Compare expander), limitations | — |

**Footer** (outside the tabs, every view): a divider, then a 12 px muted paragraph: "**Simulated past performance.** Results come from a backtest of a systematic rule on historical data, net of an assumed 0.15% all-in fee and trading costs; they are not the record of a real fund and are not a guide to future returns. Benchmarks are investable ETFs (stand-ins before launch); peer returns are net of their own fees. Data: Morningstar Direct (licensed, not redistributed), Yahoo Finance, SEC EDGAR. Nova SBE · 2270 Financial Modeling · Group project. Educational material, not investment advice."

### Per tab: layout and chart styling

All charts use the `gmt_light` / `gmt_dark` plotly template ((g) below). That means: transparent background, Inter 12, title left, horizontal hairline grid only, no vertical grid, x-axis line and outside ticks, `hovermode="x unified"`, legend **above** the plot on the left, horizontal. The modebar is hidden except for download (`config={"displaylogo": False, "modeBarButtonsToRemove": [...]}`), and `width="stretch"`.

**1 Overview.** `st.columns([2.2, 1], gap="medium")`.

* **Left (card).**
  * Finding title and subtitle, then the controls row (segmented period + log toggle), then the pills row, then the chart.
  * Chart: height 380 (300 on narrow screens, if `st.context` reports a small viewport; otherwise 360 everywhere).
    * **Log y-axis by default.** Ticks `$1 $2 $4 $8` (`tickvals` doubling, `tickprefix="$"`).
    * Strategy drawn last, so it sits on top.
    * A **direct label** at each line end (annotation, `xanchor="left"`, `xshift=6`, text colour primary, Strategy in semibold), plus a 6 px end dot.
    * Right margin 100 px for the labels.
    * The legend stays as well, for accessibility.
  * Below the chart: the caption "Annualised, Feb 2000 – Oct 2026: Strategy 8.2% · Benchmark 7.3% ·…".
* **Right column.**
  * "Fund facts" card: a definition list built with `st.html` that inherits theme colours. Rows: holdings, sleeves, rebalancing, fee, turnover, benchmark, data.
  * "Trailing returns to 31 Oct 2026" card: a 6×3 `st.dataframe`, with periods as rows, columns Strategy / Bmk / Diff. (pp), and Diff. coloured green or red.

**2 Returns.**

* (i) Trailing returns `st.dataframe`: series as rows in the fixed order, periods as columns, Strategy bold, plus a final "Strategy − Bmk (pp)" row. **Drop the grouped bar chart**: 6 periods × 8 series is unreadable and duplicates the table.
* (ii) Calendar-year table.
  * Years as rows, newest first.
  * Columns: Strategy, Bmk, Diff, then the compared series.
  * Diverging fill ochre ↔ `#F0EFEC` ↔ blue, capped at ±40%, via `background_gradient(cmap=DIVERGING, vmin=-.4, vmax=.4)`.
  * Height = all rows, no inner scroll on desktop.
* (iii) "Strategy minus benchmark, by year" bars.
  * Blue above zero, ochre below; bar gap 0.35.
  * Zero line `#C3C2B7`.
  * Value labels only on the 5 largest bars in absolute size.
  * Finding title: "The strategy beat its benchmark in 15 of 26 calendar years".

**3 Risk & drawdowns.**

* Drawdown chart.
  * Strategy as a filled area (`fill="tozeroy"`, fillcolor at 16% alpha) with a 2 px blue line.
  * Benchmark as a 2 px ink line with no fill. Never two overlapping translucent fills.
  * Y ticks `0% −10% −20% −30% −40%`, hover `.1%`.
  * Shade the worst episode with a `vrect` (`#000` at 4% opacity) and an annotation "2011–15 gold bust".
* Below: two tables, "Five deepest drawdowns · Strategy" and "· Bmk", in `st.columns(2)`, which stack on a phone.
  * Short headers: Peak, Trough, Recovery, Depth, To trough (m), To recover (m).
  * Deepest row bold.

**4 Benchmarks & peers.**

* Measures table: `st.segmented_control(["Return", "Risk", "Relative to benchmark"])` selects the column subset, so the table never needs horizontal scrolling on a laptop. Series as rows, Strategy bold.
* Scatter.
  * Fixed series colours, marker size 12 with a 1.5 px white ring.
  * **Text labels beside points**, no legend.
  * Faint dotted reference lines through the benchmark point.
  * Axis selectors moved into `st.popover("Change axes")`.
* Definitions move to Methodology.

**5 Portfolio.**

* `st.columns([3, 2])`. Left: the holdings table with `column_config`:
  * Company (text).
  * HQ (text, 2-letter or short country).
  * Market cap as `NumberColumn(format="$%.1fbn")`.
  * Weight as `ProgressColumn(min_value=0, max_value=0.15, format="percent")`.
* Right: two `st.metric(border=True)` tiles (Turnover per year, Trading cost per year) and the definition caption.
* Membership timeline below, full width.
  * Cells in Strategy blue on a `#F0EFEC` track (dark: `#262624`), `xgap=1, ygap=2`.
  * X ticks every 5 years.
  * Names sorted by first entry date, not by count, so the reader can follow the history.
  * Hover "Barrick Gold · held Q3 2011".

**6 Design research.**

* Starts with a bordered container: "**Research, not results.** 720 design variants, ranked on 2000–2017, checked on 2018–2026. The fund's design was fixed before the out-of-sample check." (Keep the existing wording if that last claim is not accurate.)
* Heat map.
  * Sequential blue scale for Sharpe, return and alpha.
  * For drawdown, the reversed scale, so darker always means "better".
  * 11 px cell text in contrasting ink.
  * The current design outlined with a 2 px primary rectangle (`fig.add_shape(type="rect", ...)`).
  * Thin colourbar on the right, titled with the metric.
* Ranking table: the current design's row highlighted (bold + `#E6EFFB` background).

**7 Methodology.**

* Three headed sections: Data · Construction & costs · Definitions.
* Use the existing bullet text. Turn the definitions into a two-column table (Measure | Definition).
* The license note sits last.

**Tables, general.** `hide_index=True` where the index is not a label. Show Series as the first, pinned column (`column_config={"Series": st.column_config.TextColumn(pinned=True)}`). Use `width="stretch"`. Height = rows × 35 + 38, so there is never an inner scrollbar under 15 rows.

---

## (f) Notebook figure style

### Figure set (numbered in order of appearance)

The titles below are example wording: compute every number from the results.

| Fig | Section | Content | Size (in) | Finding-style title (computed) |
|---|---|---|---|---|
| 1 | 4.1 | Top-10 membership grid, Strategy blue on grey track | 10 × (0.26·n + 1) | "Figure 1. 23 miners have been in the top 10; Newmont and Barrick throughout" |
| 2 | 5 | Growth of $1, **log**, Strategy + Bmk coloured, GDX/Gold coloured thin, ACWI/AGG/IEF grey dashes, end labels, no legend box | 10 × 4.2 | "Figure 2. $1 grew to $8.2 in the strategy and $6.6 in its benchmark" |
| 3 | 6 | Return, volatility, Sharpe: three-panel **dot plot** (one row per series, Strategy dot blue, Bmk ink, rest grey), shared row order | 10 × 3.4 | "Figure 3. Similar risk to the benchmark, higher return" |
| 4 | 7 | Drawdowns: Strategy shaded, Bmk and GDX lines | 10 × 3.2 | "Figure 4. The deepest fall was −33.7% (2011–15) vs −37.1% for the benchmark" |
| 5 | 9 | Parameter heat map, sequential Blues, default design outlined | 8 × 3.4 | "Figure 5. Sharpe ratio rises with the miner share and is flat in N" |
| 6 | 10 | Growth of $1 by start date and data source (log), Morningstar solid, Yahoo dashed, colour = start year from the sequential blues | 10 × 4 | "Figure 6. Yahoo-only data overstates returns by x pp a year (survivorship)" |

Each figure has:

* A **finding title** (suptitle, left, semibold 11 pt) that begins "Figure n.".
* A **subtitle** on the axes (9 pt, muted): measure, scale and period, e.g. "Growth of $1, log scale, monthly, Feb 2000 – Oct 2026, net of fees and costs".
* A **source line** bottom-left (7.5 pt, muted), via `fig.supxlabel` so constrained layout reserves space for it.

Tables are numbered "Table n." through `Styler.set_caption`. Drop the `plt.tight_layout()` calls, because constrained layout is on.

### rcParams and helpers (one cell after Section 2; the dicts live in `core.py`)

See (g) items 2 and 9 for the code.

---

## (g) Prioritised implementation list

Effort: S < 1 h, M 1–3 h, L > 3 h. P1 items alone give 80% of the new look (about 4 h).

| # | Pri | Effort | File | Change |
|---|---|---|---|---|
| 1 | P1 | S | `code/.streamlit/config.toml` (new) | Paste the theme from (b). |
| 2 | P1 | S | `core.py` (end of the constants block) | Add `SERIES`, `SERIES_ORDER`, `SEMANTIC`, `DIVERGING`, `SEQUENTIAL` and `MPL_RC` (code below; plain dicts, no new imports). The notebook copies `core.py`, so both share one palette. |
| 3 | P1 | M | `app.py` (top) | Add `MODE = st.context.theme.type or "light"`, `make_template(MODE)` (code below), `style(name)`, `fmt_pct()`. Replace every `st.plotly_chart(fig, use_container_width=True)` with `show(fig)`, which calls `st.plotly_chart(fig, theme=None, width="stretch", config=PLOTLY_CONFIG)`. |
| 4 | P1 | M | `app.py` Performance tab, then all charts | Draw every trace through `add_series(fig, name, x, y)`, which sets colour, dash, width and hover from `SERIES`. Remove `px` default colours (`px.bar(..., color="Series")` gets `color_discrete_map={n: style(n)["color"] ...}`). Add `end_labels(fig, wealth)`. Make log the default. |
| 5 | P1 | M | `app.py` masthead + KPI strip (lines 131-148) | Replace `st.title`/`st.caption`/`st.columns(6)` with the masthead (`st.html`) and the KPI loop (code below). |
| 6 | P1 | S | `app.py` (end) | Footer disclaimer (text in (e)). |
| 7 | P2 | M | `app.py` sidebar (53-117) | Regroup into expanders, add widget `key=`s, a "Reset to fund defaults" button (`on_click` clears those keys) and the `is_default` flag for the chip. Move `Series shown` out of the sidebar (item 8). |
| 8 | P2 | M | `app.py` Overview | `st.columns([2.2, 1])`. Left: `st.segmented_control` period + `st.toggle` log + `st.pills("Compare with", OPTIONAL, selection_mode="multi", key="compare")` + chart. Right: Fund facts (`st.html`) + compact trailing table. |
| 9 | P2 | S | `app.py` `st.tabs` | Rename and reorder as in (e). Move the Definitions expander to Methodology. |
| 10 | P2 | S | `app.py` Returns | Remove the grouped bar. Calendar `background_gradient(cmap=DIVERGING_CMAP, vmin=-.4, vmax=.4)`. Excess bars coloured by sign. |
| 11 | P2 | S | `app.py` Risk | Strategy-only fill, benchmark line, worst-episode `vrect`, short table headers. |
| 12 | P2 | S | `app.py` Design research and Portfolio | Sequential `SEQUENTIAL` colourscale; current-design outline; `ProgressColumn` weights; membership grid in Strategy blue. |
| 13 | P3 | M | `build_notebook.py` | Insert a "Figure style" cell after Section 2 (code below). Rewrite the 6 figure cells to use `SERIES` colours, `titled()`, `end_labels()` and finding titles. Replace `RdYlGn`/`Greys`. Wrap tables with `table()`. |
| 14 | P3 | S | `app.py` Benchmarks & peers | Column-group segmented control; scatter text labels; axes in a popover. |

### Code: `core.py` style constants (item 2)

```python
# --------------------------------------------------------------------------- presentation
# One fixed style per series, used by the Streamlit app and the notebook.
SERIES = {  # name: (light, dark, dash, width, short label)
    "Strategy":                    ("#2A78D6", "#3987E5", "solid",    2.5,  "Strategy"),
    PRIMARY_BENCH:                 ("#3D3C39", "#C3C2B7", "solid",    2.0,  "Benchmark"),
    "GDX (VanEck Gold Miners)":    ("#E34948", "#E66767", "solid",    1.5,  "GDX"),
    "GLD (LBMA gold proxy)":       ("#EDA100", "#E09A00", "solid",    1.5,  "Gold"),
    "Konwave Gold Equity (B USD)": ("#1BAF7A", "#199E70", "dashdot",  1.5,  "Konwave"),
    "60/40 ACWI/AGG":              ("#898781", "#898781", "dash",     1.25, "60/40 ACWI/AGG"),
    "40/60 ACWI/AGG":              ("#898781", "#898781", "dot",      1.25, "40/60 ACWI/AGG"),
    "100% IEF":                    ("#898781", "#898781", "longdash", 1.25, "IEF"),
}
SERIES_ORDER = list(SERIES)
OTHER_SERIES = ("#898781", "#898781", "dash", 1.25, None)       # anything not listed: grey, never a new hue
SEMANTIC = {"light": {"pos": "#006300", "neg": "#B42318", "neutral": "#52514E", "text": "#1B1B19",
                      "text2": "#52514E", "muted": "#6F6D66", "grid": "#ECEBE5", "axis": "#C3C2B7",
                      "border": "#E1E0D9", "surface": "#FFFFFF", "track": "#F0EFEC", "accent": "#1C5CAB"},
            "dark":  {"pos": "#3FB950", "neg": "#F97066", "neutral": "#C3C2B7", "text": "#F0EFEC",
                      "text2": "#C3C2B7", "muted": "#9C9A92", "grid": "#2A2A27", "axis": "#45453F",
                      "border": "#2E2E2B", "surface": "#1A1A19", "track": "#262624", "accent": "#5598E7"}}
DIVERGING = ["#B35806", "#E3A36B", "#F0EFEC", "#86B6EF", "#2A78D6"]       # negative -> 0 -> positive
SEQUENTIAL = ["#EAF2FC", "#9EC5F4", "#5598E7", "#1C5CAB", "#0D366B"]      # low -> high

# matplotlib style for the notebook (plain dict: no matplotlib import needed here)
MPL_RC = {
    "figure.figsize": (10, 4.2), "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
    "figure.facecolor": "white", "axes.facecolor": "white", "figure.constrained_layout.use": True,
    "font.family": "sans-serif",
    "font.sans-serif": ["Inter", "Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 9.5, "text.color": "#1B1B19",
    "axes.titlesize": 9, "axes.titleweight": "normal", "axes.titlelocation": "left", "axes.titlepad": 6,
    "axes.titlecolor": "#6F6D66",
    "figure.titlesize": 11.5, "figure.titleweight": "semibold",
    "axes.labelsize": 9, "axes.labelcolor": "#52514E",
    "axes.edgecolor": "#C3C2B7", "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
    "grid.color": "#ECEBE5", "grid.linewidth": 0.7, "grid.linestyle": "-",
    "xtick.color": "#6F6D66", "ytick.color": "#6F6D66", "xtick.labelcolor": "#6F6D66",
    "ytick.labelcolor": "#6F6D66", "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "xtick.major.size": 3, "xtick.major.width": 0.8, "ytick.major.size": 0, "ytick.minor.size": 0,
    "ytick.major.pad": 3,
    "lines.linewidth": 1.5, "lines.solid_capstyle": "round", "lines.dash_capstyle": "round",
    "legend.frameon": False, "legend.fontsize": 8.5, "legend.loc": "upper left",
    "legend.handlelength": 1.8, "legend.borderaxespad": 0.2,
    "image.cmap": "Blues", "axes.formatter.use_mathtext": False,
    "axes.prop_cycle": None,   # set in the notebook with cycler (see helper cell)
}
```

### Code: `app.py` plotly template and helpers (items 3-4)

```python
import plotly.io as pio

MODE = "dark" if st.context.theme.type == "dark" else "light"     # None on first paint -> light
C = core.SEMANTIC[MODE]
FONT = "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, Arial, sans-serif"


def make_template(mode: str) -> go.layout.Template:
    c = core.SEMANTIC[mode]
    return go.layout.Template(layout=dict(
        font=dict(family=FONT, size=12, color=c["text2"]),
        title=dict(font=dict(family=FONT, size=14, color=c["text"], weight=600),
                   x=0, xanchor="left", xref="paper", y=0.98, yanchor="top", yref="container",
                   subtitle=dict(font=dict(size=12, color=c["muted"]))),   # legend sits below it, above the plot
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=[core.SERIES[n][0 if mode == "light" else 1] for n in core.SERIES_ORDER],
        separators=".,",
        margin=dict(l=8, r=8, t=88, b=8, autoexpand=True),     # t=40 for charts without a title
        hovermode="x unified",
        hoverlabel=dict(bgcolor=c["surface"], bordercolor=c["axis"], namelength=-1,
                        font=dict(family=FONT, size=12, color=c["text"])),
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom",
                    bgcolor="rgba(0,0,0,0)", font=dict(size=11, color=c["text2"]),
                    itemclick="toggle", itemdoubleclick="toggleothers", title_text="",
                    itemwidth=30, tracegroupgap=4),
        xaxis=dict(showgrid=False, zeroline=False, showline=True, linecolor=c["axis"], linewidth=1,
                   ticks="outside", ticklen=4, tickcolor=c["axis"], tickfont=dict(size=11, color=c["muted"]),
                   title=dict(font=dict(size=11, color=c["muted"]), standoff=8), automargin=True,
                   showspikes=True, spikemode="across", spikesnap="cursor", spikethickness=1,
                   spikedash="dot", spikecolor=c["axis"], hoverformat="%b %Y"),
        yaxis=dict(showgrid=True, gridcolor=c["grid"], gridwidth=1, zeroline=False, showline=False,
                   ticks="", tickfont=dict(size=11, color=c["muted"]), automargin=True,
                   title=dict(text="", font=dict(size=11, color=c["muted"]), standoff=8)),
        coloraxis=dict(colorbar=dict(thickness=10, outlinewidth=0, len=0.8,
                                     tickfont=dict(size=10, color=c["muted"]))),
        bargap=0.35, bargroupgap=0.08,
        shapedefaults=dict(line=dict(color=c["axis"], width=1)),
        annotationdefaults=dict(font=dict(size=11, color=c["text2"]), showarrow=False),
    ), data=dict(
        scatter=[go.Scatter(line=dict(width=1.5), marker=dict(size=8, line=dict(width=1.5, color=c["surface"])))],
        bar=[go.Bar(marker=dict(line=dict(width=0)))],
        heatmap=[go.Heatmap(colorscale=core.SEQUENTIAL, xgap=1, ygap=1)],
    ))


pio.templates["gmt"] = make_template(MODE)
pio.templates.default = "gmt"
PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d",
                 "zoomIn2d", "zoomOut2d"], "toImageButtonOptions": {"format": "png", "scale": 2}}


def style(name):
    light, dark, dash, width, short = core.SERIES.get(name, core.OTHER_SERIES)
    return dict(color=light if MODE == "light" else dark, dash=dash, width=width, short=short or name)


def add_series(fig, name, x, y, hover=".2f", prefix="", **kw):
    s = style(name)
    fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines",
                             line=dict(color=s["color"], dash=s["dash"], width=s["width"]),
                             hovertemplate=f"{prefix}%{{y:{hover}}}", **kw))


def end_labels(fig, frame, fmt=lambda v: ""):
    """Direct labels at line ends, nudged apart so they never overlap."""
    last = frame.ffill().iloc[-1].sort_values()
    for name, v in last.items():
        s = style(name)
        fig.add_annotation(x=frame.index[-1], y=v, text=f"<b>{s['short']}</b>" if name == "Strategy" else s["short"],
                           xanchor="left", xshift=8, yanchor="middle", font=dict(color=C["text"], size=11))
        fig.add_trace(go.Scatter(x=[frame.index[-1]], y=[v], mode="markers", showlegend=False, hoverinfo="skip",
                                 marker=dict(size=7 if name == "Strategy" else 5, color=s["color"])))
    fig.update_layout(margin=dict(r=110))
    # with many series, nudge labels apart in pixel space; or show labels for Strategy + Bmk only


def show(fig, height=None):
    if height:
        fig.update_layout(height=height)
    st.plotly_chart(fig, theme=None, width="stretch", config=PLOTLY_CONFIG)


def fmt_pct(x, d=1, signed=False):
    s = f"{x:+.{d}%}" if signed else f"{x:.{d}%}"
    return s.replace("-", "−")
```

Growth chart (Overview):

```python
fig = go.Figure()
for name in reversed(shown):                       # Strategy drawn last = on top
    add_series(fig, name, wealth.index, wealth[name], hover=".2f", prefix="$")
end_labels(fig, wealth[shown])
fig.update_layout(title=dict(text=finding, subtitle=dict(text=f"Growth of $1, {'log' if log else 'linear'} "
                  f"scale · {wealth.index[0]:%b %Y} – {wealth.index[-1]:%b %Y} · net of fees and costs")),
                  yaxis=dict(type="log" if log else "linear", tickprefix="$",
                             tickvals=[0.25, 0.5, 1, 2, 4, 8, 16, 32] if log else None))
show(fig, height=380)
```

### Code: masthead and KPI strip (item 5)

```python
st.html(f"""
<div style="font-size:12px;letter-spacing:.06em;text-transform:uppercase;opacity:.65;font-weight:600">
  Systematic equity &amp; Treasury strategy · Nova SBE 2270 Financial Modeling</div>""")
st.title("Gold Miners & Treasuries")     # headingFont = Source Serif 4
st.markdown(lede)                         # one sentence built from the settings
chips = [":green-badge[✓ Fund default design]" if is_default else ":orange-badge[Custom design]",
         ":orange-badge[Simulated past performance]",
         f":gray-badge[{strat.index[0]:%b %Y} – {strat.index[-1]:%b %Y} · monthly, USD]",
         f":gray-badge[Net of {fee_pct:.2f}% fee and trading costs]"]
st.markdown(" ".join(chips))

b = perf_all.loc[bench_choice]
tiles = [("CAGR", fmt_pct(s["CAGR"]), f"{(s['CAGR'] - b['CAGR']) * 100:+.1f} pp", f"vs {fmt_pct(b['CAGR'])}", "normal"),
         ("Volatility", fmt_pct(s["Ann. volatility"]),
          f"{(s['Ann. volatility'] - b['Ann. volatility']) * 100:+.1f} pp", f"vs {fmt_pct(b['Ann. volatility'])}", "off"),
         ("Sharpe ratio", f"{s['Sharpe ratio']:.2f}", f"{s['Sharpe ratio'] - b['Sharpe ratio']:+.2f}",
          f"vs {b['Sharpe ratio']:.2f}", "normal"),
         ("Alpha, annual", fmt_pct(s["Alpha (ann.)"]), f"t-stat {s['Alpha t-stat']:.2f}",
          "significant at 5%" if abs(s["Alpha t-stat"]) >= 1.96 else "not sig. at 5%", "off"),
         ("Beta", f"{s['Beta']:.2f}", None, None, "off"),
         ("Max drawdown", fmt_pct(s["Max drawdown"]),
          f"{(s['Max drawdown'] - b['Max drawdown']) * 100:+.1f} pp", f"vs {fmt_pct(b['Max drawdown'])}", "normal")]
with st.container(horizontal=True, gap="small"):       # wraps: 6 across desktop, 2 on a phone
    for label, value, delta, desc, color in tiles:
        st.metric(label, value, delta, delta_color=color, delta_description=desc, border=True,
                  width=172, delta_arrow="off" if color == "off" else "auto")
st.caption(f"Benchmark: {bench_choice}. Alpha and beta from OLS of monthly excess returns.")
```

Notes:

* "CAGR" here is the `CAGR` column of `performance_table(extended=True)`. Today's first tile shows `Ann. return`, an arithmetic mean ×12 (9.2% in the running app, against a CAGR of 8.2%). The tile label must match the number, so use whichever measure the prospectus reports and name it accordingly.
* If `st.container(horizontal=True)` does not wrap the tiles at phone width, fall back to two `st.columns(3)` rows.

### Code: notebook "Figure style" cell (item 13)

```python
import matplotlib as mpl, matplotlib.pyplot as plt
from cycler import cycler
mpl.rcParams.update({k: v for k, v in MPL_RC.items() if v is not None})
mpl.rcParams["axes.prop_cycle"] = cycler(color=[SERIES[n][0] for n in SERIES_ORDER])
SOURCE = ("Source: Morningstar Direct, Yahoo Finance, SEC EDGAR; group calculations. "
          "Simulated: net of 0.15% fee and trading costs. USD, monthly.")
_fig_n, _tab_n = [0], [0]


def sstyle(name):
    light, _, dash, width, short = SERIES.get(name, OTHER_SERIES)
    return dict(color=light, lw=width, ls={"solid": "-", "dash": "--", "dot": ":", "longdash": (0, (8, 3)),
                                           "dashdot": "-."}[dash], label=short or name)


def titled(fig, finding, subtitle=None, ax=None, source=SOURCE):
    _fig_n[0] += 1
    fig.suptitle(f"Figure {_fig_n[0]}. {finding}", x=0.01, ha="left")
    if subtitle:
        (ax or fig.axes[0]).set_title(subtitle)
    fig.supxlabel(source, x=0.01, ha="left", fontsize=7.5, color="#6F6D66")


def end_labels(ax, frame, min_gap_frac=0.035, log=False):
    """Direct labels at the right end of each line, pushed apart vertically."""
    last = frame.ffill().iloc[-1].sort_values()
    lo, hi = ax.get_ylim()
    f = np.log if log else (lambda v: v)
    gap = (f(hi) - f(lo)) * min_gap_frac
    pos, prev = {}, -np.inf
    for n, v in last.items():
        y = max(f(v), prev + gap); pos[n] = y; prev = y
    for n, y in pos.items():
        s = sstyle(n)
        ax.annotate(s["label"], xy=(frame.index[-1], np.exp(y) if log else y), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color="#1B1B19",
                    fontweight="semibold" if n == "Strategy" else "normal", annotation_clip=False)


def table(df, fmt, caption, bold="Strategy"):
    _tab_n[0] += 1
    sty = (df.style.format(fmt, na_rep="–")
           .set_caption(f"Table {_tab_n[0]}. {caption}")
           .set_table_styles([
               {"selector": "caption", "props": "caption-side:top;text-align:left;font-weight:600;"
                                                "font-size:12px;padding:0 0 6px 0"},
               {"selector": "th", "props": "font-weight:600;text-align:right;padding:4px 10px;"
                                           "border-bottom:1px solid #C3C2B7"},
               {"selector": "th.row_heading", "props": "text-align:left;font-weight:400"},
               {"selector": "td", "props": "text-align:right;padding:4px 10px;font-variant-numeric:tabular-nums"},
               {"selector": "tbody tr:last-child td, tbody tr:last-child th",
                "props": "border-bottom:1px solid #C3C2B7"}]))
    if bold in df.index:
        sty = sty.apply(lambda r: ["font-weight:600" if r.name == bold else ""] * len(r), axis=1)
    return sty
```

Example (Figure 2, replaces Section 5's cell):

```python
wealth = cumulative(series)
fig, ax = plt.subplots(figsize=(10, 4.2))
for c in reversed(wealth.columns):                    # Strategy drawn last
    ax.plot(wealth.index, wealth[c], **sstyle(c))
ax.set_yscale("log"); ax.yaxis.set_major_locator(mpl.ticker.FixedLocator([0.5, 1, 2, 4, 8, 16]))
ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"${v:g}"))
ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter()); ax.tick_params(axis="y", which="minor", length=0)
ax.set_xlim(wealth.index[0], wealth.index[-1]); ax.margins(x=0)
end_labels(ax, wealth, log=True)
titled(fig, f"$1 grew to ${wealth['Strategy'].iloc[-1]:.1f} in the strategy and "
            f"${wealth[PRIMARY_BENCH].iloc[-1]:.1f} in its benchmark",
       f"Growth of $1, log scale, {wealth.index[0]:%b %Y} – {wealth.index[-1]:%b %Y}")
plt.show()
```

Membership (Figure 1): `ax.imshow(held.T, cmap=mpl.colors.ListedColormap(["#F0EFEC", SERIES["Strategy"][0]]), aspect="auto", interpolation="nearest")`, y labels 8 pt, `ax.grid(False)`. Heat map (Figure 5): `cmap=mpl.colors.LinearSegmentedColormap.from_list("seq", SEQUENTIAL)`. Cell text is white when the value is above the midpoint, ink otherwise. Outline the default design with `ax.add_patch(plt.Rectangle((j-.5, i-.5), 1, 1, fill=False, lw=2, ec="#1B1B19"))`. Calendar or diverging uses: `LinearSegmentedColormap.from_list("div", DIVERGING)` with `TwoSlopeNorm(0)`.

### Acceptance checks (for whoever implements)

* The same series has the same colour in every tab, in the notebook, and after toggling series on and off.
* Light and dark: no black-on-black benchmark line. Gridlines visible but faint. Chips readable.
* At 375 px width: KPI tiles 2 per row, no page-level horizontal scroll, chart end labels inside the card, tabs scroll sideways.
* No `RdYlGn`, `Greys` or plotly default blue/orange left (`grep -n "RdYlGn\|Greys\|#1f77b4\|#ff7f0e" app.py build_notebook.py`).
* Every notebook figure starts with "Figure n." and every styled table with "Table n.". Numbers in titles come from variables, not typed text.
