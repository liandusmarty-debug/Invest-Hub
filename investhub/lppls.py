"""LPPLS bubble gauge and confidence indicator (plan sections 4 and 6.1).

ln p(t) = A + B f + C1 f cos(w ln(tc-t)) + C2 f sin(w ln(tc-t)), f = (tc-t)^m.
Linear parameters by least squares per (tc, m, w) (Filimonov and Sornette, 2013); (tc, m, w)
by a coarse-to-fine grid. Filters follow Shu and Zhu (2019) except: no Lomb or unit-root tests,
damping bar 0.5 not 1, and the error bar scaled by the asset's daily volatility.
"""
import math

import numpy as np
import pandas as pd
from numba import njit, prange

@njit(cache=True)
def _solve4(S, r):
    """Solve 4x4 system with partial pivoting and a tiny ridge. Returns (ok, beta)."""
    A = S.copy()
    b = r.copy()
    tr = (A[0, 0] + A[1, 1] + A[2, 2] + A[3, 3]) / 4.0
    for i in range(4):
        A[i, i] += 1e-10 * tr
    for col in range(4):
        piv = col
        best = abs(A[col, col])
        for rr in range(col + 1, 4):
            if abs(A[rr, col]) > best:
                best = abs(A[rr, col])
                piv = rr
        if best < 1e-14:
            return False, b
        if piv != col:
            for cc in range(4):
                tmp = A[col, cc]
                A[col, cc] = A[piv, cc]
                A[piv, cc] = tmp
            tmp = b[col]
            b[col] = b[piv]
            b[piv] = tmp
        for rr in range(col + 1, 4):
            fac = A[rr, col] / A[col, col]
            for cc in range(col, 4):
                A[rr, cc] -= fac * A[col, cc]
            b[rr] -= fac * b[col]
    x = np.zeros(4)
    for i in range(3, -1, -1):
        s = b[i]
        for j in range(i + 1, 4):
            s -= A[i, j] * x[j]
        x[i] = s / A[i, i]
    return True, x


@njit(cache=True)
def _sse_given(t, y, yy, tc, m, w):
    n = t.shape[0]
    S = np.zeros((4, 4))
    r = np.zeros(4)
    for i in range(n):
        d = tc - t[i]
        if d <= 0.0:
            return 1e300, np.zeros(4)
        L = math.log(d)
        f = math.exp(m * L)
        g = f * math.cos(w * L)
        h = f * math.sin(w * L)
        x1 = f
        x2 = g
        x3 = h
        S[0, 0] += 1.0
        S[0, 1] += x1
        S[0, 2] += x2
        S[0, 3] += x3
        S[1, 1] += x1 * x1
        S[1, 2] += x1 * x2
        S[1, 3] += x1 * x3
        S[2, 2] += x2 * x2
        S[2, 3] += x2 * x3
        S[3, 3] += x3 * x3
        r[0] += y[i]
        r[1] += x1 * y[i]
        r[2] += x2 * y[i]
        r[3] += x3 * y[i]
    for a in range(4):
        for b in range(a):
            S[a, b] = S[b, a]
    ok, beta = _solve4(S, r)
    if not ok:
        return 1e300, beta
    sse = yy - (beta[0] * r[0] + beta[1] * r[1] + beta[2] * r[2] + beta[3] * r[3])
    if sse < 0.0:
        sse = 0.0
    return sse, beta


@njit(cache=True)
def _fit_window(t, y, tc_lo, tc_hi, w_lo, w_hi):
    """Coarse-to-fine grid over (tc, m, w). Returns best (tc, m, w, A, B, C1, C2, sse)."""
    yy = 0.0
    for i in range(y.shape[0]):
        yy += y[i] * y[i]
    best = 1e300
    btc = tc_lo
    bm = 0.5
    bw = 6.0
    ntc, nm, nw = 8, 10, 14
    for a in range(ntc):
        tc = tc_lo + (tc_hi - tc_lo) * a / (ntc - 1)
        for b in range(nm):
            m = 0.05 + 0.9 * b / (nm - 1)
            for c in range(nw):
                w = w_lo + (w_hi - w_lo) * c / (nw - 1)
                sse, beta = _sse_given(t, y, yy, tc, m, w)
                if sse < best:
                    best = sse
                    btc = tc
                    bm = m
                    bw = w
    dtc = (tc_hi - tc_lo) / (ntc - 1)
    dm = 0.9 / (nm - 1)
    dw = (w_hi - w_lo) / (nw - 1)
    for stage in range(3):
        ctc, cm, cw = btc, bm, bw
        for a in range(-3, 4):
            tc = ctc + dtc * a / 3.0
            if tc < tc_lo or tc > tc_hi:
                continue
            for b in range(-3, 4):
                m = cm + dm * b / 3.0
                if m < 0.01 or m > 1.0:
                    continue
                for c in range(-3, 4):
                    w = cw + dw * c / 3.0
                    if w < w_lo or w > w_hi:
                        continue
                    sse, beta = _sse_given(t, y, yy, tc, m, w)
                    if sse < best:
                        best = sse
                        btc = tc
                        bm = m
                        bw = w
        dtc /= 3.0
        dm /= 3.0
        dw /= 3.0
    sse, beta = _sse_given(t, y, yy, btc, bm, bw)
    out = np.empty(8)
    out[0] = btc
    out[1] = bm
    out[2] = bw
    out[3] = beta[0]
    out[4] = beta[1]
    out[5] = beta[2]
    out[6] = beta[3]
    out[7] = sse
    return out


@njit(cache=True, parallel=True)
def _fits_for_end(logp, end_idx, dts):
    """Fit every window length in dts that ends at end_idx. Rows: dt, tc, m, w, A, B, C1, C2, sse, maxrelerr."""
    res = np.full((dts.shape[0], 10), np.nan)
    for j in prange(dts.shape[0]):
        dt = dts[j]
        start = end_idx - dt
        if start < 0:
            continue
        n = dt + 1
        t = np.arange(n).astype(np.float64)
        y = logp[start:end_idx + 1].copy()
        t2 = float(dt)
        fit = _fit_window(t, y, t2 + 1.0, t2 + dt / 3.0, 1.0, 40.0)
        tc, m, w, A, B, C1, C2 = fit[0], fit[1], fit[2], fit[3], fit[4], fit[5], fit[6]
        mx = 0.0
        for i in range(n):
            d = tc - t[i]
            L = math.log(d)
            f = math.exp(m * L)
            yhat = A + B * f + C1 * f * math.cos(w * L) + C2 * f * math.sin(w * L)
            rel = abs(math.exp(yhat) - math.exp(y[i])) / math.exp(y[i])
            if rel > mx:
                mx = rel
        res[j, 0] = dt
        res[j, 1:9] = fit
        res[j, 9] = mx
    return res


FILTER = {"m": (0.01, 0.99), "w": (2.0, 25.0), "tc_frac": 0.2, "O_min": 2.5, "D_min": 0.5,
          "relerr_max": 0.15, "relerr_ref_vol": 0.01, "relerr_cap": 0.5}


def relerr_tolerance(daily_vol, flt=FILTER):
    """Shu and Zhu's 15% maximum-error bar was set on stock indices (about 1% a day).
    Scale it by the asset's daily volatility so a 3.5%-a-day asset like BTC is judged
    on the same footing; never below 15%, never above the cap."""
    tol = flt["relerr_max"] * daily_vol / flt["relerr_ref_vol"]
    return float(min(max(tol, flt["relerr_max"]), flt["relerr_cap"]))


def qualify(rows, flt=FILTER, relerr_tol=None):
    """Return boolean arrays (positive_bubble, negative_bubble) for fitted rows."""
    dt, tc, m, w, A, B, C1, C2 = (rows[:, i] for i in range(8))
    relerr = rows[:, 9]
    tol = flt["relerr_max"] if relerr_tol is None else relerr_tol
    C = np.sqrt(C1 ** 2 + C2 ** 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        D = m * np.abs(B) / (w * C)
        O = (w / np.pi) * np.log(tc / (tc - dt))
    base = ((m >= flt["m"][0]) & (m <= flt["m"][1]) & (w >= flt["w"][0]) & (w <= flt["w"][1])
            & (tc - dt <= flt["tc_frac"] * dt) & (O >= flt["O_min"]) & (D >= flt["D_min"])
            & (relerr <= tol) & np.isfinite(relerr))
    return base & (B < 0), base & (B > 0)


def lppls_confidence(prices, eval_dates, dts, relerr_tol=None):
    """Confidence indicator per evaluation date: share of windows with a qualifying
    positive (B<0) or negative (B>0) bubble fit, and the median days to tc among them."""
    p = prices.dropna()
    logp = np.log(p.values.astype(float))
    idx = p.index
    dts = np.asarray(dts, dtype=np.int64)
    out = []
    for d in eval_dates:
        end = idx.searchsorted(pd.Timestamp(d), side="right") - 1
        if end < dts.max():
            continue
        rows = _fits_for_end(logp, end, dts)
        rows = rows[np.isfinite(rows[:, 0])]
        vol = float(np.std(np.diff(logp[end - int(dts.max()):end + 1]), ddof=1))
        tol = relerr_tolerance(vol) if relerr_tol is None else relerr_tol
        pos, neg = qualify(rows, relerr_tol=tol)
        tc_days_pos = rows[pos, 1] - rows[pos, 0]
        tc_days_neg = rows[neg, 1] - rows[neg, 0]
        out.append({
            "date": idx[end], "close": float(p.iloc[end]),
            "ci_pos": float(pos.mean()) if len(rows) else np.nan,
            "ci_neg": float(neg.mean()) if len(rows) else np.nan,
            "tc_days_pos_median": float(np.median(tc_days_pos)) if pos.any() else np.nan,
            "tc_days_neg_median": float(np.median(tc_days_neg)) if neg.any() else np.nan,
            "n_windows": int(len(rows)),
            "relerr_tol": tol,
        })
    return pd.DataFrame(out).set_index("date")

