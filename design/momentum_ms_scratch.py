"""Scratch test only (no project changes): momentum selection on the Morningstar universe (2000-2026).
Same mechanics as core.backtest (quarterly, drift, per-asset costs, 0.15% fee, 40% miners / 60% IEF,
developed HQ, silver + royalty included); only the selection of the 10 miners changes."""
import sys
sys.path.insert(0, sys.argv[1])
import numpy as np
import pandas as pd
import core

d = core.load_data(core.START, core.END, source="morningstar", morningstar_files=sys.argv[2])
rets, mcap, uni = d["returns"], d["mcap"], d["universe"]
months = mcap.index
eligible = list(uni.index)


def run(select, freq="Q", miner_weight=0.40, bond="IEF"):
    rb = set(core.rebalance_dates(months[:-1], freq))
    assets = eligible + [bond]
    cost_rate = core.asset_costs_bps(assets, 5.0, 15.0, 1.0, uni).to_numpy() / 1e4
    R = rets.loc[months, assets].to_numpy(dtype=float)
    R = np.where(np.isnan(R), 0.0, R)
    pos = {a: k for k, a in enumerate(assets)}
    w = np.zeros(len(assets))
    out, turn, held = [], [], {}
    for i, t in enumerate(months[:-1]):
        cost = to = 0.0
        if t in rb:
            top = select(t, i)
            target = np.zeros(len(assets))
            if top:
                target[[pos[a] for a in top]] = miner_weight / len(top)
                target[pos[bond]] = 1 - miner_weight
            else:
                target[pos[bond]] = 1.0
            trade = np.abs(target - w)
            to, cost = trade.sum(), (trade * cost_rate).sum()
            w, held[t] = target, top
        r = R[i + 1]
        gross = (w * r).sum()
        out.append((1 - cost) * (1 + gross) * (1 - core.MGMT_FEE / 12) - 1)
        turn.append(to)
        g = w * (1 + r)
        w = g / g.sum() if g.sum() != 0 else w
    return pd.Series(out, index=months[1:]), pd.Series(turn, index=months[1:]), held


def pool_at(t, size=None, floor_usd=None):
    elig = core.eligible_at(t, eligible, "developed", uni)
    caps = mcap.loc[t, elig].dropna()
    if floor_usd:
        caps = caps[caps >= floor_usd]
    caps = caps.sort_values(ascending=False, kind="stable")
    return caps.index.tolist() if size is None else caps.index[:size].tolist()


def by_mcap(t, i):
    return pool_at(t, 10)


def momentum(lookback, skip=0, size=None, floor_usd=None):
    """Best 10 by return over months t-lookback+1 .. t-skip (all known at t) within the pool."""
    def sel(t, i):
        pool = pool_at(t, size, floor_usd)
        if i < lookback:
            return pool[:10]
        window = rets.iloc[i - lookback + 1:i + 1 - skip][pool]
        full = window.notna().all()                    # require a full return history in the window
        q = ((1 + window.fillna(0)).prod() - 1)[full]
        return q.sort_values(ascending=False, kind="stable").index[:10].tolist()
    return sel


runs = {"Our rule: top 10 by market cap": by_mcap}
for label, kw in [("largest 20", dict(size=20)), ("largest 50", dict(size=50)),
                  ("all >= $500m", dict(floor_usd=5e8))]:
    for lb, sk, name in [(6, 0, "6m"), (6, 1, "6-1"), (12, 0, "12m"), (12, 1, "12-1")]:
        runs[f"Momentum {name}, {label}"] = momentum(lb, sk, **kw)

idx = months[1:]
b = core.benchmarks(d, idx)[core.PRIMARY_BENCH]
rf = d["rf"].reindex(idx)
rows, series = {}, {}
for name, sel in runs.items():
    r, to, held = run(sel)
    series[name] = r
    m = core.metrics(r, b, rf)
    x = core.extra_metrics(r, b, rf)
    ins, oos = r.loc[:"2017-12-31"], r.loc["2018-01-31":]
    mi, mo = core.metrics(ins, b, rf), core.metrics(oos, b, rf)
    rows[name] = {"CAGR": x["CAGR"], "Vol": m["Ann. volatility"], "Sharpe": m["Sharpe ratio"],
                  "Sharpe 00-17": mi["Sharpe ratio"], "Sharpe 18-26": mo["Sharpe ratio"],
                  "Alpha": m["Alpha (ann.)"], "t": m["Alpha t-stat"], "t 00-17": mi["Alpha t-stat"],
                  "t 18-26": mo["Alpha t-stat"], "Max DD": m["Max drawdown"],
                  "Turnover/yr": to.sum() / (len(r) / 12),
                  "Median cap $bn": np.median([mcap.loc[k, h].median() / 1e9 for k, h in held.items() if h])}
rows[core.PRIMARY_BENCH] = {"CAGR": core.extra_metrics(b, b, rf)["CAGR"], "Vol": b.std() * np.sqrt(12),
                            "Sharpe": core.metrics(b, b, rf)["Sharpe ratio"],
                            "Sharpe 00-17": core.metrics(b.loc[:"2017-12-31"], b, rf)["Sharpe ratio"],
                            "Sharpe 18-26": core.metrics(b.loc["2018-01-31":], b, rf)["Sharpe ratio"],
                            "Max DD": core.metrics(b, b, rf)["Max drawdown"]}
t = pd.DataFrame(rows).T
pct = ["CAGR", "Vol", "Alpha", "Max DD", "Turnover/yr"]
pd.set_option("display.width", 250)
print(t.to_string(formatters={c: (lambda v: "-" if pd.isna(v) else f"{v:.1%}") if c in pct
                              else (lambda v: "-" if pd.isna(v) else f"{v:.2f}") for c in t.columns}))
ref = core.backtest(d)["returns"]
print("\nReplica of our rule vs core.backtest, max abs diff:", float((series["Our rule: top 10 by market cap"] - ref).abs().max()))
