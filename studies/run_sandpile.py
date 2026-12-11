"""Self-organized criticality: the Bak-Tang-Wiesenfeld sandpile, and a market cascade toy.

Usage: python3 -I run_sandpile.py <out_dir>

E1  Drive a 64x64 pile to its critical state; record 200,000 avalanche sizes; fit the power law.
E2  Same action, different results: drop ONE grain on the SAME centre cell in 400 snapshots.
E3  Damage per grain vs how loaded the pile is: random piles at mean height rho, test drops.
E4  Market cascade: forced sellers with thresholds below the price; same 0.5% push at
    different branching ratios n = impact x density of thresholds; damage multiplier ~ 1/(1-n).
"""
import json
import sys
from pathlib import Path

import numpy as np
import powerlaw
from numba import njit

L = 64


@njit(cache=True)
def drop(h, i, j, stack):
    """Add a grain at (i, j) and relax. Returns number of topplings (avalanche size)."""
    n = h.shape[0]
    h[i, j] += 1
    if h[i, j] < 4:
        return 0
    size = 0
    top = 0
    stack[top] = i * n + j
    top += 1
    while top > 0:
        top -= 1
        k = stack[top]
        x = k // n
        y = k % n
        while h[x, y] >= 4:
            h[x, y] -= 4
            size += 1
            if x > 0:
                h[x - 1, y] += 1
                if h[x - 1, y] == 4:
                    stack[top] = (x - 1) * n + y
                    top += 1
            if x < n - 1:
                h[x + 1, y] += 1
                if h[x + 1, y] == 4:
                    stack[top] = (x + 1) * n + y
                    top += 1
            if y > 0:
                h[x, y - 1] += 1
                if h[x, y - 1] == 4:
                    stack[top] = x * n + y - 1
                    top += 1
            if y < n - 1:
                h[x, y + 1] += 1
                if h[x, y + 1] == 4:
                    stack[top] = x * n + y + 1
                    top += 1
    return size


@njit(cache=True)
def drive(h, n_grains, seed, record):
    np.random.seed(seed)
    n = h.shape[0]
    stack = np.empty(16 * n * n, dtype=np.int64)
    sizes = np.zeros(n_grains if record else 1, dtype=np.int64)
    for g in range(n_grains):
        i = np.random.randint(0, n)
        j = np.random.randint(0, n)
        s = drop(h, i, j, stack)
        if record:
            sizes[g] = s
    return sizes


@njit(cache=True)
def test_drops(h, n_tests, seed):
    """Mean damage of one grain dropped at a random cell, each on a fresh copy of h."""
    np.random.seed(seed)
    n = h.shape[0]
    stack = np.empty(16 * n * n, dtype=np.int64)
    out = np.zeros(n_tests, dtype=np.int64)
    for k in range(n_tests):
        g = h.copy()
        out[k] = drop(g, np.random.randint(0, n), np.random.randint(0, n), stack)
    return out


def cascade(shock, n_branch, n_traders=200000, scale=20.0, seed=0, cluster=None):
    """Forced sellers with thresholds below the price. Thresholds ~ exponential(scale %) from
    the current price, so near the price the density is about n_traders/scale per 1%.
    Each forced sale moves the price down by kappa%, set so that n = kappa * density.
    cluster=(centre %, width %, share) bunches that share of thresholds at one level (stops
    under a round number)."""
    rng = np.random.default_rng(seed)
    if cluster is None:
        d = rng.exponential(scale, n_traders)
    else:
        c0, w, share = cluster
        k = int(share * n_traders)
        d = np.concatenate([rng.exponential(scale, n_traders - k), rng.normal(c0, w, k).clip(0.0)])
    d = np.sort(d)
    density0 = (d < 0.5).sum() / 0.5 if cluster is None else (n_traders - int(cluster[2] * n_traders)) / scale
    kappa = n_branch / density0
    move = shock
    done = 0
    for _ in range(100000):
        hit = np.searchsorted(d, move, side="right")
        if hit == done:
            break
        done = hit
        move = shock + kappa * done
        if move > 60:          # runaway: cap the toy at a 60% fall
            break
    return {"n": n_branch, "shock_pct": shock, "total_move_pct": float(min(move, 60.0)),
            "multiplier": float(min(move, 60.0) / shock), "forced_sellers": int(done)}


def main():
    out = Path(sys.argv[1])
    res = {}
    # E1
    h = np.zeros((L, L), dtype=np.int64)
    drive(h, 60000, 1, False)                    # reach the critical state
    sizes = drive(h, 200000, 2, True)
    nz = sizes[sizes > 0]
    fit = powerlaw.Fit(nz, discrete=True, xmin=5, xmax=2000, verbose=False)
    res["E1"] = {"grid": L, "grains_recorded": int(len(sizes)), "share_no_avalanche": float((sizes == 0).mean()),
                 "mean_size": float(sizes.mean()), "median_nonzero": float(np.median(nz)),
                 "p99": float(np.percentile(sizes, 99)), "max": int(sizes.max()),
                 "tau_fit_5_to_2000": float(fit.power_law.alpha),
                 "mean_height": float(h.mean()), "share_height3": float((h == 3).mean())}
    hist_edges = np.unique(np.round(np.logspace(0, np.log10(sizes.max() + 1), 40)).astype(int))
    counts, _ = np.histogram(nz, bins=hist_edges)
    res["E1"]["hist"] = {"edges": hist_edges.tolist(), "counts": counts.tolist()}

    # E2: same grain, same cell, different snapshots
    stack = np.empty(16 * L * L, dtype=np.int64)
    same = []
    for k in range(400):
        drive(h, 997, 100 + k, False)
        g = h.copy()
        same.append(int(drop(g, L // 2, L // 2, stack)))
    same = np.array(same)
    res["E2"] = {"trials": 400, "share_zero": float((same == 0).mean()),
                 "median": float(np.median(same)), "p90": float(np.percentile(same, 90)),
                 "p99": float(np.percentile(same, 99)), "max": int(same.max()),
                 "share_over_100": float((same > 100).mean()), "share_over_1000": float((same > 1000).mean())}

    # E3: damage per grain vs load (random piles, binomial heights with mean rho)
    rows = []
    rng = np.random.default_rng(5)
    for rho in (1.0, 1.5, 1.8, 1.9, 2.0, 2.05, 2.1, 2.125, 2.15, 2.2):
        dmg, big, h3 = [], [], []
        for rep in range(30):
            hh = rng.binomial(3, rho / 3.0, size=(L, L)).astype(np.int64)
            t = test_drops(hh, 60, 1000 + rep)
            dmg.append(t.mean())
            big.append((t > 100).mean())
            h3.append((hh == 3).mean())
        rows.append({"mean_height": rho, "share_height3": float(np.mean(h3)),
                     "mean_damage_per_grain": float(np.mean(dmg)), "share_over_100": float(np.mean(big))})
    res["E3"] = rows

    # E4: market cascade toy: the same 0.5% push at different branching ratios
    res["E4"] = [cascade(0.5, n) for n in (0.3, 0.5, 0.8, 0.9, 0.95, 0.99, 1.05)]
    # E4b: stops bunched 2% below the price (20% of sellers); background n = 0.5
    res["E4b"] = [dict(cascade(s, 0.5, cluster=(2.0, 0.1, 0.2)), shock_pct=s) for s in (0.5, 1.0, 1.5, 1.8, 1.9, 2.0)]
    (out / "sandpile.json").write_text(json.dumps(res, indent=2))
    np.save(out / "sandpile_sizes.npy", sizes)
    np.save(out / "sandpile_same_grain.npy", same)
    pr = {k: v for k, v in res.items()}
    pr["E1"] = {k: v for k, v in res["E1"].items() if k != "hist"}
    print(json.dumps(pr, indent=1))


if __name__ == "__main__":
    main()
