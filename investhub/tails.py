"""Tail gauges: Hill exponent, k-sigma tables, normal vs cubic-law odds (plan sections 2.3, 2.4)."""
import math

import numpy as np
from scipy import stats

def hill_alpha(x, k):
    """Hill estimator of the tail exponent from the k largest values of x (> 0)."""
    x = np.sort(np.asarray(x, dtype=float))[::-1]
    x = x[x > 0]
    if k >= len(x) or k < 5:
        return float("nan")
    logs = np.log(x[:k]) - math.log(x[k])
    return float(k / logs.sum())


def hill_report(returns, fracs=(0.01, 0.02, 0.03, 0.05, 0.075, 0.10), n_boot=400, seed=7):
    """Left tail, right tail and absolute tail exponents across tail fractions,
    plus an iid bootstrap interval at 5% (understates uncertainty: returns cluster)."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    out = {"n": int(len(r)), "by_frac": []}
    for f in fracs:
        k = max(5, int(round(f * len(r))))
        out["by_frac"].append({
            "frac": f, "k": k,
            "left": hill_alpha(-r, int(round(f * (r < 0).sum()))),
            "right": hill_alpha(r, int(round(f * (r > 0).sum()))),
            "abs": hill_alpha(np.abs(r), k),
        })
    rng = np.random.default_rng(seed)
    k5 = max(5, int(round(0.05 * len(r))))
    boots = [hill_alpha(np.abs(rng.choice(r, size=len(r), replace=True)), k5) for _ in range(n_boot)]
    out["abs_5pct"] = hill_alpha(np.abs(r), k5)
    out["abs_5pct_ci90"] = [float(np.percentile(boots, 5)), float(np.percentile(boots, 95))]
    return out


def tail_table(returns, ks=(3, 4, 5, 6), nu=None):
    """Observed count of |z| > k days vs normal and vs Student-t(nu) scaled to unit variance."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    z = (r - r.mean()) / r.std(ddof=1)
    n = len(z)
    rows = []
    for k in ks:
        obs = int((np.abs(z) > k).sum())
        p_norm = 2 * stats.norm.sf(k)
        row = {"k": k, "observed": obs, "normal_expected": n * p_norm,
               "ratio_obs_to_normal": (obs / (n * p_norm)) if p_norm > 0 else float("inf")}
        if nu is not None and nu > 2:
            scale = math.sqrt(nu / (nu - 2))
            p_t = 2 * stats.t.sf(k * scale, df=nu)
            row["student_t_expected"] = n * p_t
        rows.append(row)
    return {"n": n, "rows": rows}


def normal_vs_t_probabilities(ks=(2, 3, 4, 5, 6), nu=3.0):
    """Two-sided probability of a k-sigma move: normal vs Student-t(nu), unit variance."""
    scale = math.sqrt(nu / (nu - 2))
    rows = []
    for k in ks:
        pn = 2 * stats.norm.sf(k)
        pt = 2 * stats.t.sf(k * scale, df=nu)
        rows.append({"k": k, "normal": pn, "student_t": pt, "ratio": pt / pn})
    return rows

