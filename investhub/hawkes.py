"""Hawkes self-excitation: the branching ratio n of extreme 1-minute moves (plan section 6.7).

n is the share of big moves set off by earlier big moves; 1/(1-n) is the mean cascade size.
Read it as an aftershock state, not a crash alarm: in our 2019-2026 test high n meant the shaking
was already under way. Estimates near 1 can be inflated by shifting activity (Filimonov and
Sornette, 2015).
"""
import math

import numpy as np
import pandas as pd
from numba import njit
from scipy import optimize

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
    """Exponential-kernel Hawkes fit to event times t (minutes, within [0, T]). Returns mu, n, beta."""
    t = np.asarray(t, dtype=np.float64)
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
    beta = min(max(math.exp(best.x[2]), 1.0 / (14 * DAY)), 10.0)
    return mu, n, beta


def extreme_minutes(close, q=0.995, lookback_days=30):
    """Positions of extreme 1-minute moves: |return| deseasonalised by the previous year's
    time-of-day profile, above the q-quantile of the prior `lookback_days`."""
    s = close.asfreq("1min").ffill()
    r = np.log(s).diff().fillna(0.0).values
    a = np.abs(r)
    idx = s.index
    mod = (idx.hour * 60 + idx.minute).values
    year = idx.year.values
    prof = {}
    for y in np.unique(year):
        ref = y - 1 if (y - 1) in year else y
        m = year == ref
        p = pd.Series(a[m]).groupby(mod[m]).mean().reindex(range(DAY)).values
        p = pd.Series(p).rolling(31, center=True, min_periods=1).mean().values
        prof[y] = p / np.nanmean(p)
    seas = np.empty(len(a))
    for y in prof:
        m = year == y
        seas[m] = prof[y][mod[m]]
    ad = a / seas
    days = idx.floor("D")
    codes, di = np.unique(days.values, return_inverse=True)
    starts = np.searchsorted(di, np.arange(len(codes)))
    thr = np.full(len(codes), np.nan)
    for d in range(lookback_days, len(codes)):
        thr[d] = np.quantile(ad[starts[d - lookback_days]:starts[d]], q)
    tm = thr[di]
    return np.where(np.isfinite(tm) & (ad > tm))[0], idx


def branching_now(close, days=14):
    """Live n over the last `days` days, ending at the last minute."""
    pos, idx = extreme_minutes(close)
    lo = len(idx) - days * DAY
    ev = pos[pos >= lo]
    mu, n, beta = fit_hawkes((ev - lo).astype(np.float64), float(len(idx) - lo))
    return {"as_of_utc": str(idx[-1]), "n": float(n), "multiplier": float(1 / (1 - min(n, 0.995))),
            "events": int(len(ev)), "decay_minutes": float(1 / beta) if beta == beta else None}
