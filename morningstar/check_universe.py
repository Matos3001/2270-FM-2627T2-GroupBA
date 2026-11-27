"""Compare a Morningstar Direct screen of gold & silver miners with our universe (core.UNIVERSE).

Reports companies MISSING from our universe that ranked in the top TOP_K by market cap
(developed-market HQ) at any year-end, flags HQ-country disagreements, and writes the
largest companies by year-end (CSV + heat map) as an independent picture of the sector.

Usage:  python morningstar/check_universe.py [--screen morningstar/morningstar_monthly.csv]
                                             [--top 15] [--units mil]
The screen may be wide (one market-cap column per date) or long (a date column + value).
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import core  # noqa: E402

# MSCI developed markets (plus UK Crown Dependencies). Anything else = emerging/other.
DEVELOPED = {
    "United States", "Canada", "United Kingdom", "Australia", "New Zealand", "Japan", "Hong Kong",
    "Singapore", "Israel", "Ireland", "Switzerland", "Germany", "France", "Netherlands", "Belgium",
    "Luxembourg", "Austria", "Italy", "Spain", "Portugal", "Sweden", "Norway", "Denmark", "Finland",
    "Jersey", "Guernsey", "Isle of Man",
}
OFFSHORE = {"Cayman Islands", "Bermuda", "British Virgin Islands", "Bahamas", "Monaco"}
SUFFIXES = r"\b(inc|corp|corporation|ltd|limited|plc|co|company|sa|saa|ab|ag|nv|sab de cv|the|ordinary shares.*|class [a-z])\b"


def norm(name: str) -> str:
    n = re.sub(r"[^a-z0-9 &]", " ", str(name).lower())
    n = re.sub(SUFFIXES, " ", n)
    return re.sub(r"\s+", " ", n).strip()


def find_col(df: pd.DataFrame, *keys: str) -> str | None:
    for k in keys:
        for c in df.columns:
            if k in c.lower():
                return c
    return None


def parse_date(label: str) -> pd.Timestamp | None:
    s = str(label)
    for pat, fmt in [(r"(\d{4}-\d{2}-\d{2})", None), (r"(\d{4}-\d{2})", None), (r"(\d{1,2}/\d{1,2}/\d{4})", None),
                     (r"([A-Za-z]{3,9}[ -]\d{4})", None), (r"\b((?:19|20)\d{2})\b", "year")]:
        m = re.search(pat, s)
        if m:
            try:
                d = pd.Timestamp(m.group(1)) if fmt is None else pd.Timestamp(f"{m.group(1)}-12-31")
                return d + pd.offsets.MonthEnd(0)
            except ValueError:
                continue
    return None


def load_screen(path: Path, units: str) -> pd.DataFrame:
    df = pd.read_excel(path) if path.suffix.lower() in {".xlsx", ".xls"} else pd.read_csv(path)
    df.columns = [str(c).strip() for c in df.columns]
    cols = {"secid": find_col(df, "secid", "sec id"), "name": find_col(df, "name"),
            "isin": find_col(df, "isin"), "country": find_col(df, "business country", "country"),
            "industry": find_col(df, "industry"), "status": find_col(df, "status")}
    if cols["name"] is None:
        raise SystemExit("Could not find a Name column in the screen.")
    date_col = find_col(df, "date")
    cap_cols = [c for c in df.columns if "market cap" in c.lower() or "mkt cap" in c.lower()]
    if date_col and len(cap_cols) == 1:                       # long layout
        long = df.rename(columns={date_col: "date", cap_cols[0]: "mcap"})
        long["date"] = pd.to_datetime(long["date"]) + pd.offsets.MonthEnd(0)
    else:                                                     # wide layout
        dated = {c: parse_date(c) for c in cap_cols}
        dated = {c: d for c, d in dated.items() if d is not None}
        if not dated:
            raise SystemExit(f"No dated market-cap columns found. Columns: {list(df.columns)[:20]} ...")
        ids = [v for v in cols.values() if v]
        long = df.melt(id_vars=ids, value_vars=list(dated), var_name="col", value_name="mcap")
        long["date"] = long["col"].map(dated)
    scale = {"mil": 1e6, "bil": 1e9, "units": 1.0}[units]
    long["mcap_usd"] = pd.to_numeric(long["mcap"], errors="coerce") * scale
    rename = {v: k for k, v in cols.items() if v}
    long = long.rename(columns=rename)
    for k in cols:
        if k not in long:
            long[k] = None
    return long[["secid", "name", "isin", "country", "industry", "status", "date", "mcap_usd"]].dropna(subset=["mcap_usd"])


def match_universe(names: pd.Series, secids: pd.Series) -> pd.Series:
    """Map screen rows to our UNIVERSE tickers by Morningstar SecId, else by company name."""
    sec = pd.read_csv(HERE / "securities.csv")
    by_id = dict(zip(sec["ms_secid"], sec["label"]))
    ours = {norm(n): t for t, n in core.UNIVERSE["name"].items()}
    ours.update({norm(n): lab for lab, n in zip(sec["label"], sec["name"]) if lab in core.UNIVERSE.index})
    out = {}
    for name, sid in zip(names, secids):
        if sid in by_id and by_id[sid] in core.UNIVERSE.index:
            out[name] = by_id[sid]
            continue
        n = norm(name)
        if n in ours:
            out[name] = ours[n]
            continue
        close = difflib.get_close_matches(n, ours.keys(), n=1, cutoff=0.85)
        out[name] = ours[close[0]] if close else None
    return names.map(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--screen", default=str(HERE / "morningstar_monthly.csv"))
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--units", choices=["mil", "bil", "units"], default="mil",
                    help="units of the market-cap columns (Morningstar default: millions)")
    ap.add_argument("--outdir", default=str(HERE))
    a = ap.parse_args()

    s = load_screen(Path(a.screen), a.units)
    companies = s.drop_duplicates("name")[["name", "secid", "country", "industry", "status"]].set_index("name")
    companies["ticker"] = match_universe(companies.index.to_series(), companies["secid"])
    companies["developed"] = companies["country"].isin(DEVELOPED)
    print(f"Screen: {len(companies)} companies, {s['date'].nunique()} dates "
          f"({s['date'].min():%Y-%m} to {s['date'].max():%Y-%m}); matched to our universe: "
          f"{companies['ticker'].notna().sum()}")

    # year-ends (plus the last date) and developed-market ranking
    dates = sorted({d for d in s["date"] if d.month == 12} | {s["date"].max()})
    s = s[s["date"].isin(dates)].join(companies[["ticker", "developed"]], on="name")
    for t, d in core.DEVELOPED_FROM.items():        # HQ moves (e.g. AngloGold, Sept-2023): point in time
        s.loc[(s["ticker"] == t) & (s["date"] < pd.Timestamp(d)), "developed"] = False
    dev = s[s["developed"]].copy()
    dev["rank"] = dev.groupby("date")["mcap_usd"].rank(ascending=False, method="first")
    top = dev[dev["rank"] <= a.top].sort_values(["date", "rank"])

    missing = (top[top["ticker"].isna()].groupby("name")
               .agg(best_rank=("rank", "min"), years=("date", lambda x: ", ".join(sorted({f"{d:%Y}" for d in x}))),
                    max_mcap_bn=("mcap_usd", lambda x: round(x.max() / 1e9, 1)))
               .join(companies[["country", "industry", "status"]]).sort_values("best_rank"))
    print(f"\nMISSING from our universe but in the developed-market top {a.top} at some year-end: {len(missing)}")
    print(missing.to_string() if len(missing) else "  none")

    m = companies[companies["ticker"].notna()]
    ours_dev = m["ticker"].map(core.UNIVERSE["developed"])
    clash = m[ours_dev != m["developed"]]
    clash = clash[~clash["ticker"].isin(core.DEVELOPED_FROM)]           # point-in-time cases handled in core
    print(f"\nHQ classification differs (screen Business Country vs core.UNIVERSE): {len(clash)}")
    if len(clash):
        print(clash.assign(ours=clash["ticker"].map(core.UNIVERSE["country"]))[["ticker", "country", "ours"]].to_string())
    off = companies[companies["country"].isin(OFFSHORE)]
    if len(off):
        print(f"\nOffshore-registered (check real HQ by hand): {', '.join(off.index)}")

    out = Path(a.outdir)
    table = top.assign(year=top["date"].dt.strftime("%Y-%m"), mcap_bn=(top["mcap_usd"] / 1e9).round(1),
                       in_universe=top["ticker"].notna())[["year", "rank", "name", "country", "mcap_bn", "in_universe"]]
    table.to_csv(out / "largest_by_year.csv", index=False)
    try:
        import matplotlib.pyplot as plt
        t10 = top[top["rank"] <= 10]
        grid = pd.crosstab(t10["name"], t10["date"].dt.strftime("%Y-%m"))
        grid = grid.loc[grid.sum(axis=1).sort_values(ascending=False).index]
        fig, ax = plt.subplots(figsize=(11, 0.3 * len(grid) + 1.5))
        ax.imshow(grid.values, aspect="auto", cmap="Greys")
        ax.set_yticks(range(len(grid)), [f"{n}{'' if pd.notna(companies.loc[n, 'ticker']) else '  (MISSING)'}"
                                         for n in grid.index],
                      fontsize=7)
        ax.set_xticks(range(grid.shape[1]), grid.columns, rotation=90, fontsize=7)
        ax.set_title(f"Top-10 developed-market gold & silver miners by market cap (Morningstar screen)")
        plt.tight_layout()
        fig.savefig(out / "largest_by_year.png", dpi=150)
    except ImportError:
        pass
    print(f"\nWrote {out / 'largest_by_year.csv'} and largest_by_year.png")


if __name__ == "__main__":
    main()
