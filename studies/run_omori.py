"""Aftershock (Omori law) study on BTC 1-minute data, for Simmer Mode.

After a big shock, how fast does excess volatility die away? Omori's law says the
rate of aftershocks falls like K / (tau + c)^p. We measure excess activity
(|1-min return| relative to the pre-shock day) after each large 15-minute move.

Usage: python3 -I run_omori.py <btc_1min_2023.npz> <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

HORIZON = 1440       # minutes after the shock we follow
PRE = 1440           # minutes before the shock used as the baseline
SHOCK_WIN = 15       # shock measured as a 15-minute move
Z_MIN = 6.0          # shock size in units of normal 15-minute noise
ABS_MIN = 0.015      # and at least 1.5% in 15 minutes
SEP = 1440           # keep shocks at least a day apart (largest in each cluster)


def omori(tau, logK, c, p):
    return logK - p * np.log(tau + c)


def main():
    src, out = sys.argv[1], Path(sys.argv[2])
    z = np.load(src)
    t, c = z["t"], z["c"]
    s = pd.Series(c, index=pd.to_datetime(t, unit="s", utc=True))
    s = s[~s.index.duplicated(keep="last")].asfreq("1min").ffill()
    lr = np.log(s).diff()
    a = lr.abs()
    sig1 = lr.rolling(PRE, min_periods=PRE // 2).std().shift(SHOCK_WIN)   # pre-shock 1-min noise
    r15 = np.log(s / s.shift(SHOCK_WIN))
    zs = r15.abs() / (sig1 * np.sqrt(SHOCK_WIN))
    cand = zs[(zs >= Z_MIN) & (r15.abs() >= ABS_MIN)].dropna()

    # largest shock per cluster, clusters separated by SEP minutes
    events = []
    for ts, val in cand.sort_values(ascending=False).items():
        if all(abs((ts - e).total_seconds()) / 60 >= SEP for e in events):
            events.append(ts)
    events = sorted(events)

    a_np = a.values
    idx = a.index
    curves, meta = [], []
    for ts in events:
        i0 = idx.get_loc(ts)
        if i0 - PRE - SHOCK_WIN < 0 or i0 + HORIZON >= len(a_np):
            continue
        base = np.nanmean(a_np[i0 - SHOCK_WIN - PRE:i0 - SHOCK_WIN])
        if not np.isfinite(base) or base <= 0:
            continue
        curves.append(a_np[i0 + 1:i0 + 1 + HORIZON] / base)
        meta.append({"time_utc": str(ts), "move_15m_pct": float(r15.loc[ts] * 100), "z": float(zs.loc[ts])})
    curves = np.array(curves)
    n_ev = len(curves)
    mean_curve = np.nanmean(curves, axis=0)
    med_curve = np.nanmedian(curves, axis=0)
    tau = np.arange(1, HORIZON + 1, dtype=float)

    # log-binned excess activity, then fit Omori on tau in [2, 720]
    excess = mean_curve - 1.0
    edges = np.unique(np.round(np.logspace(0, np.log10(HORIZON), 30)).astype(int))
    bt, be = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        seg = excess[lo - 1:hi - 1]
        if len(seg) and np.nanmean(seg) > 0:
            bt.append(np.sqrt(lo * hi))
            be.append(np.nanmean(seg))
    bt, be = np.array(bt), np.array(be)
    m = (bt >= 2) & (bt <= 720)
    popt, pcov = curve_fit(omori, bt[m], np.log(be[m]), p0=[np.log(be[m][0]) + 1, 2.0, 0.8],
                           bounds=([-10, 0.01, 0.05], [20, 60, 3.0]))
    logK, cc, pp = popt
    perr = np.sqrt(np.diag(pcov))

    def excess_fit(x):
        return np.exp(omori(x, logK, cc, pp))

    e5 = excess_fit(5.0)
    def time_to(frac):
        grid = np.arange(5, 5000)
        hit = grid[excess_fit(grid) <= frac * e5]
        return int(hit[0]) if len(hit) else None

    # empirical: first minute after which the smoothed mean activity stays within 1.5x and 1.25x baseline
    sm = pd.Series(mean_curve).rolling(15, center=True, min_periods=1).mean().values
    def settle(level):
        above = np.where(sm > level)[0]
        return int(above[-1] + 2) if len(above) and above[-1] + 2 <= HORIZON else (1 if not len(above) else None)

    residual_at = {str(w): float(np.nanmean(mean_curve[w - 1:w + 14])) for w in (15, 30, 60, 90, 120, 240)}

    res = {
        "events": n_ev, "event_list": meta,
        "fit": {"p": float(pp), "p_se": float(perr[2]), "c_minutes": float(cc), "logK": float(logK),
                "fit_range_minutes": [2, 720]},
        "time_for_excess_to_fall_to": {"50pct_of_5min_level": time_to(0.5), "25pct": time_to(0.25),
                                       "10pct": time_to(0.10)},
        "activity_vs_baseline_after_W_minutes": residual_at,
        "settle_minutes": {"within_1.5x_baseline": settle(1.5), "within_1.25x_baseline": settle(1.25)},
        "binned": {"tau": bt.tolist(), "excess": be.tolist()},
    }
    # the December 2026 shock specifically
    dec = [mm for mm in meta if mm["time_utc"].startswith("2026-12")]
    res["dec_2026_events"] = dec
    (out / "omori.json").write_text(json.dumps(res, indent=2))
    np.save(out / "omori_mean_curve.npy", mean_curve)
    np.save(out / "omori_median_curve.npy", med_curve)
    print(json.dumps({k: res[k] for k in ("events", "fit", "time_for_excess_to_fall_to",
                                          "activity_vs_baseline_after_W_minutes", "settle_minutes",
                                          "dec_2026_events")}, indent=1))


if __name__ == "__main__":
    main()
