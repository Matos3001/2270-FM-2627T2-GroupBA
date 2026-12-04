"""Streamlit app: NovaSBE Bullion & Bond strategy explorer.

Uses core.py, the same code as the notebook. Run from this folder (so .streamlit/config.toml, the
theme, is used):  streamlit run app.py
"""
from html import escape as esc
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

import core

st.set_page_config(page_title="NovaSBE Bullion & Bond", page_icon="⛏️", layout="wide")

# ---------------------------------------------------------------- look (see .streamlit/config.toml)
# One plotly template for every chart and one fixed style per series (core.SERIES), so a series has the
# same colour in every tab and in the notebook.
#
# Light and dark mode: the viewer can switch theme in the menu at any time and Streamlit does not rerun
# the script then (st.context.theme stays stale, streamlit issue #11920). So nothing is coloured by the
# mode at render time. HTML uses CSS light-dark() colours, which follow the app's live color-scheme;
# charts are drawn in their light colours and CHART_CSS swaps each one for its dark twin in dark mode.
C = core.SEMANTIC["light"]          # the colours charts are drawn with
FONT = "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, Arial, sans-serif"
TOK = {"light": {"pos-bg": "#E7F3E7", "neg-bg": "#FBEAE8", "neu-bg": "#F0E8D2", "warn": "#8A5A00",
                 "warn-bg": "#FBEBC4", "border-strong": "#CDBF8E", "surface-2": "#F2E9CC"},
       "dark": {"pos-bg": "#16301C", "neg-bg": "#3A1A17", "neu-bg": "#2A2A27", "warn": "#F0B429",
                "warn-bg": "#3A2E12", "border-strong": "#45453F", "surface-2": "#1F1F1D"}}
LIGHT, DARK = {**core.SEMANTIC["light"], **TOK["light"]}, {**core.SEMANTIC["dark"], **TOK["dark"]}
DIV_NEG_DARK = "#D97A2B"            # dark-mode ochre (REDESIGN.md, semantic colours)


def ld(light: str, dark: str) -> str:
    """A CSS colour that is `light` in the light theme and `dark` in the dark theme, live."""
    return f"light-dark({light}, {dark})"


def rgb(hex_: str) -> str:
    h = hex_.lstrip("#")
    return f"rgb({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)})"   # plotly's inline-style format


def chart_css() -> str:
    """Recolour plotly charts for the dark theme. Plotly writes colours into inline styles as
    'stroke: rgb(r, g, b)'; a stylesheet rule with !important outranks them, so every light colour
    becomes light-dark(light, dark). White (hover box, marker rings) only where it means 'surface'."""
    pairs = {light: dark for light, dark, *_ in core.SERIES.values()}
    pairs.update({LIGHT[k]: DARK[k] for k in ("text", "text2", "muted", "grid", "axis", "border", "accent")})
    pairs[core.DIVERGING[0]] = DIV_NEG_DARK
    rules = [f'.js-plotly-plot [style*="{p}: {rgb(l)}"]{{{p}:{ld(l, d)}!important}}'
             for l, d in pairs.items() if l.lower() != d.lower() for p in ("fill", "stroke")]
    rules += [f'.js-plotly-plot {scope} [style*="{p}: rgb(255, 255, 255)"]{{{p}:{ld(PAGE_LIGHT["surface"], DARK["surface"])}'
              f'!important}}' for scope in (".hoverlayer", ".scatterlayer") for p in ("fill", "stroke")]
    return "".join(rules)


# Page-level styling Streamlit's theme can't express (chips, KPI tiles, card titles, small tables,
# legend swatches), taken from the redesign mockup.
# Light mode is a warm gold-tinted paper (page #FAF5E4, see .streamlit/config.toml). These page-only colours
# replace the charts' neutral greys in the CSS variables; charts keep core.SEMANTIC so chart_css() still matches.
PAGE_LIGHT = {"surface": "#FFFCF2", "border": "#E3D7AE", "track": "#EFE6CB"}
CSS_VARS = ":root{" + ";".join(f"--{k}:{ld(PAGE_LIGHT.get(k, LIGHT[k]), DARK[k])}" for k in LIGHT) + "}"
CSS = """
[data-testid="stMainBlockContainer"]{max-width:1240px}
.eyebrow{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:600}
.sbname{font-family:'Source Serif 4',Georgia,serif;font-size:18px;font-weight:600;margin:2px 0 6px}
.chips{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.chip{font-size:12px;border:1px solid var(--border);border-radius:999px;padding:3px 10px;color:var(--text2);
  background:var(--surface)}
.chip.status{border-color:transparent;background:var(--pos-bg);color:var(--pos);font-weight:600}
.chip.sim,.chip.custom{border-color:transparent;background:var(--warn-bg);color:var(--warn);font-weight:600}
.kpis-wrap{container-type:inline-size}
.kpis{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;margin:6px 0 2px}
@container (max-width:760px){.kpis{grid-template-columns:repeat(3,minmax(0,1fr))}}
@container (max-width:440px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}
.kpi{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:12px 14px 11px}
.kpi .lbl{font-size:12px;color:var(--text2)}
.kpi .val{font-size:26px;font-weight:600;letter-spacing:-.01em;margin:4px 0 2px;font-variant-numeric:tabular-nums;
  color:var(--text)}
.kpi .cmp{font-size:12px;color:var(--muted);display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center}
.delta{font-size:11.5px;font-weight:600;border-radius:4px;padding:1px 6px;white-space:nowrap}
.delta.pos{background:var(--pos-bg);color:var(--pos)}
.delta.neg{background:var(--neg-bg);color:var(--neg)}
.delta.neu{background:var(--neu-bg);color:var(--text2)}
.ctitle{font-size:15px;font-weight:600;line-height:1.35;color:var(--text)}
.csub{font-size:12.5px;color:var(--muted);margin-top:2px}
.clabel{font-size:12px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}
dl.facts{display:grid;grid-template-columns:auto 1fr;gap:7px 14px;margin:0;padding-left:0;font-size:13px}
dl.facts dt{color:var(--muted)} dl.facts dd{margin:0;color:var(--text)}
.tscroll{overflow-x:auto}
table.tbl{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums;color:var(--text)}
.tbl th{font-weight:600;color:var(--text2);font-size:12px;text-align:right;padding:6px 5px;
  border-bottom:1px solid var(--border-strong);vertical-align:bottom}
.tbl td{text-align:right;padding:6px 5px;border-bottom:1px solid var(--border);white-space:nowrap}
.tbl th.row_heading{text-align:left;font-weight:400;color:var(--text);border-bottom:1px solid var(--border)}
.tbl th:first-child,.tbl td:first-child{text-align:left;padding-left:0}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--text2)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block;width:16px;height:0;border-top-width:2.5px;border-top-style:solid}
[class*="st-key-card"]{background:var(--surface)}
@media (max-width:600px){[data-testid="stMainBlockContainer"] h1{font-size:26px}}
"""
st.html(f"<style>{CSS_VARS}{CSS}{chart_css()}</style>")


def make_template(mode: str) -> go.layout.Template:
    c = core.SEMANTIC[mode]
    return go.layout.Template(layout=dict(
        font=dict(family=FONT, size=12, color=c["text2"]),
        title=dict(font=dict(family=FONT, size=14, color=c["text"], weight=600),
                   x=0, xanchor="left", xref="paper", y=0.98, yanchor="top", yref="container",
                   subtitle=dict(font=dict(size=12, color=c["muted"]))),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=[core.SERIES[n][0 if mode == "light" else 1] for n in core.SERIES_ORDER],
        margin=dict(l=8, r=8, t=88, b=8, autoexpand=True),
        hovermode="x unified",
        hoverlabel=dict(bgcolor=c["surface"], bordercolor=c["axis"], namelength=-1,
                        font=dict(family=FONT, size=12, color=c["text"])),
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom", bgcolor="rgba(0,0,0,0)",
                    font=dict(size=11, color=c["text2"]), title_text=""),
        xaxis=dict(showgrid=False, zeroline=False, showline=True, linecolor=c["axis"], linewidth=1,
                   ticks="outside", ticklen=4, tickcolor=c["axis"], tickfont=dict(size=11, color=c["muted"]),
                   title=dict(font=dict(size=11, color=c["muted"]), standoff=8), automargin=True),
        yaxis=dict(showgrid=True, gridcolor=c["grid"], gridwidth=1, zeroline=False, showline=False, ticks="",
                   tickfont=dict(size=11, color=c["muted"]), automargin=True,
                   title=dict(text="", font=dict(size=11, color=c["muted"]), standoff=8)),
        coloraxis=dict(colorbar=dict(thickness=10, outlinewidth=0, len=0.8, tickfont=dict(size=10, color=c["muted"]))),
        bargap=0.35,
        annotationdefaults=dict(font=dict(size=11, color=c["text2"]), showarrow=False),
    ), data=dict(heatmap=[go.Heatmap(colorscale=core.SEQUENTIAL, xgap=1, ygap=1)]))


pio.templates["gmt"] = make_template("light")     # dark mode: chart_css() recolours it in the browser
pio.templates.default = "gmt"
PLOTLY_CONFIG = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 2},
                 "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d", "zoomIn2d", "zoomOut2d"]}


ACTIVE_BENCH = core.PRIMARY_BENCH      # set once the page's benchmark is known (see below)


def style(name: str) -> dict:
    light, dark, dash, width, short = core.SERIES.get(name, core.OTHER_SERIES)
    if name == core.PRIMARY_BENCH and ACTIVE_BENCH != core.PRIMARY_BENCH:
        short = "GDX/IEF mix"              # "Benchmark" only while it is the page's benchmark
    # color: for charts (light; recoloured by chart_css); css: for HTML (follows the theme live)
    return dict(color=light, css=ld(light, dark), dash=dash, width=width, short=short or name)


def add_series(fig, name, x, y, hover=".2f", prefix="", **kw):
    s = style(name)
    fig.add_trace(go.Scatter(x=x, y=y, name=s["short"], mode="lines",
                             line=dict(color=s["color"], dash=s["dash"], width=s["width"]),
                             hovertemplate=f"{prefix}%{{y:{hover}}}", **kw))


def end_labels(fig, frame: pd.DataFrame, log: bool = False):
    """Short labels at the right end of each line (identity does not rely on colour alone). On a log
    axis plotly places annotations in log10 units, so their y is converted (markers use data units)."""
    last = frame.ffill().iloc[-1].dropna()
    # Labels whose lines end close together are spread apart (at least ~6% of the axis height), so none
    # overlap; each marker stays on its line's true end value.
    y = np.log10(last) if log else last
    lo, hi = frame.min().min(), frame.max().max()
    pos = core.spread_labels(y, np.log10(lo) if log else lo, np.log10(hi) if log else hi)
    for name, v in last.items():
        s = style(name)
        fig.add_annotation(x=frame.index[-1], y=pos[name],
                           text=f"<b>{s['short']}</b>" if name == "Strategy" else s["short"],
                           xanchor="left", xshift=8, yanchor="middle", font=dict(color=C["text"], size=11))
        fig.add_trace(go.Scatter(x=[frame.index[-1]], y=[v], mode="markers", showlegend=False, hoverinfo="skip",
                                 cliponaxis=False, marker=dict(size=7 if name == "Strategy" else 5, color=s["color"])))
    fig.update_layout(margin=dict(r=110))


log_ticks = core.log_ticks                 # chart helpers live in core (tested there)


def show(fig, height=None):
    if height:
        fig.update_layout(height=height)
    st.plotly_chart(fig, theme=None, width="stretch", config=PLOTLY_CONFIG)


def fmt_pct(x, d=1, signed=False):
    s = f"{x:+.{d}%}" if signed else f"{x:.{d}%}"
    return s.replace("-", "−")


PCT = {"Mean return (ann.)", "Ann. volatility", "Alpha (ann.)", "Tracking error", "Max drawdown", "CAGR",
       "Downside deviation", "Best month", "Worst month", "% positive months", "VaR 95% (monthly)"}
RATIO = {"Sharpe ratio", "Alpha t-stat", "Beta", "Information ratio", "Sortino ratio", "Calmar ratio",
         "Skewness", "Excess kurtosis", "Correlation", "Up capture", "Down capture"}


def bold_strategy(row):
    return ["font-weight:600" if row.name in ("Strategy", style("Strategy")["short"]) else ""] * len(row)


def fmt_table(df: pd.DataFrame):
    df = df.astype(float)                          # None -> NaN, so na_rep applies
    f = {c: "{:.1%}" for c in df.columns if c in PCT}
    f.update({c: "{:.2f}" for c in df.columns if c in RATIO})
    if "Months" in df.columns:
        f["Months"] = "{:.0f}"
    return df.style.format(f, na_rep="–").apply(bold_strategy, axis=1)


def table_height(rows: int) -> int:
    return rows * 35 + 38                          # no inner scrollbar


def title_html(title, sub=None):
    # role="heading": screen readers list card titles as headings (a real <h3> would take the serif font)
    return (f'<div class="ctitle" role="heading" aria-level="3">{esc(title)}</div>'
            + (f'<div class="csub">{esc(sub)}</div>' if sub else ""))


def card_title(title, sub=None):
    """Section or chart headline in the mockup's card style (sans; st.subheader would turn serif)."""
    st.html(title_html(title, sub))


def card_label(text):
    st.html(f'<div class="clabel" role="heading" aria-level="4">{esc(text)}</div>')


def html_table(styler, label=None):
    """A small table drawn as HTML (mockup style, no inner scrolling); reuses the Styler's formats."""
    head = (f'<div class="clabel" role="heading" aria-level="4" style="margin-bottom:8px">{esc(label)}</div>'
            if label else "")
    table = styler.to_html(table_attributes='class="tbl"')
    st.html(f'{head}<div class="tscroll">{table}</div>')


def dash_css(dash):
    return {"solid": "solid", "dot": "dotted"}.get(dash, "dashed")


def swatch_css(key, options):
    """A short line in each series' colour and dash before every pill of the st.pills widget `key`."""
    rules = [f'.st-key-{key} button[data-variant="pills"]::before{{content:"";width:14px;border-top:2px solid;'
             f'margin-right:6px;display:inline-block;vertical-align:middle}}',
             f'.st-key-{key} button[data-variant="pills"]:not([data-selected])::before{{opacity:.45}}']
    for k, name in enumerate(options, start=1):
        s = style(name)
        rules.append(f'.st-key-{key} button[data-variant="pills"]:nth-child({k})::before'
                     f'{{border-top-color:{s["css"]};border-top-style:{dash_css(s["dash"])}}}')
    st.html(f"<style>{''.join(rules)}</style>")


def legend_html(names, shaded=()):
    items = "".join(f'<span><i class="sw" style="border-top-color:{style(n)["css"]};border-top-style:'
                    f'{dash_css(style(n)["dash"])}"></i>{esc(n)}{" (shaded)" if n in shaded else ""}</span>'
                    for n in names)
    st.html(f'<div class="legend">{items}</div>')


def kpi_strip(tiles):
    """Six result tiles: value, then 'Bmk x' (or another compare text) and a delta chip."""
    cells = ""
    for label, value, cmp, delta, cls in tiles:
        chip = f'<span class="delta {cls}">{delta}</span>' if delta else ""
        cells += (f'<div class="kpi"><div class="lbl">{label}</div><div class="val">{value}</div>'
                  f'<div class="cmp"><span>{cmp}</span>{chip}</div></div>')
    st.html(f'<div class="kpis-wrap"><div class="kpis">{cells}</div></div>')


def div_fill(v, cap):
    """Diverging cell fill for st.dataframe (drawn on a canvas, so CSS can't restyle it): blue above
    zero, ochre below, translucent so it reads on the light and the dark page alike. |v| >= cap is full."""
    if pd.isna(v) or v == 0:
        return ""
    r, g, b = (42, 120, 214) if v > 0 else (179, 88, 6)
    return f"background-color:rgba({r},{g},{b},{0.55 * min(abs(v) / cap, 1):.2f})"


def sign_cls(x):
    return "pos" if x > 0 else "neg" if x < 0 else "neu"


# ---------------------------------------------------------------- data
LOCAL_PEERS = Path(__file__).parent / "morningstar" / "konwave_gold_equity.csv"
SOURCES = {"morningstar": "Morningstar (2000-, main results)", "yahoo": "Yahoo API-only (2010-)"}


@st.cache_data(ttl=24 * 3600, show_spinner="Loading data...")
def get_data(source):
    if source == "yahoo":
        peers = core.COMPARATOR_CSV or (str(LOCAL_PEERS) if LOCAL_PEERS.exists() else None)
        return core.load_data(core.YAHOO_START, core.END, source="yahoo", comparator_csv=peers)
    return core.load_data(core.START, core.END, source="morningstar", morningstar_files=core.MORNINGSTAR_FILES)


def data_version(d) -> tuple:
    """A fingerprint of the loaded data. The strategy and study caches are keyed to it, so when the data
    are reloaded (daily, or after a revision) every result is recomputed from the same snapshot."""
    r = d["returns"]
    return (d.get("source"), str(r.index[-1]), r.shape, round(float(np.nansum(r.to_numpy())), 10))


@st.cache_data(show_spinner=False, max_entries=50)
def run(source, version, miner_weight, n, bond, freq, weighting, include_royalty, include_silver, markets, c_us,
        c_intl, c_etf, fee):
    return core.backtest(get_data(source), miner_weight=miner_weight, n=n, bond=bond, freq=freq,
                         weighting=weighting, include_royalty=include_royalty, include_silver=include_silver,
                         markets=markets, cost_us_bps=c_us, cost_intl_bps=c_intl, cost_etf_bps=c_etf, fee_pa=fee)


# ---------------------------------------------------------------- sidebar: strategy design
# Every design widget has a key, so "Reset to fund defaults" can put them all back at once.
DEFAULTS = dict(source="morningstar", miner_pct=40, n=10, weighting="equal", markets="developed",
                include_silver=True, include_royalty=True, mix=False, b1="IEF", b2="TLT", share1=50, freq="Q",
                fee_class=list(core.FEE_CLASSES)[0], fee_custom=core.MGMT_FEE * 100,
                c_us=core.COSTS_BPS["us"], c_intl=core.COSTS_BPS["intl"], c_etf=core.COSTS_BPS["etf"],
                bench_choice=core.PRIMARY_BENCH)
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
st.session_state.setdefault("compare", [])


def reset_design():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


try:
    data = get_data(st.session_state["source"])
except Exception as err:                       # e.g. a provider outage: keep the controls to recover
    with st.sidebar:
        st.radio("Data", list(SOURCES), format_func=SOURCES.get, key="source")
        st.button("Reset to fund defaults", on_click=reset_design, width="stretch", icon=":material/restart_alt:")
    st.error(f"The {SOURCES[st.session_state['source']]} data could not be loaded ({type(err).__name__}: {err}). "
             "Choose the other data source in the sidebar, or reload the page in a minute.")
    st.stop()
version = data_version(data)
uni = data.get("universe", core.UNIVERSE)      # candidate miners of the loaded data source
bench_names = list(core.benchmarks(data, data["returns"].index[1:]).columns)
etfs = list(core.BOND_ETFS)
if st.session_state["bench_choice"] not in bench_names:
    st.session_state["bench_choice"] = core.PRIMARY_BENCH

# Widgets read only session_state, so the design's default/custom state is known before they are drawn.
is_default = all(st.session_state[k] == v for k, v in DEFAULTS.items() if k not in ("b2", "share1", "fee_custom"))

with st.sidebar:
    st.html('<div class="eyebrow">Strategy design</div>'
            f'<div class="sbname">{"Fund defaults" if is_default else "Custom design"}</div>')
    st.button("Reset to fund defaults", on_click=reset_design, width="stretch", icon=":material/restart_alt:")
    # Segmented controls: keys are seeded above, so no default= here; required=True stops deselection.
    with st.expander("Portfolio", expanded=True):
        miner_pct = st.slider("Share of capital in miners (%)", 0, 100, step=5, key="miner_pct")
        n = st.slider("Number of miners held (N)", 3, 20, key="n")
        weighting = st.segmented_control("Weighting within the miner sleeve", ["equal", "mcap"], required=True,
                                         format_func={"equal": "Equal", "mcap": "Market cap"}.get, key="weighting",
                                         width="stretch")
    with st.expander("Universe", expanded=True):
        markets = st.segmented_control("Miner headquarters", ["developed", "all"], required=True, width="stretch",
                                       format_func={"developed": "Developed", "all": "Incl. emerging"}.get,
                                       key="markets",
                           help="Developed markets (default) excludes HQs in South Africa (Gold Fields, Harmony, "
                                "AngloGold before its Sept-2023 move), Russia, Mexico, Peru, China and other "
                                "emerging markets (MSCI classification).")
        include_silver = st.toggle("Include silver-focused miners", key="include_silver",
                                   help="GDX-style universe: Pan American, Coeur, Hecla, First Majestic, ...")
        include_royalty = st.toggle("Include royalty & streaming companies", key="include_royalty",
                                    help="Wheaton, Franco-Nevada, Royal Gold, OR Royalties, Triple Flag, ...")
    with st.expander("Bond sleeve"):
        mix = st.toggle("Mix two Treasury ETFs", key="mix")
        b1 = st.selectbox("Treasury ETF" if not mix else "First ETF", etfs, key="b1",
                          format_func=lambda t: f"{t}: {core.BOND_ETFS[t]}")
        if mix:
            others = [e for e in etfs if e != b1]
            if st.session_state["b2"] not in others:
                st.session_state["b2"] = others[-1]
            b2 = st.selectbox("Second ETF", others, key="b2", format_func=lambda t: f"{t}: {core.BOND_ETFS[t]}")
            share1 = st.slider(f"% of bond sleeve in {b1}", 0, 100, step=5, key="share1")
            bond = ((b1, share1 / 100), (b2, 1 - share1 / 100))
        else:
            bond = b1
    with st.expander("Rebalancing, fees & costs"):
        freq = st.segmented_control("Rebalancing", ["M", "Q", "A"], required=True, key="freq", width="stretch",
                                    format_func={"M": "Monthly", "Q": "Quarterly", "A": "Annual"}.get)
        fee_class = st.selectbox("Share class", list(core.FEE_CLASSES) + ["Custom"], key="fee_class",
                                 help="Classes are priced all-in: the fund fee (management, custody, administration, "
                                      "audit, charged monthly) plus the bond ETF's own fee inside its returns (IEF "
                                      "0.15% on 60% = 0.09%) plus trading costs (about 0.03%). Institutional: 0.08% "
                                      "fund fee = 0.20% all-in. For reference (ETF fees alone): GDX 0.51%, GDXJ "
                                      "0.52%, SGDM 0.46%, RING 0.39%.")
        if fee_class == "Custom":
            fee_pct = st.number_input("Fund fee (% per year)", 0.0, 3.0, step=0.01, key="fee_custom")
        else:
            fee_pct = core.FEE_CLASSES[fee_class] * 100
        st.caption("Trading costs, bps of the amount traded (institutional commission + half-spread; market "
                   "impact not modelled)")
        c_us = st.number_input("US-listed shares", 0.0, 200.0, step=1.0, key="c_us")
        c_intl = st.number_input("Non-US shares (incl. FX)", 0.0, 200.0, step=1.0, key="c_intl")
        c_etf = st.number_input("Treasury ETF", 0.0, 50.0, step=0.5, key="c_etf")
    with st.expander("Analysis settings"):
        bench_choice = st.selectbox(
            "Benchmark for alpha, beta, IR and capture ratios", bench_names, key="bench_choice",
            help="40% GDX / 60% IEF is the passive version of the same exposure (did the selection add value?). "
                 "ACWI/AGG mixes are typical global balanced portfolios (what does this add for a client?).")
        source = st.radio("Data", list(SOURCES), format_func=SOURCES.get, key="source",
                          help="Morningstar: every gold/silver miner since 2000 incl. delisted ones (main results). "
                               "Yahoo: free APIs only, from 2010; cannot see miners acquired since, and its share "
                               "counts are less reliable, so it is a data-source check, not the main result.")
    st.caption("Changing any setting marks the page *Custom design*. Defaults reproduce the notebook and "
               "prospectus.")

# ---------------------------------------------------------------- compute
res = run(source, version, miner_pct / 100, n, bond, freq, weighting, include_royalty, include_silver, markets,
          c_us, c_intl, c_etf, fee_pct / 100)
strat_full = res["returns"]                        # the fund runs over the whole sample
months_all = strat_full.index
series_full = pd.concat([strat_full, core.benchmarks(data, months_all, freq=freq)], axis=1)  # mixes rebalanced like the strategy

# ---------------------------------------------------------------- masthead and key results
st.html('<div class="eyebrow">Systematic equity &amp; Treasury strategy · Nova SBE 2270 Financial Modeling</div>')
st.title("NovaSBE Bullion & Bond", anchor=False)   # the only st. heading: headingFont (serif) is for this
bond_txt = bond if isinstance(bond, str) else " + ".join(f"{w:.0%} {b}" for b, w in bond)
st.markdown(f"{miner_pct}% in the {n} largest gold{' and silver' if include_silver else ''} miners "
            f"({'developed-market HQ' if markets == 'developed' else 'incl. emerging-market HQs'}, "
            f"{'equal' if weighting == 'equal' else 'market-cap'} weight) and {100 - miner_pct}% in {bond_txt}, "
            f"rebalanced { {'M': 'monthly', 'Q': 'quarterly', 'A': 'annually'}[freq]}.")

# Period shown on the whole page (except the parameter study): the fund still runs from the start of
# the data; every number below is measured on the months of the chosen window, like a factsheet's
# "5-year performance". Ending month: any month-end with at least a year of data before it.
PERIOD_MONTHS = {"1Y": 12, "3Y": 36, "5Y": 60, "10Y": 120, "15Y": 180, "20Y": 240}
since = f"Since {months_all[0]:%Y}"
end_opts = list(months_all[11:][::-1])               # newest first
if st.session_state.get("end_month") not in end_opts:  # e.g. after switching the data source
    st.session_state.pop("end_month", None)
with st.container(horizontal=True, vertical_alignment="bottom", gap="small", key="period_bar"):
    p_slot, e_slot = st.container(width="content"), st.container(width="content")   # shown: period, ending
    with e_slot:                                     # created first: the periods on offer depend on it
        end = st.selectbox("Ending", end_opts, key="end_month", format_func=lambda d: f"{d:%b %Y}", width=150)
    n_avail = months_all.get_loc(end) + 1
    period_opts = [p for p, m in PERIOD_MONTHS.items() if m <= n_avail] + [since]
    if st.session_state.get("period") not in period_opts:
        st.session_state.pop("period", None)
    with p_slot:
        period = st.segmented_control("Period", period_opts, default=since, key="period", required=True)
n_win = PERIOD_MONTHS.get(period, n_avail)
win = months_all[n_avail - n_win:n_avail]           # the window's return months
start, end = win[0], win[-1]

series = series_full.loc[start:end]
series = series.loc[:, series.notna().sum() >= 12]   # a series with under a year of data in the window is left out
strat = series["Strategy"]
bench_names = [c for c in series.columns if c != "Strategy"]
if bench_choice not in bench_names:                  # e.g. the peer fund before it launched
    k = int(series_full.loc[start:end, bench_choice].notna().sum()) if bench_choice in series_full else 0
    why = ("has no data in this window" if k == 0 else
           f"has only {k} of {len(win)} months in this window (at least 12 are needed)")
    fallback = core.PRIMARY_BENCH if core.PRIMARY_BENCH in bench_names else next(iter(bench_names), None)
    if fallback is None:
        st.warning(f"{bench_choice} {why}, and no other benchmark has a year of data in this window: choose a "
                   "longer period or another ending month.")
        st.stop()
    st.caption(f"{bench_choice} {why}: {fallback} is used instead.")
    bench_choice = fallback
ACTIVE_BENCH = bench_choice                            # labels: the GDX/IEF mix is "Benchmark" only when it is one
rf = data["rf"].reindex(series.index)
perf_all = core.performance_table(series, series[bench_choice], rf, extended=True)
traded = res["turnover"].loc[start:end]
if start == months_all[0]:
    traded = traded.iloc[1:]                         # the first month's initial purchase is not turnover
to_year = traded.sum() / (len(win) / 12)
# Fee label. A share class's all-in quote (e.g. 0.20%) assumes the fund design: 60% in IEF and its trading
# costs. For any other design the page shows the modelled all-in cost instead: fund fee + the bond ETFs'
# own fees on the bond sleeve + this window's trading costs.
bond_fee = (1 - miner_pct / 100) * sum(core.ETF_EXPENSE.get(b, 0.0) * w for b, w in core.bond_sleeve(bond).items())
trade_pa = res["cost"].loc[start:end].sum() / (len(win) / 12)
fund_design = all(st.session_state[k] == v for k, v in DEFAULTS.items()
                  if k not in ("b2", "share1", "fee_class", "fee_custom", "bench_choice", "source"))
if fee_class != "Custom" and fund_design:
    fee_txt = f"{fee_class.split('(')[1].rstrip(')')} (fund fee {fee_pct:.2f}%)"
else:
    fee_txt = (f"about {fee_pct / 100 + bond_fee + trade_pa:.2%} all-in (fund fee {fee_pct:.2f}% + bond ETF fees "
               f"{bond_fee:.2%} + trading {trade_pa:.2%}, modelled)")

chips = ['<span class="chip status">✓ Fund default design</span>' if is_default
         else '<span class="chip custom">Custom design · reset in the sidebar</span>',
         '<span class="chip sim">Simulated past performance</span>',
         f'<span class="chip">{start:%b %Y} – {end:%b %Y} · monthly, USD</span>',
         f'<span class="chip">Net of fees and trading costs: {fee_txt}</span>']
st.html(f'<div class="chips">{"".join(chips)}</div>')

s, b = perf_all.loc["Strategy"], perf_all.loc[bench_choice]
t_s = s["Alpha t-stat"]
t_cut = core.t_critical(int(s["Months"]))      # exact two-sided 5% cut-off for this window's length
if pd.isna(t_s) or pd.isna(t_cut):             # e.g. too few months in the window
    sig, t_txt, sig_txt = False, "t-stat not available", "significance unavailable"
else:
    sig = abs(t_s) >= t_cut
    t_txt = "t-stat " + f"{t_s:.2f}".replace("-", "−")
    sig_txt = "sig. at 5%" if sig else "not sig. at 5%"
d_cagr = (s["CAGR"] - b["CAGR"]) * 100
d_vol = (s["Ann. volatility"] - b["Ann. volatility"]) * 100
d_sh = s["Sharpe ratio"] - b["Sharpe ratio"]
d_dd = (s["Max drawdown"] - b["Max drawdown"]) * 100           # > 0: a shallower fall than the benchmark
tiles = [   # label, value, compare text, delta chip, chip colour (pos / neg / neu)
    ("CAGR", fmt_pct(s["CAGR"]), f"Bmk {fmt_pct(b['CAGR'])}", fmt_pct(d_cagr / 100, signed=True)[:-1] + " pt",
     sign_cls(d_cagr)),
    ("Volatility", fmt_pct(s["Ann. volatility"]), f"Bmk {fmt_pct(b['Ann. volatility'])}",
     fmt_pct(d_vol / 100, signed=True)[:-1] + " pt", "neu"),
    ("Sharpe ratio", f"{s['Sharpe ratio']:.2f}", f"Bmk {b['Sharpe ratio']:.2f}",
     f"{d_sh:+.2f}".replace("-", "−"), sign_cls(d_sh)),
    ("Alpha, annual", fmt_pct(s["Alpha (ann.)"]), t_txt, sig_txt,
     "pos" if sig and s["Alpha (ann.)"] > 0 else "neu"),
    ("Beta", f"{s['Beta']:.2f}", "vs benchmark", None, "neu"),
    ("Max drawdown", fmt_pct(s["Max drawdown"]), f"Bmk {fmt_pct(b['Max drawdown'])}",
     f"{abs(d_dd):.1f} pt {'shallower' if d_dd >= 0 else 'deeper'}", sign_cls(d_dd)),
]
kpi_strip(tiles)        # 6 across on desktop, 3 on a narrow window, 2 on a phone
st.caption(f"CAGR = compound annual growth rate. Benchmark: {bench_choice} (mixes rebalanced on the strategy's "
           "schedule). Alpha and beta from OLS of monthly excess returns over the T-bill rate"
           + (f"; significant at 5% if |t| ≥ {t_cut:.2f} (two-sided, exact t for {int(s['Months'])} months)."
              if pd.notna(t_cut) else "."))

tab_over, tab_ret, tab_risk, tab_cmp, tab_port, tab_study, tab_meth = st.tabs(
    ["Overview", "Returns", "Risk & drawdowns", "Benchmarks & peers", "Portfolio", "Design research",
     "Methodology"])

# ---------------------------------------------------------------- overview
with tab_over:
    left, right = st.columns([1.9, 1], gap="medium")
    with left, st.container(border=True, key="card_growth"):
        title_slot = st.empty()                   # filled below: the headline depends on the controls
        options = [x for x in bench_names if x != bench_choice]
        st.session_state["compare"] = [x for x in st.session_state["compare"] if x in options]
        compare = st.pills("Compare with", options, selection_mode="multi", key="compare",
                           format_func=lambda x: style(x)["short"])
        swatch_css("compare", options)
        log = st.toggle("Log scale", value=True, key="log")
        visible = ["Strategy", bench_choice] + [x for x in compare if x != bench_choice]
        window = series[visible]
        wealth = core.cumulative(window)
        ann = (1 + window).prod() ** (12 / window.notna().sum()) - 1   # each series over its own months
        fig = go.Figure()
        for col in reversed(wealth.columns):          # Strategy drawn last, on top
            add_series(fig, col, wealth.index, wealth[col], hover=".2f", prefix="$")
        end_labels(fig, wealth, log=log)
        # the gap is measured over the months both exist (a peer fund starts later)
        pair = window[["Strategy", bench_choice]].dropna()
        ann_pair = (1 + pair).prod() ** (12 / len(pair)) - 1
        gap = (ann_pair["Strategy"] - ann_pair[bench_choice]) * 100
        shared = (f" over the {len(pair)} months both exist ({pair.index[0]:%b %Y} – {pair.index[-1]:%b %Y})"
                  if len(pair) < len(window) else "")
        title_slot.html(title_html(
            f"The strategy compounded {fmt_pct(ann_pair['Strategy'])} a year, {abs(gap):.1f} pt "
            f"{'ahead of' if gap >= 0 else 'behind'} its benchmark{shared}",
            f"Growth of $1, {'log' if log else 'linear'} scale · {wealth.index[0]:%b %Y} – "
            f"{wealth.index[-1]:%b %Y} · net of fees and trading costs"))
        ticks = log_ticks(float(wealth.min().min()), float(wealth.max().max()))
        fig.update_layout(showlegend=False, margin=dict(t=10, b=8),
                          xaxis=dict(range=[wealth.index[0], wealth.index[-1]],
                                     **(dict(dtick="M60", tick0="2000-01-01", tickformat="%Y")
                                        if len(wealth) > 120 else {})),
                          yaxis=dict(type="log" if log else "linear", tickprefix="$",
                                     tickvals=ticks if log else None,
                                     ticktext=[f"${v:g}" for v in ticks] if log else None))
        show(fig, height=380)
        legend_html(visible)
        st.caption(f"Annualized compound return over the period shown: "
                   + " · ".join(f"{style(k)['short']} {fmt_pct(v)}" for k, v in ann.items())
                   + (". A series that starts later (the peer fund) over its own months." if "Konwave" in
                      " ".join(visible) else "."))
    with right:
        facts = {
            "Holdings": f"{n} largest {'gold & silver' if include_silver else 'gold'} miners, "
                        f"{'equal' if weighting == 'equal' else 'cap'}-weighted",
            "Sleeves": f"{miner_pct}% miners · {100 - miner_pct}% {bond_txt}",
            "Rebalancing": {"M": "Monthly", "Q": "Quarterly", "A": "Annual"}[freq],
            "Fees": fee_txt[0].upper() + fee_txt[1:],
            "Turnover": f"{to_year:.0%} a year (buys + sells)",
            "Benchmark": style(bench_choice)["short"] if bench_choice != core.PRIMARY_BENCH else bench_choice,
            "Data": SOURCES[source],
        }
        rows = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in facts.items())
        with st.container(border=True, key="card_facts"):
            st.html(f'<div class="clabel" style="margin-bottom:10px">Fund facts</div><dl class="facts">{rows}</dl>')
        with st.container(border=True, key="card_trailing"):
            # trailing periods count back from the ending month, over the months both series exist (the
            # whole history for the default benchmark; from its first month for a peer fund)
            pair_full = series_full.loc[:end, ["Strategy", bench_choice]].dropna()
            tr = core.trailing_returns(pair_full, end).T
            tr.columns = ["Strategy", "Bmk"]
            tr["Diff."] = (tr["Strategy"] - tr["Bmk"]) * 100
            tr = tr.rename(index={"ITD": f"Since {pair_full.index[0]:%b %Y}"})
            tr.index.name = None
            html_table(tr.style.format({"Strategy": "{:.1%}", "Bmk": "{:.1%}", "Diff.": "{:+.1f}"}, na_rep="–")
                       .map(lambda v: f"color:var(--{'pos' if v > 0 else 'neg'})" if pd.notna(v) and v != 0 else "",
                            subset=["Diff."])
                       .apply(lambda r: ["font-weight:600" if r.name == tr.index[-1] else ""] * len(r), axis=1)
                       .apply_index(lambda s: ["font-weight:600" if v == tr.index[-1] else "" for v in s]),
                       label=f"Trailing returns to {end:%d %b %Y}")
            st.caption("YTD and 1Y cumulative; longer periods annualized. Diff. in percentage points.")

# ---------------------------------------------------------------- returns
with tab_ret:
    card_title(f"Trailing returns to {end:%d %b %Y}")
    tr_all = core.trailing_returns(series_full.loc[:end, visible], end)   # counted back from the ending month
    # the difference row compares like with like: both series over the months both exist
    tr_pair = core.trailing_returns(series_full.loc[:end, ["Strategy", bench_choice]].dropna(), end)
    tr_all.loc["Strategy − benchmark (pt)"] = (tr_pair.loc["Strategy"] - tr_pair.loc[bench_choice]) * 100
    tr_all.index = [style(i)["short"] if i in core.SERIES else i for i in tr_all.index]
    fmt_rows = {i: "{:.1%}" for i in tr_all.index[:-1]}
    st.dataframe(tr_all.style.format(lambda v: "–" if pd.isna(v) else f"{v:.1%}", subset=pd.IndexSlice[tr_all.index[:-1], :])
                 .format(lambda v: "–" if pd.isna(v) else f"{v:+.1f}", subset=pd.IndexSlice[tr_all.index[-1:], :])
                 .apply(bold_strategy, axis=1),
                 width="stretch", height=table_height(len(tr_all)))
    st.caption("YTD and 1Y are cumulative; 3Y, 5Y, 10Y and ITD (inception to date) are annualized; ITD runs from each "
               "series' own first month, and the difference row uses only the months both series exist. Add series "
               "with 'Compare with' on the Overview tab.")

    card_title("Calendar-year returns")
    cal_all = core.calendar_returns(series)
    cal_all.index = cal_all.index.astype(str)
    cal_all.index.name = "Year"
    # differences and the win count use only the months both series exist, so a year where the peer fund
    # has two months is not set against the strategy's full year
    pair_win = series[["Strategy", bench_choice]].dropna()
    cal_pair = core.calendar_returns(pair_win)
    cal_pair.index = cal_pair.index.astype(str)
    months_per_year = pair_win.groupby(pair_win.index.year).size()
    months_per_year.index = months_per_year.index.astype(str)
    cal = cal_all[["Strategy", bench_choice]].copy()
    cal["Diff. (pt)"] = ((cal_pair["Strategy"] - cal_pair[bench_choice]) * 100).reindex(cal.index)
    for x in visible[2:]:
        cal[x] = cal_all[x]
    cal = cal.rename(columns={c: style(c)["short"] for c in cal.columns if c in core.SERIES}).iloc[::-1]
    pct_cols = [c for c in cal.columns if c != "Diff. (pt)"]
    st.dataframe(cal.style.format("{:.1%}", na_rep="–", subset=pct_cols)
                 .format("{:+.1f}", na_rep="–", subset=["Diff. (pt)"])
                 .map(lambda v: div_fill(v, 0.4), subset=pct_cols)
                 .map(lambda v: div_fill(v, 10), subset=["Diff. (pt)"]),
                 width="stretch", height=min(table_height(len(cal)), 720))
    excess = cal_pair["Strategy"] - cal_pair[bench_choice]
    ahead = int((excess > 0).sum())
    fig = go.Figure(go.Bar(x=excess.index, y=excess, hovertemplate="%{x}: %{y:+.1%}<extra></extra>",
                           marker_color=[style("Strategy")["color"] if v >= 0 else core.DIVERGING[0]
                                         for v in excess]))
    part = [y for y in excess.index if months_per_year.get(y, 12) < 12]
    part_txt = ("; " + " and ".join(part) + (" are part-years" if len(part) > 1 else " is a part-year")) if part else ""
    fig.update_layout(title=dict(text=f"The strategy beat its benchmark in {ahead} of {len(excess)} calendar years",
                                 subtitle=dict(text=f"Strategy minus {bench_choice}, calendar-year return "
                                                    f"(blue = ahead, ochre = behind{part_txt})")),
                      yaxis_tickformat=".0%", hovermode="closest", showlegend=False)
    show(fig, height=340)

# ---------------------------------------------------------------- risk & drawdowns
with tab_risk:
    dd_opts = [x for x in visible if x != "Strategy"]
    if st.session_state.get("dd_with") not in dd_opts:        # its series was removed from "Compare with"
        st.session_state.pop("dd_with", None)
    card = st.container(border=True, key="card_dd")
    dd_title = card.empty()
    dd_bench = card.pills("Compare with", dd_opts, default=bench_choice, key="dd_with", required=True,
                          format_func=lambda x: style(x)["short"])
    with card:
        swatch_css("dd_with", dd_opts)
    dd = core.drawdown_series(series[["Strategy", dd_bench]])
    fig = go.Figure()
    for col in reversed(dd.columns):               # comparison as a line, strategy as a shaded area on top
        s_ = style(col)
        if col == "Strategy":
            fig.add_trace(go.Scatter(x=dd.index, y=dd[col], name=s_["short"], mode="lines", fill="tozeroy",
                                     line=dict(width=2, color=s_["color"]),
                                     fillcolor="rgba(42,120,214,0.16)",
                                     hovertemplate="%{y:.1%}"))
        else:
            fig.add_trace(go.Scatter(x=dd.index, y=dd[col], name=s_["short"], mode="lines",
                                     line=dict(width=2, color=s_["color"], dash=s_["dash"]), hovertemplate="%{y:.1%}"))
    ep_s = core.drawdown_episodes(series["Strategy"], top=5)
    when = ""
    if len(ep_s):
        worst = ep_s.iloc[0]
        rec = worst["Recovery"] if pd.notna(worst["Recovery"]) else dd.index[-1]
        when = f" ({worst['Peak']:%b %Y} – {rec:%b %Y})"
        fig.add_vrect(x0=worst["Peak"], x1=rec, fillcolor=C["text"], opacity=0.05, line_width=0)
    dd_title.html(title_html(f"The deepest fall was {fmt_pct(dd['Strategy'].min())}{when}, against "
                             f"{fmt_pct(dd[dd_bench].min())} for {style(dd_bench)['short']}",
                             f"Decline from the previous peak, monthly, {dd.index[0]:%b %Y} – {dd.index[-1]:%b %Y}. "
                             "Shaded band: the strategy's worst episode."))
    fig.update_layout(showlegend=False, margin=dict(t=10, b=8), yaxis_tickformat=".0%",
                      xaxis_range=[dd.index[0], dd.index[-1]])
    with card:
        show(fig, height=320)
        legend_html(["Strategy", dd_bench], shaded=["Strategy"])
    short = {"Months down": "To trough, m", "Months to recover": "To recover, m"}
    grid = st.grid(2, min_column_width=400, border=True)
    for name in ["Strategy", dd_bench]:
        ep = core.drawdown_episodes(series[name], top=5).drop(columns="Total months").rename(columns=short)
        with grid:
            html_table(ep.style.hide(axis="index")
                       .format({"Peak": "{:%b %Y}", "Trough": "{:%b %Y}", "Recovery": "{:%b %Y}", "Depth": "{:.1%}",
                                "To trough, m": "{:.0f}", "To recover, m": "{:.0f}"}, na_rep="not yet")
                       .apply(lambda r: ["font-weight:600" if r.name == 0 else ""] * len(r), axis=1),
                       label=f"Five deepest drawdowns · {style(name)['short']}")
    st.caption("Peak = last high before the fall; Trough = lowest month-end; Recovery = first month-end back at the "
               "previous peak; 'not yet' when still below. The deepest episode is in bold.")

# ---------------------------------------------------------------- benchmarks & peers
GROUPS = {
    "Return": ["CAGR", "Mean return (ann.)", "Best month", "Worst month", "% positive months", "Months"],
    "Risk": ["Ann. volatility", "Max drawdown", "Downside deviation", "VaR 95% (monthly)", "Skewness",
             "Excess kurtosis"],
    "Relative to benchmark": ["Sharpe ratio", "Sortino ratio", "Calmar ratio", "Alpha (ann.)", "Alpha t-stat",
                              "Beta", "Tracking error", "Information ratio", "Correlation", "Up capture",
                              "Down capture"],
}
with tab_cmp:
    card_title(f"Measures (relative ones against {style(bench_choice)['short']})")
    group = st.segmented_control("Show", list(GROUPS), default="Return", key="cmp_group") or "Return"
    perf = perf_all.loc[visible]
    perf.index = [style(i)["short"] for i in perf.index]
    st.dataframe(fmt_table(perf[GROUPS[group]]), width="stretch", height=table_height(len(perf)))
    st.caption("Series shown follow 'Compare with' on the Overview tab. Definitions: Methodology tab.")

    card_title("Risk and return")
    numeric = [c for c in perf_all.columns if c != "Months"]
    with st.popover("Change axes"):
        x_m = st.selectbox("X axis", numeric, index=numeric.index("Ann. volatility"))
        y_m = st.selectbox("Y axis", numeric, index=numeric.index("CAGR"))
    sc = perf_all.loc[visible]                     # one row per series; x and y read as single numbers below,
    fig = go.Figure()                              # so the same metric on both axes also works
    bx, by = perf_all.loc[bench_choice, x_m], perf_all.loc[bench_choice, y_m]
    fig.add_vline(x=bx, line=dict(color=C["axis"], dash="dot", width=1))
    fig.add_hline(y=by, line=dict(color=C["axis"], dash="dot", width=1))
    for i, (name, row) in enumerate(sc.iterrows()):
        s_ = style(name)
        fig.add_trace(go.Scatter(x=[row[x_m]], y=[row[y_m]], mode="markers+text", name=s_["short"],
                                 text=[s_["short"]], textposition="top center" if i % 2 == 0 else "bottom center",
                                 cliponaxis=False, hovertemplate=f"{s_['short']}<extra></extra>",
                                 marker=dict(size=13, color=s_["color"], line=dict(width=1.5, color=C["surface"]))))
    fig.update_layout(title=dict(text=f"{y_m} against {x_m.lower()}",
                                 subtitle=dict(text="Dotted lines: the benchmark")),
                      showlegend=False, hovermode="closest", xaxis_title=x_m, yaxis_title=y_m,
                      xaxis_tickformat=".0%" if x_m in PCT else None, yaxis_tickformat=".0%" if y_m in PCT else None)
    show(fig, height=460)

# ---------------------------------------------------------------- portfolio
with tab_port:
    # rebalances whose holdings earn returns inside the window: decided from the month-end before its
    # first month up to (not including) its ending month
    # Plus the portfolio carried into the window: the last rebalance before its first decision date
    # (its holdings earn the window's first months). Only positive positions count as held.
    first_dec = start - pd.offsets.MonthEnd(1)
    win_holdings = {d: h for d, h in res["holdings"].items() if first_dec <= d < end}
    before = [d for d in res["holdings"] if d < first_dec]
    carried = max(before) if before else None
    if carried is not None:
        win_holdings = {carried: res["holdings"][carried], **win_holdings}
    W = res["weights"]

    def positive(d, names):                       # held = a positive weight in the month after decision d
        after = W.loc[W.index > d]
        return [t for t in names if len(after) and after.iloc[0].get(t, 0) > 0]
    win_holdings = {d: positive(d, h) for d, h in win_holdings.items()}
    last = max(win_holdings)
    held = win_holdings[last]
    w_after = W.loc[W.index > last].iloc[0]
    left, right = st.columns([3, 2], gap="medium")
    with left:
        card_title(f"Miner holdings after the last rebalance ({last:%b %Y})")
        if held:
            hold = pd.DataFrame({"Company": [uni.loc[t, "name"] for t in held],
                                 "HQ": [uni.loc[t, "country"] for t in held],
                                 "Market cap": [data["mcap"].loc[last, t] / 1e9 for t in held],
                                 "Weight": [w_after[t] for t in held]})
            st.dataframe(hold, hide_index=True, width="stretch", height=table_height(len(hold)), column_config={
                "Market cap": st.column_config.NumberColumn(format="$%.1fbn"),
                "Weight": st.column_config.ProgressColumn(min_value=0, max_value=max(0.15, hold["Weight"].max()),
                                                          format="percent")})
        else:
            st.info(f"No miners are held: the miner share is {miner_pct}%. The whole fund is in {bond_txt}.")
    with right:
        card_title("Turnover and costs")
        yrs = len(win) / 12
        st.metric("Turnover per year", f"{to_year:.0%} of capital", border=True)
        st.metric("Trading cost per year", f"{res['cost'].loc[start:end].sum() / yrs:.3%}", border=True)
        st.caption("Turnover = buys + sells at each rebalance (all assets incl. the bond ETF), after weights drift "
                   "with returns. One-way turnover is about half.")
    card_title("Miners held over time")
    if not any(win_holdings.values()):
        st.caption("No miners were held in this window.")
    else:
        hm = pd.DataFrame({t: pd.Series(1, index=h, dtype=float) for t, h in win_holdings.items()}).T.fillna(0)
        first_in = hm.apply(lambda c: c[c > 0].index.min())
        hm = hm[first_in.sort_values().index]       # in order of first entry, so the history reads down
        names = [uni.loc[t, "name"] for t in hm.columns]
        status = np.where(hm.T.values > 0, "held", "not held").astype(object)   # tooltips say it, not only colour
        if carried is not None:
            status[:, list(hm.index).index(carried)] = np.where(hm.T.values[:, list(hm.index).index(carried)] > 0,
                                                                 "held (carried into the window)", "not held")
        fig = go.Figure(go.Heatmap(z=hm.T.values, x=hm.index, y=names, customdata=status, showscale=False,
                                   xgap=1, ygap=2,
                                   # heatmaps are drawn as an image (no CSS recolouring): a translucent
                                   # grey track reads on both light and dark pages
                                   colorscale=[[0, "rgba(137,135,129,0.16)"], [1, style("Strategy")["color"]]],
                                   hovertemplate="%{y} · rebalance %{x|%b %Y} · %{customdata}<extra></extra>"))
        sub = "Holdings after each rebalance, in order of first entry"
        if carried is not None:
            sub += f"; the first column ({carried:%b %Y}) is the portfolio carried into the window"
        fig.update_layout(title=dict(text=f"{hm.shape[1]} miners were held at some point, {start:%b %Y} – {end:%b %Y}",
                                     subtitle=dict(text=sub)),
                          hovermode="closest", margin=dict(t=70))
        fig.update_xaxes(showgrid=False, **(dict(dtick="M60", tickformat="%Y") if len(win) > 120 else {}))
        fig.update_yaxes(showgrid=False, autorange="reversed", tickfont=dict(size=10))
        show(fig, height=18 * hm.shape[1] + 120)

# ---------------------------------------------------------------- design research
GRID_DIMS = {"miner_weight": "Miner share", "n": "N (miners held)", "weighting": "Weighting",
             "markets": "Markets", "include_silver": "Include silver", "include_royalty": "Include royalty"}
STUDY_METRICS = {"Sharpe": ("sharpe", "{:.2f}", ".2f"), "CAGR": ("cagr", "{:.1%}", ".1%"),
                 "Ann. volatility": ("ann_vol", "{:.1%}", ".1%"), "Max drawdown": ("max_dd", "{:.1%}", ".1%"),
                 "Alpha": ("alpha", "{:.1%}", ".1%"), "Alpha t-stat": ("tstat", "{:.2f}", ".2f")}
LABEL = {"equal": "Equal", "mcap": "Market cap", "developed": "Developed", "all": "Incl. emerging", True: "Yes",
         False: "No"}


def lab(v):
    if isinstance(v, float):                  # before the dict: 1.0 == True, so LABEL[1.0] would be "Yes"
        return f"{v:.0%}"
    return LABEL.get(v, str(v))


@st.cache_data(show_spinner=False)
def study(source, version, bond, freq, c_us, c_intl, c_etf, fee, benchmark):
    return core.param_study(get_data(source), bond=bond, freq=freq, cost_us_bps=c_us, cost_intl_bps=c_intl,
                            cost_etf_bps=c_etf, fee_pa=fee, benchmark=benchmark)


# The study's alpha and t-stat use the sidebar's benchmark (not the window fallback above). A peer
# fund's data start in Nov-2003 (read from the data), too late for the study's periods, so GDX (the closest
# passive gold-equity series; the FTSE Gold Mines index before GDX launched) stands in for it.
GDX_NAME = next(c for c in series_full.columns if c.startswith("GDX"))
study_bench = st.session_state["bench_choice"]
peer_start = None
if study_bench in core.COMPARATORS.values():
    peer_start = series_full[study_bench].first_valid_index() if study_bench in series_full else None
    study_bench = GDX_NAME


y_in0, y_split = pd.Timestamp(core.STUDY_IN_START).year, pd.Timestamp(core.STUDY_SPLIT).year
has_pre = months_all[0].year < y_in0                 # Morningstar data reach back before 2010; Yahoo does not
STUDY_PERIODS = {f"Full {months_all[0]:%Y}–{months_all[-1]:%Y}": "full",
                 f"In-sample {y_in0}–{y_split}": "in",
                 f"Out-of-sample {y_split + 1}–{months_all[-1]:%Y}": "out",
                 **({f"Out-of-sample {months_all[0]:%Y}–{y_in0 - 1}": "pre"} if has_pre else {})}
P_SHORT = {"in": f"{y_in0 % 100:02d}–{y_split % 100:02d}", "out": f"{(y_split + 1) % 100:02d}–{months_all[-1]:%y}",
           "pre": f"{months_all[0]:%y}–{(y_in0 - 1) % 100:02d}", "full": "full"}

with tab_study:
    with st.container(border=True):
        st.markdown(f"**Research, not results.** 720 design variants (miner share, N, weighting, markets, silver, "
                    f"royalty), ranked in-sample on {y_in0}–{y_split} and checked out-of-sample on "
                    f"{y_split + 1}–{months_all[-1]:%Y}"
                    + (f" and on {months_all[0]:%Y}–{y_in0 - 1}" if has_pre else "")
                    + f". Alpha and its t-stat are measured against **{study_bench}**"
                    + ((" (the peer fund's data start in " + (f"{peer_start:%b %Y}" if peer_start is not None
                                                              else "a later year")
                        + ", too late for these periods, so GDX is used instead)")
                       if study_bench != st.session_state["bench_choice"] else "")
                    + "; the other measures don't depend on the benchmark. The bond, rebalancing, cost, fee and "
                    "benchmark settings come from the sidebar; the Period and Ending controls at the top do not "
                    "apply here (the study's periods are fixed). Choosing the best of many backtests overstates "
                    "what to expect.")
    # The study runs 720 backtests (~20-40 s), so it only starts when asked: it would otherwise slow
    # down every visit and every sidebar change. Once run, it stays on for the session.
    if not st.session_state.get("study_on"):
        st.info("**Note:** the parameter study backtests 720 strategy designs and takes about 20-40 seconds, so it "
                "runs only on request. After the first run it updates whenever you change the bond, rebalancing, "
                "cost, fee or benchmark settings in the sidebar (each new combination takes the same time once).")
        if st.button("Run the parameter study", type="primary"):
            st.session_state["study_on"] = True
            st.rerun()
    else:
        with st.spinner("Running 720 backtests (about 20-40 s)..."):
            ps = study(source, version, bond, freq, c_us, c_intl, c_etf, fee_pct / 100, study_bench)
        cur = {"miner_weight": miner_pct / 100, "n": n, "weighting": weighting, "markets": markets,
               "include_silver": include_silver, "include_royalty": include_royalty}
        dims = list(GRID_DIMS)
        with st.expander("Heat map settings", expanded=True):
            m1, m2, d1, d2 = st.columns(4)
            metric_name = m1.selectbox("Metric", list(STUDY_METRICS))
            period_name = m2.selectbox("Period", list(STUDY_PERIODS))
            x_dim = d1.selectbox("Across", dims, index=0, format_func=GRID_DIMS.get)
            y_opts = [d for d in dims if d != x_dim]
            y_dim = d2.selectbox("Down", y_opts, index=y_opts.index("n") if "n" in y_opts else 0,
                                 format_func=GRID_DIMS.get)
            others = [d for d in dims if d not in (x_dim, y_dim)]
            fixed_vals = {}
            for col, d in zip(st.columns(len(others)), others):
                opts = sorted(ps[d].unique().tolist())
                default = cur[d]
                if d in ("miner_weight", "n"):
                    default = min(opts, key=lambda v: abs(v - default))
                fixed_vals[d] = col.selectbox(f"Hold {GRID_DIMS[d].lower()} at", opts,
                                              index=opts.index(default) if default in opts else 0,
                                              format_func=lab, key=f"hold_{d}")
        base, fmt_t, fmt_p = STUDY_METRICS[metric_name]
        mcol = f"{base}_{STUDY_PERIODS[period_name]}"
        sub = ps
        for d, v in fixed_vals.items():
            sub = sub[sub[d] == v]
        piv = sub.pivot_table(index=y_dim, columns=x_dim, values=mcol, aggfunc="mean").sort_index().sort_index(axis=1)
        xs, ys = [lab(c) for c in piv.columns], [lab(i) for i in piv.index]
        fig = px.imshow(piv.values, x=xs, y=ys, text_auto=fmt_p, aspect="auto",
                        color_continuous_scale=core.SEQUENTIAL,
                        labels={"x": GRID_DIMS[x_dim], "y": GRID_DIMS[y_dim], "color": metric_name})
        # Outline: the sidebar's design, only when every held setting is that design's. N and the miner share
        # can be off the tested grid (e.g. N = 11): then the nearest tested design is outlined, and said so.
        def nearest(d):
            vals = sorted(ps[d].unique().tolist())
            return min(vals, key=lambda v: abs(v - cur[d])) if d in ("miner_weight", "n") else cur[d]
        on_grid = all(np.isclose(nearest(d), cur[d]) if d in ("miner_weight", "n") else True for d in dims)
        held_match = all(fixed_vals[d] == nearest(d) for d in others)
        cx, cy = lab(nearest(x_dim)), lab(nearest(y_dim))
        if held_match and cx in xs and cy in ys:
            i, j = ys.index(cy), xs.index(cx)
            fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5,
                          line=dict(color=C["text"], width=2.5))
            outline_txt = ("outlined: the design set in the sidebar" if on_grid
                           else "outlined: the nearest tested design to the sidebar's")
        else:
            outline_txt = "no outline: the held settings differ from the sidebar's design"
        fig.update_layout(title=dict(text=f"{metric_name}, {period_name.lower()}",
                                     subtitle=dict(text=f"Darker = higher · {outline_txt}")),
                          hovermode="closest")
        fig.update_xaxes(type="category", showgrid=False)   # N = 5, 8, 10 ... are categories, not a scale
        fig.update_yaxes(type="category", showgrid=False)
        show(fig, height=440)

        card_title("Ranking the designs")
        r1, r2 = st.columns(2)
        rank_by = r1.selectbox("Rank by", ["Sharpe", "Alpha t-stat"])
        view = r2.selectbox("Show", ["Top 15 in-sample", "Better half in every period"])
        key = STUDY_METRICS[rank_by][0]
        rank_txt = {"Sharpe": "Sharpe ratio", "Alpha t-stat": "alpha t-stat"}[rank_by]
        pers = ["in", "out"] + (["pre"] if has_pre else [])        # in-sample, then the out-of-sample periods
        ranked = ps.assign(**{f"rank_{p}": ps[f"{key}_{p}"].rank(ascending=False, method="first").astype(int)
                              for p in pers})
        if view.startswith("Top"):
            table = ranked.sort_values("rank_in").head(15)
        else:
            table = core.above_median_both(ps, key, tuple(pers))
            st.caption(f"{len(table)} of {len(ps)} designs rank in the better half on {rank_txt} in every "
                       f"period ({', '.join(P_SHORT[p] for p in pers)}), sorted by their worst rank. Choosing among "
                       "them uses the out-of-sample periods too, so they are no longer out-of-sample tests.")
        is_cur = np.logical_and.reduce([(table[d].round(2) == round(v, 2)) if d == "miner_weight" else (table[d] == v)
                                        for d, v in cur.items()])
        names = {f"rank_{p}": f"Rank {P_SHORT[p]}" for p in pers}
        names.update({f"{m}_{p}": f"{lbl} {P_SHORT[p]}" for m, lbl in (("sharpe", "Sharpe"), ("tstat", "Alpha t"))
                      for p in pers + ["full"]})
        rank_tbl = table[[*names.keys()][:len(pers)] + dims + [*names.keys()][len(pers):]].rename(
            columns={**names, **GRID_DIMS})
        for d in ["Weighting", "Markets", "Include silver", "Include royalty"]:
            rank_tbl[d] = rank_tbl[d].map(lab)
        num = [names[c] for c in list(names)[len(pers):]]
        hl = list(np.asarray(is_cur))
        st.dataframe(rank_tbl.style.format({"Miner share": "{:.0%}", **{c: "{:.2f}" for c in num}})
                     .apply(lambda r: ["font-weight:600;background-color:rgba(42,120,214,.14)"
                                       if hl[rank_tbl.index.get_loc(r.name)] else ""] * len(r), axis=1),
                     width="stretch", hide_index=True)
        st.caption(f"In-sample (ranking) = {y_in0}–{y_split}; out-of-sample = {y_split + 1}–{months_all[-1]:%Y}"
                   + (f" and {months_all[0]:%Y}–{y_in0 - 1}" if has_pre else "")
                   + ". Highlighted: the design set in the sidebar, when it is in the list.")
        pairs = [("in", "out")] + ([("in", "pre"), ("out", "pre")] if has_pre else [])
        rhos = " · ".join(f"{P_SHORT[a]} vs {P_SHORT[b]}: **{ps[f'{key}_{a}'].corr(ps[f'{key}_{b}'], method='spearman'):.2f}**"
                          for a, b in pairs)
        mine = ranked[np.logical_and.reduce([(ranked[d].round(2) == round(v, 2)) if d == "miner_weight"
                                             else (ranked[d] == v) for d, v in cur.items()])]
        txt = f"Spearman rank correlation of {rank_txt} across all {len(ps)} designs: {rhos}."
        if len(mine):
            txt += (" The sidebar's design ranks " + ", ".join(f"**{mine[f'rank_{p}'].iloc[0]}** in {P_SHORT[p]}"
                                                               for p in pers) + f" (of {len(ps)}).")
        st.markdown(txt)

# ---------------------------------------------------------------- methodology
with tab_meth:
    card_title("Data")
    st.markdown(f"""
* **Morningstar data (main results, {pd.Timestamp(core.START):%b-%Y} to {pd.Timestamp(core.END):%b-%Y}):** monthly total returns and month-end market caps from a
  Morningstar Direct export covering every gold and silver miner, **including delisted and acquired ones**, so the
  top 10 is chosen from the companies that existed at each date. Hand-made inputs (royalty companies, HQ
  corrections, duplicate share lines, database errors) are listed in the code with their reasons. Market caps of a
  few companies start after their returns (e.g. Kinross from Dec-2003), and some large 2000-03 miners are missing.
* **Yahoo API-only replication (2010 onward):** prices, share counts and FX from `yfinance` and the SEC EDGAR API;
  market cap = split-adjusted close × latest known share count (each count checked with past information only; an SEC
  count 10 times away from recent counts is rejected as a units error; for companies trading in 2010, early counts are
  back-filled, a disclosed look-ahead; a company listed later counts from its first known share count).
  Miners acquired during the sample have no Yahoo history and can never be selected. Its gap to the Morningstar run
  mixes those missing companies, the back-filled share counts and errors in the free data, so it is a data-source
  comparison, not a clean estimate of survivorship bias.
* **T-bill rate:** a 3-month T-bill index from the Morningstar export when present, otherwise the 13-week T-bill
  yield (`^IRX`) from Yahoo Finance.
""")
    card_title("Construction & costs")
    st.markdown("""
* **Selection:** at each rebalance, the N largest eligible miners by market cap at that month-end; weights set at the
  end of month *t* earn the returns of month *t+1* (no look-ahead).
* **Acquisitions:** a company counts as trading only in months with a real return; a holding that stops trading
  earns the T-bill rate until the next rebalance. **Polyus** is written down to zero in February 2022 (foreign
  investors lost access).
* **Costs and fees:** trading costs per asset type on the amount traded at each rebalance; the fund fee accrues
  monthly. Share classes are priced all-in: fund fee + the bond ETF's own fee + trading costs (institutional 0.20%
  = 0.08% fund fee + 0.09% IEF on the 60% sleeve + about 0.03% trading). Benchmarks are investable ETFs (before
  each launched, a stand-in: Vanguard bond funds, the Bloomberg US Treasury 7-10 Year index for IEF, LBMA gold, MSCI
  ACWI and the FTSE Gold Mines index for GDX); mixes are rebalanced on the strategy's schedule, with no costs.
* **Peer fund:** Konwave Gold Equity (B USD share class), net of the fund's fees; an actively managed gold and silver
  equity fund with a small/mid-cap tilt, so a peer comparison, not a like-for-like benchmark.
""")
    card_title("Definitions")
    defs = pd.DataFrame({"Definition": {
        "CAGR": "Compound annual growth rate: what $1 actually grew at.",
        "Mean return (ann.)": "Average monthly return × 12; higher than CAGR for volatile series.",
        "Volatility": "Standard deviation of monthly returns × √12.",
        "Sharpe ratio": "Annualized mean excess return over the T-bill ÷ annualized volatility of excess returns.",
        "Alpha, beta": "OLS of monthly excess returns on benchmark excess returns; alpha × 12, beta not annualized.",
        "Information ratio": "Annualized mean active return (strategy − benchmark) ÷ annualized tracking error.",
        "Sortino ratio": "Annualized mean excess return ÷ annualized downside deviation.",
        "Calmar ratio": "CAGR ÷ |max drawdown|.",
        "VaR 95%": "5th percentile of monthly returns (historical).",
        "Up / down capture": "Average return in months the benchmark rose (fell) ÷ the benchmark's average then.",
    }})
    defs.index.name = "Measure"
    st.dataframe(defs, width="stretch", height=table_height(len(defs)))

# ---------------------------------------------------------------- footer (every view)
st.divider()
st.caption("**Simulated past performance.** Results come from a backtest of a systematic rule on historical data, "
           f"net of fees and trading costs ({fee_txt}); they are not the record of a real fund "
           "and are not a guide to future returns. Benchmarks are investable ETFs (stand-ins before launch); peer "
           "returns are net of their own fees. Data: Morningstar Direct (licensed, not redistributed), Yahoo Finance, "
           "SEC EDGAR. Nova SBE · 2270 Financial Modeling · Group project. Educational material, not investment advice.")
