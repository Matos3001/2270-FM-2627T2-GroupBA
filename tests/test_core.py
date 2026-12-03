"""Offline tests on synthetic data (no downloads): look-ahead, weights, costs, metrics.

Run:  python -m pytest -q
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import core  # noqa: E402


@pytest.fixture
def data():
    rng = np.random.default_rng(0)
    months = pd.date_range("2009-12-31", periods=61, freq="ME")
    cols = list(core.UNIVERSE.index) + list(core.BOND_ETFS) + core.BENCH_TICKERS
    rets = pd.DataFrame(rng.normal(0.005, 0.05, (len(months), len(cols))), index=months, columns=cols)
    rets.iloc[0] = np.nan
    mcap = pd.DataFrame(rng.lognormal(22, 1, (len(months), len(core.UNIVERSE))), index=months,
                        columns=core.UNIVERSE.index)
    mcap.iloc[:24, :3] = np.nan                    # some miners only start trading later
    rf = pd.Series(0.001, index=months, name="rf")
    return {"mcap": mcap, "returns": rets, "rf": rf}


def test_select_top_n_uses_only_date_t(data):
    t = data["mcap"].index[30]
    eligible = list(core.UNIVERSE.index)
    before = core.select_top_n(data["mcap"], t, 10, eligible)
    future = data["mcap"].copy()
    future.loc[future.index > t] *= np.linspace(0.01, 100, future.shape[1])   # scramble the future
    assert core.select_top_n(future, t, 10, eligible) == before
    assert len(before) == 10


def test_select_top_n_skips_missing_and_ineligible(data):
    t = data["mcap"].index[5]                      # first 3 miners not trading yet
    eligible = list(core.UNIVERSE.index[:12])
    top = core.select_top_n(data["mcap"], t, 20, eligible)
    assert set(top) == set(eligible[3:])           # fewer than n is allowed


def test_backtest_has_no_look_ahead(data):
    base = core.backtest(data)
    cut = data["returns"].index[40]
    shocked = {**data, "returns": data["returns"].copy(), "mcap": data["mcap"].copy()}
    shocked["returns"].loc[shocked["returns"].index > cut] = 0.5
    shocked["mcap"].loc[shocked["mcap"].index > cut] = shocked["mcap"].loc[shocked["mcap"].index > cut].iloc[:, ::-1].values
    alt = core.backtest(shocked)
    pd.testing.assert_series_equal(base["returns"].loc[:cut], alt["returns"].loc[:cut])


def test_weights_sum_to_one_and_turnover(data):
    flat = dict(cost_us_bps=25, cost_intl_bps=25, cost_etf_bps=25)
    res = core.backtest(data, freq="Q", **flat)
    assert np.allclose(res["weights"].sum(axis=1), 1.0)
    assert (res["turnover"] >= 0).all()
    assert res["turnover"].iloc[0] == pytest.approx(1.0)     # initial purchase from cash
    assert np.allclose(res["cost"], res["turnover"] * 25 / 1e4)   # flat costs: cost = turnover x rate
    no_cost = core.backtest(data, freq="Q", cost_us_bps=0, cost_intl_bps=0, cost_etf_bps=0)
    assert (res["returns"] <= no_cost["returns"] + 1e-15).all()


def test_management_fee(data):
    zero = dict(cost_us_bps=0, cost_intl_bps=0, cost_etf_bps=0)
    gross = core.backtest(data, fee_pa=0.0, **zero)["returns"]
    net = core.backtest(data, fee_pa=0.012, **zero)["returns"]
    assert np.allclose(1 + net, (1 + gross) * (1 - 0.001))     # 1.2% a year = 0.1% a month


def test_fee_classes():
    assert core.MGMT_FEE == core.FEE_CLASSES["Institutional (0.20% all-in)"] == 0.0008
    assert all(0 < f < 0.01 for f in core.FEE_CLASSES.values())
    # all-in = fund fee + IEF's own fee on the 60% sleeve + about 3 bps of trading costs
    for label, fee in core.FEE_CLASSES.items():
        all_in = float(label.split("(")[1].split("%")[0]) / 100
        assert abs(fee + 0.6 * core.ETF_EXPENSE["IEF"] + 0.0003 - all_in) < 0.00015, label


def test_costs_differ_by_asset_type():
    c = core.asset_costs_bps(["NEM", "NST.AX", "IEF"], us=5, intl=15, etf=1)
    assert c.to_dict() == {"NEM": 5, "NST.AX": 15, "IEF": 1}


def test_mcap_weighting(data):
    res = core.backtest(data, weighting="mcap", miner_weight=0.4)
    t = data["mcap"].index[30]
    top = res["holdings"][t]
    w = res["weights"].loc[data["mcap"].index[31], top]       # weights set at t, held in t+1
    caps = data["mcap"].loc[t, top]
    assert np.allclose(w.values, 0.4 * caps / caps.sum())


def test_royalty_switch(data):
    res = core.backtest(data, include_royalty=False)
    royalty = set(core.UNIVERSE.index[core.UNIVERSE["royalty"]])
    assert not any(royalty & set(h) for h in res["holdings"].values())


def test_metrics_against_itself_and_scaling(data):
    r = data["returns"]["GDX"].dropna()
    m = core.metrics(r, r, data["rf"])
    assert m["Beta"] == 1.0 and m["Alpha (ann.)"] == 0.0 and np.isnan(m["Information ratio"])
    m2 = core.metrics(2 * r, r, data["rf"])
    assert m2["Ann. volatility"] == pytest.approx(2 * m["Ann. volatility"])


def test_split_adjust_consolidation():
    shares = pd.Series([1000.0, 1000.0, 200.0], index=pd.to_datetime(["2018-06-30", "2018-11-30", "2019-06-30"]))
    splits = pd.Series([0.2], index=pd.to_datetime(["2018-12-31"]))     # 1-for-5
    adj = core._split_adjust(shares, splits)
    assert adj.tolist() == [200.0, 200.0, 200.0]


def test_split_adjusted_before_monthly_step():
    """Review #46: a count on 5 June and a 2-for-1 split on 20 June give 200 at the June month-end."""
    daily = pd.Series([100.0], index=pd.to_datetime(["2020-06-05"]))
    splits = pd.Series([2.0], index=pd.to_datetime(["2020-06-20"]))
    assert core._monthly_yahoo_shares(daily, splits).tolist() == [200.0]
    # SEC: the count describes 31 May, filed 10 June -> restated for the split, available from June
    filings = pd.DataFrame({"val": [100.0], "as_of": pd.to_datetime(["2020-05-31"]),
                            "filed": pd.to_datetime(["2020-06-10"])})
    sec = core._monthly_sec_shares(filings, splits)
    assert sec.index.tolist() == [pd.Timestamp("2020-06-30")] and sec.tolist() == [200.0]


def test_share_count_check_rejects_units_errors():
    """Review #6: an SEC count 1,000x too large (Hecla, 2024) is rejected; Yahoo's correct counts are kept."""
    idx = pd.date_range("2024-01-31", periods=6, freq="ME")
    yfs = pd.Series(626e6, index=idx)
    sec = pd.Series([625e6, 626_290e6, 629_716e6], index=idx[[0, 2, 4]])
    y_ok, s_ok = core._check_share_counts(yfs, sec)
    assert y_ok.equals(yfs)                                    # every Yahoo month survives
    assert s_ok.tolist() == [625e6]                            # the two bad filings are gone


def test_share_count_check_uses_no_later_information():
    """Review #7: before the first SEC filing, Yahoo counts are checked against their own past, not a later filing."""
    idx = pd.date_range("2012-01-31", periods=8, freq="ME")
    yfs = pd.Series([100e6] * 4 + [300e6] * 4, index=idx)     # a real tripling (a merger) in May
    sec = pd.Series([300e6], index=idx[[6]])                   # first filing only in July
    y_ok, _ = core._check_share_counts(yfs, sec)
    assert set(idx[:4]) <= set(y_ok.index)                     # early months not judged by July's filing
    glitch = pd.Series([100e6] * 3 + [5e6] + [100e6] * 3, index=idx[:7])
    assert idx[3] not in core._check_share_counts(glitch, pd.Series(dtype=float))[0].index   # a one-month spike


def test_new_listing_has_no_back_filled_count():
    """A company already trading at the start gets its first count back-filled (flagged); one that lists later
    has no count, so no market cap, until its first count is known (Zijin Gold International, 2025)."""
    months = pd.date_range("2025-07-31", periods=5, freq="ME")
    yfs = pd.Series([2.676e9], index=pd.to_datetime(["2025-10-31"]))
    old, old_flag = core._fill_share_counts(yfs, pd.Series(dtype=float), months, listed_later=False)
    new, new_flag = core._fill_share_counts(yfs, pd.Series(dtype=float), months, listed_later=True)
    assert old.notna().all() and old_flag.tolist() == [True, True, True, False, False]
    assert new.isna().tolist() == [True, True, True, False, False] and not new_flag.any()


def test_yahoo_end_date_is_inclusive(monkeypatch):
    """Review #30: Yahoo's end is exclusive, so the model asks for one day more."""
    asked = {}

    def fake_download(tickers, start, end, **kw):
        asked["end"] = end
        idx = pd.to_datetime(["2026-08-31", "2026-09-29", "2026-09-30"])
        return pd.DataFrame({"Close": [3.9, 4.0, 4.1]}, index=idx)
    monkeypatch.setattr(core.yf, "download", fake_download)
    core.load_rf("2026-08-01", "2026-09-30")
    assert asked["end"] == "2026-10-01"


def test_supplement_merges_by_month(tmp_path):
    """Review #25: a supplement repeating a security fills and corrects months; it never blanks history."""
    months = pd.date_range("2005-01-31", periods=3, freq="ME")
    stock = {"Investment Type": "Stock", "Exchange Country": "Canada", "Business Country": "Canada",
             "Morningstar Industry": "Gold", "Name": "Repeat", "SecId": "REP1"}
    first = _fake_export([{**stock, "ret": [1.0, 2.0, None], "cap": [100, 110, None]}], months)
    second = _fake_export([{**stock, "ret": [None, 2.5, 3.0], "cap": [None, None, 120]}], months)
    p1, p2 = tmp_path / "a.csv", tmp_path / "b.csv"
    first.to_csv(p1, index=False)
    second.to_csv(p2, index=False)
    with pytest.warns(UserWarning, match="1 monthly value"):
        info, rets, mcap = core._ms_wide([str(p1), str(p2)])
    assert len(info) == 1
    assert rets["REP1"].tolist() == pytest.approx([0.01, 0.025, 0.03])     # Jan kept, Feb corrected, Mar added
    assert (mcap["REP1"] / 1e6).tolist() == pytest.approx([100, 110, 120])


def test_bond_mix_weights(data):
    res = core.backtest(data, miner_weight=0.4, bond={"SHY": 0.5, "TLT": 0.5})
    first = res["weights"].iloc[0]
    assert first["SHY"] == pytest.approx(0.3) and first["TLT"] == pytest.approx(0.3)
    assert core.bond_sleeve((("SHY", 1), ("TLT", 3))) == {"SHY": 0.25, "TLT": 0.75}


def test_developed_markets_filter(data):
    res = core.backtest(data, markets="developed")
    emerging = set(core.UNIVERSE.index[~core.UNIVERSE["developed"]]) | {"AU"}   # AU EM before Sep-2023
    assert not any(emerging & set(h) for h in res["holdings"].values())
    late = core.eligible_at(pd.Timestamp("2024-01-31"), ["AU", "GFI", "NEM"], "developed")
    assert late == ["AU", "NEM"]


def test_silver_switch(data):
    silver = set(core.UNIVERSE.index[core.UNIVERSE["metal"] == "silver"])
    assert {"PAAS", "CDE", "HL", "AG"} <= silver
    res = core.backtest(data, include_silver=False, markets="all")
    assert not any(silver & set(h) for h in res["holdings"].values())


def test_trailing_and_calendar_returns():
    idx = pd.date_range("2021-01-31", periods=36, freq="ME")
    s = pd.DataFrame({"x": 0.01}, index=idx)
    tr = core.trailing_returns(s)
    assert tr.loc["x", "YTD"] == pytest.approx(1.01 ** 12 - 1)
    assert tr.loc["x", "3Y"] == pytest.approx(1.01 ** 12 - 1)          # annualized
    assert np.isnan(tr.loc["x", "5Y"])
    cal = core.calendar_returns(s)
    assert list(cal.index) == [2021, 2022, 2023]
    assert cal.loc[2022, "x"] == pytest.approx(1.01 ** 12 - 1)


def test_drawdown_episodes():
    idx = pd.date_range("2020-01-31", periods=5, freq="ME")
    r = pd.Series([0.10, -0.20, 0.05, 0.30, 0.0], index=idx)
    ep = core.drawdown_episodes(r)
    assert len(ep) == 1
    e = ep.iloc[0]
    assert e["Peak"] == idx[0] and e["Trough"] == idx[1] and e["Recovery"] == idx[3]
    assert e["Depth"] == pytest.approx(-0.20)
    assert e["Months down"] == 1 and e["Months to recover"] == 2 and e["Total months"] == 3


def test_drawdown_episodes_late_start_and_gap():
    """Review #10: a series that starts late (peer fund) or has a missing month gets its real episodes."""
    idx = pd.date_range("2020-01-31", periods=8, freq="ME")
    r = pd.Series([np.nan, np.nan, 0.10, -0.50, np.nan, 0.20, 1.0, 0.0], index=idx)
    ep = core.drawdown_episodes(r)
    assert len(ep) == 1
    e = ep.iloc[0]
    assert e["Peak"] == idx[2] and e["Trough"] == idx[3] and e["Depth"] == pytest.approx(-0.50)
    assert e["Recovery"] == idx[6]                       # 1.1 x 0.5 x 1.2 x 2.0 = 1.32 >= 1.1
    assert core.drawdown_episodes(pd.Series([np.nan] * 3, index=idx[:3])).empty


def test_max_drawdown_counts_the_first_month():
    """Review #8: a fall in the first month is a drawdown from the opening value of 1, as in the chart."""
    idx = pd.date_range("2020-01-31", periods=3, freq="ME")
    r = pd.Series([-0.10, 0.05, 0.02], index=idx)
    rf = pd.Series(0.0, index=idx)
    assert core.metrics(r, r * 0.5, rf)["Max drawdown"] == pytest.approx(-0.10)
    assert core.extra_metrics(r, r * 0.5, rf)["Calmar ratio"] == pytest.approx(
        core.metrics(r, r * 0.5, rf)["CAGR"] / 0.10)
    assert core.drawdown_series(r.to_frame("x"))["x"].min() == pytest.approx(core.max_drawdown(r))


def test_metrics_constant_advantage_is_not_the_benchmark(data):
    """Review #13: a constant monthly edge has zero tracking error but is not the benchmark itself."""
    b = data["returns"]["GDX"].dropna()
    m = core.metrics(b + 0.001, b, data["rf"])
    assert m["Alpha (ann.)"] == pytest.approx(0.012) and m["Beta"] == pytest.approx(1.0)
    assert np.isnan(m["Information ratio"]) and m["Tracking error"] == pytest.approx(0.0, abs=1e-12)


def test_metrics_without_shared_months():
    """Review #32: no shared months gives NaN measures, not a crash."""
    x = pd.Series([0.01, 0.02], index=pd.to_datetime(["2001-01-31", "2001-02-28"]))
    y = pd.Series([0.01, 0.02], index=pd.to_datetime(["2002-01-31", "2002-02-28"]))
    m = core.metrics(x, y, x * 0)
    assert m["Months"] == 0 and all(np.isnan(m[k]) for k in core.METRIC_NAMES)
    assert all(np.isnan(v) for v in core.extra_metrics(x, y, x * 0).values())
    table = core.performance_table(pd.DataFrame({"s": x}), y, x * 0, extended=True)
    assert list(table.index) == ["s"]


def test_t_critical():
    """Reviews #11 and #14: exact Student-t cut-offs."""
    assert core.t_critical(12) == pytest.approx(2.228, abs=1e-3)               # 1Y window: not 1.96
    assert core.t_critical(321, tests=720, two_sided=False) == pytest.approx(3.857, abs=1e-3)
    assert np.isnan(core.t_critical(2))


def test_write_off_outside_the_loaded_period():
    """Review #31: a write-off dated after the loaded period adds no row."""
    months = pd.date_range("2019-01-31", "2019-12-31", freq="ME")
    mcap = pd.DataFrame(1e9, index=months, columns=core.UNIVERSE.index)
    rets = pd.DataFrame(0.01, index=months, columns=core.UNIVERSE.index)
    m2, r2 = core._finish(mcap, rets, months)
    assert r2.index.equals(months) and m2.index.equals(months)


def test_token_sent_only_to_github(monkeypatch):
    """Review #33: the GitHub token never goes to another host, even one with 'github' in its address."""
    sent = []

    class Resp:
        status_code, content = 200, b"a\n1\n"

        def raise_for_status(self):
            pass

    monkeypatch.setenv("GITHUB_TOKEN", "secret-test-value")
    monkeypatch.setattr(core.requests, "get", lambda url, headers, timeout: sent.append(headers) or Resp())
    core._read_table("https://example.com/github/data.csv")
    core._read_table("http://raw.githubusercontent.com/o/r/main/data.csv")      # not HTTPS
    core._read_table("https://raw.githubusercontent.com/o/r/main/data.csv")
    assert sent[0] == {} and sent[1] == {} and sent[2] == {"Authorization": "token secret-test-value"}


def test_log_ticks():
    """Review #22: long views keep the usual marks; a short window gets finer ones (not just '$1')."""
    assert core.log_ticks(0.8, 20) == [1, 1.5, 2, 4, 8, 16]
    short = core.log_ticks(0.98, 1.26)
    assert 3 <= len(short) <= 6 and short[0] >= 0.98 and short[-1] <= 1.26


def test_spread_labels():
    """Review #21: end labels of lines that finish close together are spread apart, in order."""
    ends = pd.Series({"a": 1.00, "b": 1.01, "c": 1.02, "d": 2.0})
    pos = core.spread_labels(ends, 0.0, 2.0)                  # gap = 6% of 2.0 = 0.12
    ordered = sorted(pos.values())
    assert all(b - a >= 0.12 - 1e-12 for a, b in zip(ordered, ordered[1:]))
    assert pos["a"] == pytest.approx(1.0) and pos["a"] < pos["b"] < pos["c"]
    assert max(pos.values()) <= 2.0 + 0.12                    # stays within the axis (plus one gap)


def test_peer_fund_comparator(data, tmp_path):
    months = data["returns"].index
    csv = tmp_path / "peers.csv"
    pd.DataFrame({"date": months[1:4].strftime("%Y-%m-%d"), "label": "KONWAVE",
                  "ret_pct": [1.0, -2.0, 3.0]}).to_csv(csv, index=False)
    peers = core.load_comparators(str(csv), months)
    d = {**data, "returns": data["returns"].assign(KONWAVE=peers["KONWAVE"])}
    b = core.benchmarks(d, months[1:])
    name = core.COMPARATORS["KONWAVE"]
    assert name in b.columns and b[name].iloc[:3].tolist() == [0.01, -0.02, 0.03]
    assert name not in core.benchmarks(data, months[1:]).columns      # absent -> not shown


# --------------------------------------------------------------------------------------
# Reference implementation: verbatim copy of the original pandas backtest (and the helpers
# it used), kept here so the fast NumPy version in core.py can be checked against it.
# --------------------------------------------------------------------------------------
from core import (BOND_ETFS, COSTS_BPS, DEVELOPED_FROM, MARKETS, MGMT_FEE,  # noqa: E402
                  UNIVERSE)


def select_top_n(mcap: pd.DataFrame, t: pd.Timestamp, n: int, eligible: list[str]) -> list[str]:
    caps = mcap.loc[t, eligible].dropna()    # row t only -> no look-ahead; NaN = not trading
    return caps.nlargest(n).index.tolist()   # fewer than n if not enough candidates


def rebalance_dates(months: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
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


def asset_costs_bps(assets: list[str], us: float, intl: float, etf: float) -> pd.Series:
    def one(a):
        if a in BOND_ETFS:
            return etf
        return us if UNIVERSE.loc[a, "currency"] == "USD" else intl
    return pd.Series({a: one(a) for a in assets}, dtype=float)


def bond_sleeve(bond: str | dict | tuple) -> dict:
    mix = {bond: 1.0} if isinstance(bond, str) else dict(bond)
    mix = {k: float(v) for k, v in mix.items() if v > 0}
    total = sum(mix.values())
    return {k: v / total for k, v in mix.items()}


def eligible_at(t: pd.Timestamp, eligible: list[str], markets: str) -> list[str]:
    if markets == "all":
        return eligible
    out = []
    for x in eligible:
        start = DEVELOPED_FROM.get(x)
        if (start is not None and t >= pd.Timestamp(start)) or (start is None and UNIVERSE.loc[x, "developed"]):
            out.append(x)
    return out


def reference_backtest(data: dict, miner_weight: float = 0.40, n: int = 10, bond: str | dict | tuple = "IEF",
                       freq: str = "Q", weighting: str = "equal", include_royalty: bool = True,
                       include_silver: bool = True, markets: str = MARKETS,
                       cost_us_bps: float = COSTS_BPS["us"], cost_intl_bps: float = COSTS_BPS["intl"],
                       cost_etf_bps: float = COSTS_BPS["etf"], fee_pa: float = MGMT_FEE) -> dict:
    rets = data["returns"]
    mcap = data["mcap"]
    months = mcap.index
    eligible = [t for t in UNIVERSE.index
                if (include_royalty or not UNIVERSE.loc[t, "royalty"])
                and (include_silver or UNIVERSE.loc[t, "metal"] != "silver")]
    rb = set(rebalance_dates(months[:-1], freq))   # last month-end has no next month
    bonds = bond_sleeve(bond)

    assets = eligible + list(bonds)
    cost_rate = asset_costs_bps(assets, cost_us_bps, cost_intl_bps, cost_etf_bps) / 1e4
    w = pd.Series(0.0, index=assets)               # weights held going into next month
    rows, holdings = [], {}
    for i, t in enumerate(months[:-1]):
        nxt = months[i + 1]
        turnover, cost = 0.0, 0.0
        if t in rb:
            top = select_top_n(mcap, t, n, eligible_at(t, eligible, markets))
            target = pd.Series(0.0, index=assets)
            bond_total = 1 - miner_weight if top else 1.0   # no miner data yet: all in bonds
            if top:
                if weighting == "mcap":
                    caps = mcap.loc[t, top]
                    target[top] = miner_weight * caps / caps.sum()
                else:
                    target[top] = miner_weight / len(top)
            for b, share in bonds.items():
                target[b] = bond_total * share
            trade = (target - w).abs()
            turnover = float(trade.sum())
            cost = float((trade * cost_rate).sum())
            w = target
            holdings[t] = top
        r_next = rets.loc[nxt, assets].fillna(data["rf"].get(nxt, 0.0))   # no return = T-bill rate
        gross = float((w * r_next).sum())
        net = (1 - cost) * (1 + gross) * (1 - fee_pa / 12) - 1
        rows.append({"date": nxt, "gross": gross, "net": net, "turnover": turnover, "cost": cost,
                     **{f"w_{a}": w[a] for a in assets}})
        # let weights drift with returns until the next rebalance
        grown = w * (1 + r_next)
        w = grown / grown.sum() if grown.sum() != 0 else w

    res = pd.DataFrame(rows).set_index("date")
    wcols = [c for c in res.columns if c.startswith("w_")]
    return {"returns": res["net"].rename("Strategy"), "gross": res["gross"],
            "turnover": res["turnover"], "cost": res["cost"],
            "weights": res[wcols].rename(columns=lambda c: c[2:]), "holdings": holdings}


EQUALITY_CASES = [
    {},
    dict(freq="Q", weighting="mcap"),
    dict(freq="A", markets="all", n=15),
    dict(include_silver=False, include_royalty=False, n=5, miner_weight=0.8),
    dict(bond={"SHY": 0.5, "TLT": 0.5}, markets="all", weighting="mcap", n=12),
    dict(n=500, markets="all"),                               # more than the available miners
    dict(miner_weight=0.0, bond="TLT", freq="Q"),
    dict(miner_weight=1.0, weighting="mcap", markets="developed", fee_pa=0.004),
    dict(miner_weight=1, n=1, cost_us_bps=0, cost_intl_bps=0, cost_etf_bps=0, fee_pa=0.0),
    dict(n=0),                                                # no miners: all in bonds
]


@pytest.fixture
def data_with_gaps(data):
    """Fixture plus the awkward cases: tied market caps, gaps, a write-off, AU's HQ move."""
    d = {**data, "returns": data["returns"].copy(), "mcap": data["mcap"].copy()}
    d["mcap"] = d["mcap"].set_axis(pd.date_range("2019-12-31", periods=len(d["mcap"]), freq="ME"))
    d["returns"] = d["returns"].set_axis(d["mcap"].index)
    d["rf"] = data["rf"].set_axis(d["mcap"].index)
    d["mcap"].iloc[10, :8] = 1e12                              # ties at the top -> original order
    d["mcap"].iloc[30:35, 5:9] = np.nan                        # temporary gaps
    d["returns"].iloc[20:25, 10:15] = np.nan                   # missing returns earn the T-bill rate
    d["returns"].iloc[40, 4] = -1.0                            # a holding written off
    return d


@pytest.mark.parametrize("kw", EQUALITY_CASES, ids=lambda kw: ",".join(f"{k}={v}" for k, v in kw.items()) or "defaults")
@pytest.mark.parametrize("fixture", ["data", "data_with_gaps"])
def test_fast_backtest_matches_reference(kw, fixture, request):
    d = request.getfixturevalue(fixture)
    new, ref = core.backtest(d, **kw), reference_backtest(d, **kw)
    for k in ["returns", "gross", "turnover", "cost"]:
        pd.testing.assert_series_equal(new[k], ref[k], check_exact=True)
    pd.testing.assert_frame_equal(new["weights"], ref["weights"], check_exact=True)
    # One deliberate difference (review #17): the original engine listed the selected miners as "holdings"
    # even at a 0% miner share; the current engine lists only miners with a positive weight (none at 0%).
    expected = ({t: [] for t in ref["holdings"]} if kw.get("miner_weight", 0.4) == 0 else ref["holdings"])
    assert new["holdings"] == expected
    assert list(new["holdings"]) == list(ref["holdings"])


def test_no_holdings_at_zero_miner_share(data):
    """Review #17: at a 0% miner share no miner is held, and the fund is all bonds."""
    res = core.backtest(data, miner_weight=0.0)
    assert res["holdings"] and all(h == [] for h in res["holdings"].values())
    assert res["weights"][[c for c in res["weights"].columns if c in core.UNIVERSE.index]].to_numpy().sum() == 0


def test_fast_backtest_covers_hq_move(data_with_gaps):
    """AU (emerging HQ before Sep-2023) is only a developed-market candidate afterwards."""
    d = data_with_gaps
    d["mcap"]["AU"] = d["mcap"].max(axis=1) * 2                # always the largest
    held = core.backtest(d, markets="developed")["holdings"]
    assert all(("AU" in h) == (t >= pd.Timestamp("2023-09-30")) for t, h in held.items())
    ref = reference_backtest(d, markets="developed")["holdings"]
    assert held == ref


def test_helpers_unchanged():
    assets = ["NEM", "NST.AX", "EDV.TO", "HOC.L", "IEF", "SHY"]
    pd.testing.assert_series_equal(core.asset_costs_bps(assets, 5, 15, 1), asset_costs_bps(assets, 5, 15, 1))
    months = pd.date_range("2010-01-31", periods=30, freq="ME")
    for f in "MQA":
        assert core.rebalance_dates(months, f).equals(rebalance_dates(months, f))
    for t in [pd.Timestamp("2023-08-31"), pd.Timestamp("2023-09-30")]:
        for m in ["developed", "all"]:
            assert core.eligible_at(t, list(UNIVERSE.index), m) == eligible_at(t, list(UNIVERSE.index), m)


# --------------------------------------------------------------------------------------
# Parameter study
# --------------------------------------------------------------------------------------
PARAMS = ["miner_weight", "n", "weighting", "markets", "include_silver", "include_royalty"]
SMALL_GRID = {"miner_weight": [0.3, 0.6], "n": [5, 10], "weighting": ["equal", "mcap"],
              "markets": ["all"], "include_silver": [True], "include_royalty": [True, False]}


def test_param_study_shape_and_columns(data):
    ps = core.param_study(data, grid=SMALL_GRID, split="2012-06-30", in_start="2011-01-01", freq="Q")
    metrics = ["sharpe", "cagr", "ann_vol", "max_dd", "alpha", "tstat"]
    assert ps.columns.tolist() == (PARAMS + [f"{m}_{p}" for p in ["full", "in", "out", "pre"] for m in metrics]
                                   + ["rank_in"])
    assert len(ps) == 2 * 2 * 2 * 1 * 1 * 2
    assert not ps.drop(columns=PARAMS).isna().any().any()
    assert sorted(ps["rank_in"]) == list(range(1, len(ps) + 1))
    assert ps["rank_in"].dtype.kind == "i"
    best = ps.loc[ps["rank_in"] == 1, "sharpe_in"].iloc[0]
    assert best == ps["sharpe_in"].max()
    assert (ps.sort_values("rank_in")["sharpe_in"].diff().dropna() <= 0).all()
    # default grid dimensions: only the overridden ones change
    assert set(ps["markets"]) == {"all"} and set(ps["include_silver"]) == {True}


def test_param_study_default_grid(data):
    one = {"weighting": ["equal"], "markets": ["all"], "include_silver": [True], "include_royalty": [True]}
    ps = core.param_study(data, grid={**one, "n": [10]}, split="2012-06-30")
    assert ps["miner_weight"].tolist() == pytest.approx([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ps = core.param_study(data, grid={**one, "miner_weight": [0.4]}, split="2012-06-30")
    assert ps["n"].tolist() == [5, 8, 10, 12, 15]
    ps = core.param_study(data, grid={"miner_weight": [0.4], "n": [10]}, split="2012-06-30")
    assert len(ps) == 16 and ps[PARAMS].drop_duplicates().shape[0] == 16       # 2 x 2 x 2 x 2
    assert set(ps["weighting"]) == {"equal", "mcap"} and set(ps["markets"]) == {"developed", "all"}


def test_param_study_split_and_metrics(data):
    split, start = "2012-06-30", "2011-01-01"
    kw = dict(miner_weight=0.6, n=8, weighting="mcap", markets="developed", include_silver=False,
              include_royalty=True)
    grid = {k: [v] for k, v in kw.items()}
    ps = core.param_study(data, grid=grid, split=split, in_start=start, bond="TLT")
    row = ps.iloc[0]
    r = core.backtest(data, bond="TLT", **kw)["returns"]
    bench = core.benchmarks(data, r.index)[core.PRIMARY_BENCH]
    rf = data["rf"].reindex(r.index)
    cut, beg = pd.Timestamp(split), pd.Timestamp(start)
    names = {"sharpe": "Sharpe ratio", "cagr": "CAGR", "ann_vol": "Ann. volatility",
             "max_dd": "Max drawdown", "alpha": "Alpha (ann.)", "tstat": "Alpha t-stat"}
    masks = {"full": r.index == r.index, "in": (r.index >= beg) & (r.index <= cut), "out": r.index > cut,
             "pre": r.index < beg}
    for p, mask in masks.items():
        m = core.metrics(r[mask], bench[mask], rf[mask])
        for k, name in names.items():
            assert row[f"{k}_{p}"] == m[name], (k, p)
    # the in-sample period stops at the split: changing later returns leaves it unchanged
    in_cols = [c for c in ps.columns if c.endswith("_in")]
    shocked = {**data, "returns": data["returns"].copy()}
    shocked["returns"].loc[shocked["returns"].index > cut] *= -3
    ps2 = core.param_study(shocked, grid=grid, split=split, in_start=start, bond="TLT")
    pd.testing.assert_series_equal(ps2.iloc[0][in_cols], row[in_cols])
    assert ps2.iloc[0]["sharpe_out"] != row["sharpe_out"]
    # ... and the early period is measured on its own months (earlier returns still shape the
    # portfolio held at in_start, through drift and costs, as in a real fund: no look-ahead)
    early = {**data, "returns": data["returns"].copy()}
    early["returns"].loc[early["returns"].index < beg] *= -3
    ps3 = core.param_study(early, grid=grid, split=split, in_start=start, bond="TLT")
    assert ps3.iloc[0]["sharpe_pre"] != row["sharpe_pre"]
    assert ps3.iloc[0]["sharpe_out"] == pytest.approx(row["sharpe_out"], abs=0.01)
    assert row["rank_in"] == 1


def test_param_study_benchmark_choice(data):
    # alpha and its t-stat follow the chosen benchmark; every other measure is the strategy's own
    kw = dict(miner_weight=0.4, n=8, weighting="equal", markets="all", include_silver=True, include_royalty=True)
    grid = {k: [v] for k, v in kw.items()}
    base = core.param_study(data, grid=grid, split="2012-06-30", in_start="2011-01-01")
    same = core.param_study(data, grid=grid, split="2012-06-30", in_start="2011-01-01",
                            benchmark=core.PRIMARY_BENCH)
    pd.testing.assert_frame_equal(base, same)                       # default = the primary benchmark
    other = core.param_study(data, grid=grid, split="2012-06-30", in_start="2011-01-01", benchmark="100% IEF")
    own = [c for c in base.columns if c.startswith(("sharpe", "cagr", "ann_vol", "max_dd"))]
    pd.testing.assert_frame_equal(other[own], base[own])
    assert other.iloc[0]["alpha_full"] != base.iloc[0]["alpha_full"]
    r = core.backtest(data, **kw)["returns"]
    ief = core.benchmarks(data, r.index)["100% IEF"]
    m = core.metrics(r, ief, data["rf"].reindex(r.index))
    assert other.iloc[0]["alpha_full"] == pytest.approx(m["Alpha (ann.)"])
    assert other.iloc[0]["tstat_full"] == pytest.approx(m["Alpha t-stat"])
    with pytest.raises(ValueError):
        core.param_study(data, grid=grid, benchmark="S&P 500")


def test_param_study_without_early_data(data):
    # data starting at in_start (like Yahoo from 2010): the 2000-09 period is blank, the rest is filled
    ps = core.param_study(data, grid={"miner_weight": [0.4], "n": [10], "markets": ["all"]},
                          split="2012-06-30", in_start="2009-01-01")
    assert ps.filter(like="_pre").isna().all().all()
    assert not ps.filter(regex="_(full|in|out)$").isna().any().any()
    with pytest.raises(ValueError):
        core.param_study(data, grid={"n": [10]}, split="2010-06-30", in_start="2011-01-01")


def test_above_median_both():
    study = pd.DataFrame({"tstat_in": [3.0, 2.0, 1.0, 0.0], "tstat_out": [0.0, 2.5, 3.0, 1.0]})
    both = core.above_median_both(study, "tstat")
    assert both.index.tolist() == [1]                               # only row 1 is top-2 in both halves
    assert both.loc[1, ["rank_in", "rank_out", "worst_rank"]].tolist() == [2, 2, 2]
    # three periods: row 1 is out once the 2000s period ranks it last
    study["tstat_pre"] = [1.0, -1.0, 2.0, 3.0]
    assert core.above_median_both(study, "tstat", ("in", "out", "pre")).empty
    study["tstat_pre"] = [1.0, 3.0, 2.0, 0.0]
    three = core.above_median_both(study, "tstat", ("in", "out", "pre"))
    assert three.index.tolist() == [1] and three.loc[1, "worst_rank"] == 2


def test_param_study_rejects_clashing_settings(data):
    with pytest.raises(ValueError):
        core.param_study(data, grid={"n": [5]}, n=10)


def test_proxy_splice_funds_and_indices():
    idx = pd.date_range("2001-01-31", periods=6, freq="ME")
    rets = pd.DataFrame({"IEF": [np.nan, np.nan, np.nan, 0.01, 0.02, -0.01],
                         "VFITX": [0.003, 0.004, 0.005, 0.99, 0.99, 0.99],    # ignored once IEF exists
                         "IDX_ACWI": [0.004] * 6}, index=idx)                 # ACWI absent: index throughout
    out = core.splice_proxies(rets)
    assert out["IEF"].iloc[:3].tolist() == [0.003, 0.004, 0.005]            # fund: no fee adjustment
    assert out["IEF"].iloc[3:].tolist() == [0.01, 0.02, -0.01]
    assert out["IEI"].tolist() == rets["VFITX"].tolist()                      # no IEI yet: fund throughout
    assert np.allclose(out["ACWI"], 0.004 - core.ETF_EXPENSE["ACWI"] / 12)   # index: net of ETF fee
    assert out.attrs["proxy_until"]["IEF"] == idx[3] and out.attrs["proxy_until"]["ACWI"] is None


def test_built_gdx_cap_weighted():
    idx = pd.date_range("2005-01-31", periods=3, freq="ME")
    rets = pd.DataFrame({"NEM": [np.nan, 0.10, 0.00], "B": [np.nan, -0.10, 0.05],
                         "GDX": [np.nan, np.nan, 0.07]}, index=idx)
    mcap = pd.DataFrame({"NEM": [300.0, 330.0, 330.0], "B": [100.0, 90.0, 94.5]}, index=idx)
    out = core.splice_proxies(rets, mcap)
    fee = core.ETF_EXPENSE["GDX"] / 12
    assert out.loc[idx[1], "GDX"] == pytest.approx((300 * 0.10 + 100 * -0.10) / 400 - fee)   # prev-month weights
    assert out.loc[idx[2], "GDX"] == 0.07                                                   # real GDX from launch


def test_index_stand_ins_replace_fund_and_built_gdx():
    """Where the export has the FTSE Gold Mines and Bloomberg 7-10y indices, they stand in for GDX and IEF (net
    of the ETF's fee) instead of the self-built miner index and the Vanguard fund; other ETFs are unchanged."""
    idx = pd.date_range("2001-01-31", periods=4, freq="ME")
    rets = pd.DataFrame({"IEF": [np.nan, np.nan, 0.01, 0.02], "VFITX": [0.5] * 4,
                         "IDX_UST710": [0.004, 0.005, 0.9, 0.9],
                         "GDX": [np.nan, np.nan, 0.07, 0.01], "IDX_FTSE_GOLD": [0.03, -0.02, 0.9, 0.9],
                         "NEM": [np.nan, 0.10, 0.00, 0.01]}, index=idx)
    mcap = pd.DataFrame({"NEM": [300.0, 330.0, 330.0, 333.0]}, index=idx)    # enough to build a GDX index
    out = core.splice_proxies(rets, mcap)
    ief_fee, gdx_fee = core.ETF_EXPENSE["IEF"] / 12, core.ETF_EXPENSE["GDX"] / 12
    assert out["IEF"].iloc[:2].tolist() == pytest.approx([0.004 - ief_fee, 0.005 - ief_fee])
    assert out["GDX"].iloc[:2].tolist() == pytest.approx([0.03 - gdx_fee, -0.02 - gdx_fee])
    assert out["IEF"].iloc[2:].tolist() == [0.01, 0.02] and out["GDX"].iloc[2:].tolist() == [0.07, 0.01]
    assert out["IEI"].tolist() == rets["VFITX"].tolist()                      # IEI keeps the fund stand-in


def test_loader_drops_summary_footer(tmp_path):
    """Morningstar ends an export with summary rows that have no SecId; the loader leaves them out."""
    months = pd.date_range("2005-01-31", periods=2, freq="ME")
    stock = {"Investment Type": "Stock", "Exchange Country": "Canada", "Business Country": "Canada",
             "Morningstar Industry": "Gold", "Name": "Miner", "SecId": "S1"}
    table = _fake_export([{**stock, "ret": [1.0, 2.0], "cap": [100, 110]},
                          {"Name": "Summary Statistics", "ret": [None, None]},
                          {"Name": "Fiftieth Percentile", "ret": [1.5, 1.5], "cap": [105, 105]}], months)
    path = tmp_path / "ms.csv"
    table.to_csv(path, index=False)
    info, rets, mcap = core._ms_wide(str(path))
    assert list(info.index) == ["S1"] and list(rets.columns) == ["S1"] and list(mcap.columns) == ["S1"]


def _fake_export(rows, months):
    """Wide Morningstar-style export: static columns + monthly return (%) and market cap ($m) columns."""
    recs = []
    for r in rows:
        rec = {k: r.get(k) for k in ["Name", "SecId", "Exchange Country", "Business Country",
                                     "Morningstar Industry", "Investment Type", "Delisting Date"]}
        for d, v in zip(months, r["ret"]):
            rec[f"Monthly Return {d:%Y-%m} USD"] = v
        for d, v in zip(months, r.get("cap", [None] * len(months))):
            rec[f"Market Cap (in Mil) - Monthly {d:%Y-%m} USD"] = v
        recs.append(rec)
    return pd.DataFrame(recs)


def test_morningstar_loader(tmp_path):
    months = pd.date_range("2005-01-31", periods=4, freq="ME")
    stock = {"Investment Type": "Stock", "Exchange Country": "Canada", "Business Country": "Canada",
             "Morningstar Industry": "Gold"}
    rows = [
        # Goldcorp: secondary listing (late) + primary listing -> one column, primary first
        {**stock, "Name": "Goldcorp Inc", "SecId": "0P0000WUKN", "ret": [None, None, 1.0, 9.0],
         "cap": [None, None, 900, 999]},
        {**stock, "Name": "Goldcorp Inc", "SecId": "0P00009CXD", "ret": [2.0, 3.0, 4.0, None],
         "cap": [1000, 1030, 1070, None]},
        {**stock, "Name": "Newmont Mining Corp of Canada", "SecId": "0P00005T3M", "ret": [0] * 4, "cap": [5e4] * 4},
        {**stock, "Name": "Aris Mining", "SecId": "0P00005TFH", "ret": [0] * 4, "cap": [150000, 200, 210, 220]},
        {**stock, "Name": "Platinum Co", "SecId": "PGM1", "Morningstar Industry": "Other Precious Metals & Mining",
         "ret": [0] * 4, "cap": [800] * 4},
        {**stock, "Name": "Silver Co", "SecId": "SIL1", "Morningstar Industry": "Silver", "Business Country": "Hong Kong",
         "ret": [0] * 4, "cap": [500] * 4},
        {**stock, "Name": "SA Gold", "SecId": "SAG1", "Business Country": "South Africa", "ret": [0] * 4, "cap": [700] * 4},
        {"Name": "iShares 7-10 Year Treasury Bond ETF", "SecId": "FEUSA00039", "Investment Type": "Exchange-Traded Fund",
         "ret": [None, 0.5, 0.6, 0.7]},
        {"Name": "Vanguard Interm-Term Treasury Inv", "SecId": "FOUSA00FQM", "Investment Type": "Open-End Fund",
         "ret": [0.3, 9.9, 9.9, 9.9]},
        {"Name": "MSCI ACWI PR USD", "SecId": "XIUSA000JH", "Investment Type": "Index", "ret": [1.0] * 4},
    ]
    path = tmp_path / "ms.csv"
    _fake_export(rows, months).to_csv(path, index=False)
    mcap, rets, uni = core.load_morningstar(str(path), "2005-02-01", "2005-04-30")

    assert rets["GG"].tolist() == pytest.approx([0.02, 0.03, 0.04, 0.09])        # primary, gap filled by secondary
    assert (mcap["GG"] / 1e6).tolist() == [1000, 1030, 1070, 999]
    assert "0P00005T3M" not in uni.index                                          # duplicate share line dropped
    assert np.isnan(mcap.loc[months[0], "0P00005TFH"]) and mcap.loc[months[1], "0P00005TFH"] == 200e6  # cap error
    assert "PGM1" not in uni.index                                                # other precious: not whitelisted
    assert uni.loc["SIL1", "metal"] == "silver" and uni.loc["SIL1", "developed"]  # Hong Kong = developed (MSCI)
    assert not uni.loc["SAG1", "developed"]
    assert uni.loc["GG", "name"] == "Goldcorp"                                     # our own settings carry over
    assert rets["IEF"].iloc[0] == pytest.approx(0.003)                            # Vanguard fund before IEF existed
    assert rets["IEF"].iloc[1:].tolist() == pytest.approx([0.005, 0.006, 0.007])
    assert rets["ACWI"].iloc[0] == pytest.approx(0.01 - core.ETF_EXPENSE["ACWI"] / 12)   # price index fallback
    assert "IDX_ACWI" in rets.attrs["notes"]

    mcap2, rets2, _ = core.load_morningstar(str(path), "2005-03-01", "2005-04-30")   # later start: trimmed
    assert mcap2.index[0] == rets2.index[0] == months[1]


def test_morningstar_stale_lines_and_tbill(tmp_path):
    months = pd.date_range("2005-01-31", periods=4, freq="ME")
    stock = {"Investment Type": "Stock", "Exchange Country": "Canada", "Business Country": "Canada",
             "Morningstar Industry": "Gold"}
    rows = [
        # acquired in March: April has a market cap but no return; a frozen line repeats 0% and the cap
        {**stock, "Name": "Taken Over", "SecId": "TKO1", "ret": [1.0, 2.0, None, None], "cap": [900, 910, 910, 910]},
        {**stock, "Name": "Frozen", "SecId": "FRZ1", "ret": [1.0, 0.0, 0.0, 0.0], "cap": [500, 500, 500, 500]},
        {"Name": "ICE BofA US 3M Trsy Bill TR USD", "SecId": "TB1", "Investment Type": "Index",
         "ret": [0.1, 0.2, 0.3, 0.4]},
    ]
    path = tmp_path / "ms.csv"
    _fake_export(rows, months).to_csv(path, index=False)
    mcap, rets, _ = core.load_morningstar(str(path), "2005-02-01", "2005-04-30")
    assert mcap["TKO1"].notna().tolist() == [True, True, False, False]        # not selectable once gone
    assert mcap["FRZ1"].notna().tolist() == [True, False, False, False]       # frozen months = not trading
    assert np.isnan(rets.loc[months[1], "FRZ1"])
    assert rets["TBILL"].tolist() == pytest.approx([0.001, 0.002, 0.003, 0.004])


def test_morningstar_delisting_month_end_not_selectable(tmp_path):
    """Review #1: delisted during a month -> that month-end's market cap is not used (Homestake, Dec-2001)."""
    months = pd.date_range("2001-10-31", periods=4, freq="ME")
    stock = {"Investment Type": "Stock", "Exchange Country": "United States", "Business Country": "United States",
             "Morningstar Industry": "Gold"}
    rows = [
        {**stock, "Name": "Gone Mid-Month", "SecId": "GON1", "Delisting Date": "2001-12-14",
         "ret": [1.0, 2.0, 3.0, None], "cap": [2000, 2100, 2200, None]},
        {**stock, "Name": "Bogus Date", "SecId": "BOG1", "Delisting Date": "1900-01-02",
         "ret": [1.0, 1.0, 1.0, 1.0], "cap": [500, 505, 510, 515]},
    ]
    path = tmp_path / "ms.csv"
    _fake_export(rows, months).to_csv(path, index=False)
    mcap, rets, _ = core.load_morningstar(str(path), "2001-11-01", "2002-01-31")
    assert mcap["GON1"].notna().tolist() == [True, True, False, False]       # Dec month-end: already delisted
    assert rets.loc[months[2], "GON1"] == pytest.approx(0.03)                 # its December return still counts
    assert mcap["BOG1"].notna().all()                                        # a date outside the data is ignored


def test_gdx_stand_in_keeps_weights_and_uses_tbill():
    """Review #2: a member with no return keeps its month-end weight and earns the T-bill rate."""
    idx = pd.date_range("2005-01-31", periods=3, freq="ME")
    mcap = pd.DataFrame({"A": [100.0, 100.0, 100.0], "B": [300.0, 300.0, np.nan]}, index=idx)
    rets = pd.DataFrame({"A": [np.nan, 0.10, 0.10], "B": [np.nan, np.nan, np.nan]}, index=idx)
    rf = pd.Series(0.01, index=idx)
    with_rf = core.cap_weighted_index(rets, mcap, ["A", "B"], rf)
    assert with_rf.iloc[1] == pytest.approx(0.25 * 0.10 + 0.75 * 0.01)      # B held at its weight, at T-bill
    assert core.cap_weighted_index(rets, mcap, ["A", "B"]).iloc[1] == pytest.approx(0.10)   # old rule: B dropped


def test_benchmark_mix_fills_a_gap_with_tbill():
    """Review #29: a data gap inside a component's history earns the T-bill rate; before it starts, blank."""
    idx = pd.date_range("2020-01-31", periods=4, freq="ME")
    r = pd.DataFrame({"A": [np.nan, 0.02, np.nan, 0.02], "B": [0.0] * 4}, index=idx)
    rf = pd.Series(0.005, index=idx)
    m = core.mix_returns(r, {"A": 0.5, "B": 0.5}, "M", rf)
    assert np.isnan(m.iloc[0])                                               # A has not started yet
    assert m.iloc[2] == pytest.approx(0.5 * 0.005)                           # gap -> T-bill
    assert np.isnan(core.mix_returns(r, {"A": 0.5, "B": 0.5}, "M").iloc[2])  # without rf: skipped


def test_held_miner_without_return_earns_tbill(data):
    d = {**data, "returns": data["returns"].copy()}
    res0 = core.backtest(d, n=1, miner_weight=1.0, cost_us_bps=0, cost_intl_bps=0, cost_etf_bps=0, fee_pa=0)
    t0 = list(res0["holdings"])[0]
    held = res0["holdings"][t0][0]
    nxt = d["mcap"].index[1]
    d["returns"].loc[nxt, held] = np.nan
    res = core.backtest(d, n=1, miner_weight=1.0, cost_us_bps=0, cost_intl_bps=0, cost_etf_bps=0, fee_pa=0)
    assert res["gross"].loc[nxt] == pytest.approx(d["rf"].loc[nxt])


def test_every_series_has_a_fixed_style(data):
    names = list(core.benchmarks({**data, "returns": data["returns"].assign(KONWAVE=0.0)},
                                 data["returns"].index[1:]).columns)
    assert set(["Strategy", *names]) <= set(core.SERIES)      # same colour in app and notebook


def test_closed_form_ols_matches_least_squares():
    rng = np.random.default_rng(3)
    x = rng.normal(0, 0.05, 200)
    y = 0.002 + 1.3 * x + rng.normal(0, 0.02, 200)
    X = np.column_stack([np.ones_like(x), x])
    coef, ssr, *_ = np.linalg.lstsq(X, y, rcond=None)
    se = np.sqrt(ssr[0] / (len(y) - 2) * np.linalg.inv(X.T @ X)[0, 0])
    a, b, t = core._ols_alpha(y, x)
    assert a == pytest.approx(coef[0], rel=1e-10) and b == pytest.approx(coef[1], rel=1e-10)
    assert t == pytest.approx(coef[0] / se, rel=1e-10)


def test_benchmark_mix_rebalanced_quarterly():
    idx = pd.date_range("2020-01-31", periods=6, freq="ME")
    r = pd.DataFrame({"A": [0.10, 0.10, 0.10, 0.0, 0.0, 0.0], "B": [0.0] * 6}, index=idx)
    q = core.mix_returns(r, {"A": 0.5, "B": 0.5}, "Q")
    m = core.mix_returns(r, {"A": 0.5, "B": 0.5}, "M")
    assert m.tolist() == pytest.approx([0.05] * 3 + [0.0] * 3)                  # reset every month
    assert q.iloc[0] == pytest.approx(0.05)
    assert q.iloc[1] == pytest.approx(0.55 / 1.05 * 0.10)                       # drifted weight in Feb
    # reset after the March month-end: April starts again at 50/50 (A returns 0 then, so 0)
    assert q.iloc[3] == 0.0


def test_cumulative_and_itd_for_late_series():
    idx = pd.date_range("2020-01-31", periods=24, freq="ME")
    s = pd.DataFrame({"a": [0.01] * 24, "late": [np.nan] * 12 + [0.02] * 12}, index=idx)
    w = core.cumulative(s)
    assert np.isnan(w["late"].iloc[0]) and w["late"].iloc[12] == 1.0         # starts at 1 the month before
    assert w["late"].iloc[-1] == pytest.approx(1.02 ** 12)
    tr = core.trailing_returns(s)
    assert tr.loc["late", "ITD"] == pytest.approx(1.02 ** 12 - 1)              # its own 12 months only
    assert np.isnan(tr.loc["late", "3Y"])
    cal = core.calendar_returns(s)
    assert np.isnan(cal.loc[2020, "late"])                                      # no data -> blank, not 0%


def test_data_file_falls_back_to_repo(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(core, "REPO_RAW_URL", "https://raw.githubusercontent.com/o/r/main/code/")
    assert core._resolve("morningstar/x.xlsx") == "https://raw.githubusercontent.com/o/r/main/code/morningstar/x.xlsx"
    (tmp_path / "local.csv").write_text("a\n1\n")
    assert core._resolve("local.csv").endswith("local.csv")              # local copy wins
    monkeypatch.setattr(core, "REPO_RAW_URL", None)
    with pytest.raises(FileNotFoundError):
        core._resolve("missing.xlsx")


def test_yahoo_start_guard():
    with pytest.raises(ValueError, match="morningstar"):
        core.load_data(start="2005-01-01", source="yahoo")


def test_notebook_contains_current_core():
    """core.py is in the notebook unchanged: split over consecutive code cells (build_notebook.py cuts it at its
    section banners), which joined back together give the file exactly."""
    nb = json.loads((ROOT / "FM_backtest.ipynb").read_text(encoding="utf-8"))
    src = (ROOT / "core.py").read_text(encoding="utf-8")
    code_cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    first = next((i for i, c in enumerate(code_cells) if c.strip() and src.startswith(c)), None)
    assert first is not None, "Notebook is out of date: run python build_notebook.py"
    joined, k = "", first
    while len(joined) < len(src) and k < len(code_cells):
        joined, k = joined + code_cells[k], k + 1
    assert joined == src, "Notebook is out of date: run python build_notebook.py"
