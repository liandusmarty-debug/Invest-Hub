"""Fragility gauge: when does a little move do a lot of damage? BTC 1-minute data, 2019-2026.

Usage: python3 -I run_fragility.py <btc_1min_2019.npz> <out_dir>

Gauges, each known at the start of day D (no look-ahead):
  n        Hawkes branching ratio of extreme 1-minute moves over the prior 14 days: the share of
           big moves set off by earlier big moves. Expected cascade size per shock = 1/(1-n).
  impact   Price move per dollar traded (Amihud-style), prior 7 days, relative to its own past year.
  follow   Follow-through after small pushes over the prior 7 days: do moderate 1-minute moves keep
           going over the next 30 minutes (> 0) or get absorbed (< 0)?
  vol7     Ordinary volatility over the prior 7 days (the thing we must beat).
Targets over the next 7 days from the start of day D:
  dmg      Largest absolute move from the starting price, divided by vol7 * sqrt(7): damage beyond
           what volatility alone would suggest.
  crash10  A fall of 10% or more at any point in the 7 days.
Events are defined on deseasonalized 1-minute returns (divided by the previous year's
time-of-day profile), above the 99.5th percentile of the prior 30 days.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit
from scipy import optimize, stats

DAY = 1440


@njit(cache=True)
def hawkes_negll(params, t, T):
    mu = math.exp(params[0])
    n = 1.0 / (1.0 + math.exp(-params[1]))
    beta = math.exp(params[2])
    ll = 0.0
    A = 0.0
    prev = 0.0
    comp = 0.0
    for i in range(t.shape[0]):
        if i > 0:
            A = math.exp(-beta * (t[i] - prev)) * (1.0 + A)
        lam = mu + n * beta * A
        ll += math.log(lam)
        comp += 1.0 - math.exp(-beta * (T - t[i]))
        prev = t[i]
    ll -= mu * T + n * comp
    return -ll


def fit_hawkes(t, T):
    if len(t) < 15:
        return np.nan, np.nan, np.nan
    best = None
    base = len(t) / T
    for n0 in (0.3, 0.7):
        for tau in (5.0, 60.0, 600.0):
            x0 = np.array([math.log(base * (1 - n0)), math.log(n0 / (1 - n0)), math.log(1.0 / tau)])
            o = optimize.minimize(hawkes_negll, x0, args=(t, T), method="Nelder-Mead",
                                  options={"maxiter": 2000, "xatol": 1e-6, "fatol": 1e-6})
            if best is None or o.fun < best.fun:
                best = o
    mu = math.exp(best.x[0])
    n = 1.0 / (1.0 + math.exp(-best.x[1]))
    beta = math.exp(best.x[2])
    beta = min(max(beta, 1.0 / (14 * DAY)), 10.0)
    return mu, n, beta


def main():
    src, out = sys.argv[1], Path(sys.argv[2])
    z = np.load(src)
    t_s, c, v = z["t"], z["c"], z["v"].astype(float)
    idx = pd.to_datetime(t_s, unit="s", utc=True)
    lc = np.log(c)
    r = np.diff(lc, prepend=lc[0])
    a = np.abs(r)
    minute_of_day = (t_s // 60) % DAY
    year = idx.year.values
    days = idx.floor("D")
    day_codes, day_index = np.unique(days.values, return_inverse=True)
    n_days = len(day_codes)

    # time-of-day profile from the previous year (2019 uses itself)
    prof = {}
    for y in np.unique(year):
        ref = y - 1 if (y - 1) in year else y
        m = year == ref
        df = pd.DataFrame({"m": minute_of_day[m], "a": a[m]})
        p = df.groupby("m")["a"].mean().reindex(range(DAY)).values
        p = pd.Series(p).rolling(31, center=True, min_periods=1).mean().values
        prof[y] = p / np.nanmean(p)
    seas = np.array([prof[y][mm] for y, mm in zip(year, minute_of_day)])
    ad = a / seas

    # day boundaries (minute positions)
    starts = np.searchsorted(day_index, np.arange(n_days))
    ends = np.append(starts[1:], len(a))

    # thresholds per day from the prior 30 days
    thr_ev = np.full(n_days, np.nan)
    thr_lo = np.full(n_days, np.nan)
    for d in range(30, n_days):
        seg = ad[starts[d - 30]:starts[d]]
        thr_ev[d] = np.quantile(seg, 0.995)
        thr_lo[d] = np.quantile(seg, 0.97)
    thr_min = thr_ev[day_index]
    lo_min = thr_lo[day_index]
    is_event = np.isfinite(thr_min) & (ad > thr_min)
    is_push = np.isfinite(lo_min) & (ad > lo_min) & ~is_event
    ev_pos = np.where(is_event)[0]

    # follow-through of small pushes: sign(r_t) * move over the next 30 minutes / |r_t|
    push_pos = np.where(is_push)[0]
    push_pos = push_pos[push_pos + 30 < len(lc)]
    ft_num = np.sign(r[push_pos]) * (lc[push_pos + 30] - lc[push_pos])
    ft_den = a[push_pos]
    push_day = day_index[push_pos + 30]                       # known once the 30 minutes are over

    # hourly impact: |hourly return| / dollar volume
    hours = idx.floor("h")
    hdf = pd.DataFrame({"h": hours, "r": r, "dv": v * c}).groupby("h").agg(r=("r", "sum"), dv=("dv", "sum"))
    hdf = hdf[hdf.dv > 0]
    hdf["imp"] = hdf.r.abs() / hdf.dv
    imp_day = hdf.imp.groupby(hdf.index.floor("D")).median()

    rows = []
    for d in range(45, n_days - 7):
        s0 = starts[d]
        # n over prior 14 days
        lo, hi = starts[d - 14], s0
        ev = ev_pos[(ev_pos >= lo) & (ev_pos < hi)]
        mu, n, beta = fit_hawkes((ev - lo).astype(np.float64), float(hi - lo))
        # vol over prior 7 days (daily units)
        vol7 = float(np.std(r[starts[d - 7]:s0]) * math.sqrt(DAY))
        # follow-through over pushes completed in prior 7 days
        m = (push_day >= d - 7) & (push_day < d)
        follow = float(ft_num[m].sum() / ft_den[m].sum()) if m.sum() >= 20 else np.nan
        # targets over next 7 days
        path = lc[s0:starts[d + 7]] - lc[s0]
        dmg_abs = float(np.max(np.abs(path)))
        dd = float(np.min(path))
        rows.append({"date": pd.Timestamp(day_codes[d]).tz_localize(None) if pd.Timestamp(day_codes[d]).tzinfo is None else pd.Timestamp(day_codes[d]).tz_convert(None),
                     "n": n, "mu": mu, "beta": beta, "events14": int(len(ev)), "vol7": vol7, "follow": follow,
                     "move7_abs": dmg_abs, "dd7": dd, "price": float(c[s0])})
    g = pd.DataFrame(rows).set_index("date")
    imp = imp_day.copy()
    imp.index = imp.index.tz_convert(None)
    imp7 = imp.rolling(7, min_periods=5).median().shift(1)            # prior 7 days only
    imp_rel = imp7 / imp7.rolling(365, min_periods=120).median()
    g["impact_rel"] = imp_rel.reindex(g.index)
    g["mult"] = 1.0 / (1.0 - g.n.clip(upper=0.995))
    g["dmg"] = g.move7_abs / (g.vol7 * math.sqrt(7))
    g["crash10"] = g.dd7 <= math.log(0.9)
    g.to_csv(out / "fragility_daily.csv")

    # ---------------- evaluation
    def spear(x, y):
        m = np.isfinite(x) & np.isfinite(y)
        return float(stats.spearmanr(x[m], y[m]).statistic), int(m.sum())

    def block_ci(x, y, block=14, n_boot=500, seed=3):
        m = np.isfinite(x) & np.isfinite(y)
        x, y = x[m], y[m]
        N = len(x)
        rng = np.random.default_rng(seed)
        vals = []
        nb = N // block
        for _ in range(n_boot):
            st = rng.integers(0, N - block, nb)
            ii = (st[:, None] + np.arange(block)[None, :]).ravel()
            vals.append(stats.spearmanr(x[ii], y[ii]).statistic)
        return [float(np.percentile(vals, 5)), float(np.percentile(vals, 95))]

    res = {"days": int(len(g)), "from": str(g.index[0].date()), "to": str(g.index[-1].date())}
    periods = {"2019-2022": g[g.index < "2023-01-01"], "2023-2026": g[g.index >= "2023-01-01"]}
    ev_tab = {}
    for name, d in periods.items():
        tab = {}
        for col in ("n", "impact_rel", "follow", "vol7"):
            rho, N = spear(d[col].values, d.dmg.values)
            tab[col] = {"spearman_with_damage_beyond_vol": rho, "ci90_block": block_ci(d[col].values, d.dmg.values), "N": N}
            rho2, _ = spear(d[col].values, d.move7_abs.values)
            tab[col]["spearman_with_raw_7d_move"] = rho2
        ev_tab[name] = tab
    res["rank_correlations"] = ev_tab

    # quintiles of n: damage beyond vol and crash odds
    def quint(d, col):
        q = pd.qcut(d[col], 5, labels=False, duplicates="drop")
        out_ = []
        for k in sorted(q.dropna().unique()):
            s = d[q == k]
            out_.append({"quintile": int(k) + 1, "range": [float(s[col].min()), float(s[col].max())],
                         "mean_damage_beyond_vol": float(s.dmg.mean()),
                         "share_damage_gt_2": float((s.dmg > 2).mean()),
                         "crash10_rate": float(s.crash10.mean()), "days": int(len(s))})
        return out_
    res["quintiles_n"] = {k: quint(d, "n") for k, d in periods.items()}
    res["quintiles_impact"] = {k: quint(d.dropna(subset=["impact_rel"]), "impact_rel") for k, d in periods.items()}

    # does n add to vol for predicting the raw 7-day move? train 2019-2022, test 2023-2026
    def design(d, cols):
        X = np.column_stack([np.ones(len(d))] + [d[c].values for c in cols])
        return X
    tr, te = periods["2019-2022"].dropna(subset=["n", "impact_rel"]), periods["2023-2026"].dropna(subset=["n", "impact_rel"])
    ytr, yte = np.log(tr.move7_abs.values), np.log(te.move7_abs.values)
    oos = {}
    for label, cols in (("vol only", ["lv"]), ("vol + n", ["lv", "n"]), ("vol + impact", ["lv", "li"]),
                        ("vol + n + impact", ["lv", "n", "li"])):
        for dd_ in (tr, te):
            dd_["lv"] = np.log(dd_.vol7)
            dd_["li"] = np.log(dd_.impact_rel)
        b, *_ = np.linalg.lstsq(design(tr, cols), ytr, rcond=None)
        pred = design(te, cols) @ b
        r2 = 1 - np.sum((yte - pred) ** 2) / np.sum((yte - yte.mean()) ** 2)
        oos[label] = {"coef": [float(x) for x in b], "oos_r2": float(r2)}
    res["out_of_sample_log_move"] = oos

    # case studies
    cases = ["2020-03-12", "2021-05-19", "2021-12-04", "2022-06-13", "2022-11-08", "2024-08-05",
             "2025-10-10", "2026-12-03", "2026-12-04"]
    pct = lambda col, val: float((g[col] < val).mean())  # noqa: E731
    cs = []
    for dstr in cases:
        dt = pd.Timestamp(dstr)
        if dt not in g.index:
            continue
        row = g.loc[dt]
        cs.append({"date": dstr, "n": float(row.n), "n_pct": pct("n", row.n), "mult": float(row.mult),
                   "impact_rel": float(row.impact_rel) if np.isfinite(row.impact_rel) else None,
                   "impact_pct": pct("impact_rel", row.impact_rel) if np.isfinite(row.impact_rel) else None,
                   "follow": float(row.follow), "follow_pct": pct("follow", row.follow),
                   "vol7": float(row.vol7), "vol_pct": pct("vol7", row.vol7),
                   "dd7": float(math.exp(row.dd7) - 1), "dmg": float(row.dmg)})
    res["cases"] = cs
    res["distribution"] = {col: {"p10": float(g[col].quantile(0.1)), "p50": float(g[col].quantile(0.5)),
                                 "p90": float(g[col].quantile(0.9))} for col in ("n", "impact_rel", "follow", "vol7", "dmg")}
    # latest reading (start of the last full day + the partial day)
    last = g.iloc[-1]
    res["latest_row_in_eval"] = {"date": str(g.index[-1].date()), "n": float(last.n), "mult": float(last.mult)}
    # live gauge for the most recent 14 days (ending at the last minute)
    lo = len(a) - 14 * DAY
    ev = ev_pos[ev_pos >= lo]
    mu, n_now, beta = fit_hawkes((ev - lo).astype(np.float64), float(len(a) - lo))
    res["now"] = {"as_of_utc": str(idx[-1]), "n": float(n_now), "multiplier": float(1 / (1 - min(n_now, 0.995))),
                  "events14": int(len(ev)), "decay_minutes": float(1 / beta), "n_pct_vs_history": pct("n", n_now),
                  "vol7": float(np.std(r[-7 * DAY:]) * math.sqrt(DAY))}
    (out / "fragility.json").write_text(json.dumps(res, indent=2, default=str))
    print(json.dumps({k: res[k] for k in ("rank_correlations", "out_of_sample_log_move", "cases", "now", "distribution")}, indent=1, default=str))


if __name__ == "__main__":
    main()
