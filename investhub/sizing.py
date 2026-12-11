"""Position sizing: volatility target with a floor, and tail-aware Kelly (plan section 7).

The determinism framework: size for one path, on the lower confidence bound, with fat tails.
Normal-theory Kelly (mu / sigma^2) oversizes when returns have fat tails and the mean is noisy.
"""
import numpy as np
import pandas as pd

from .volatility import vol_floor


def vol_target_size(target_risk, sigma_forecast, sigma_history, quantile=0.5, cap=None):
    """Exposure such that exposure x volatility = target_risk, with volatility floored at its
    long-run median. Returns (size, sigma_used, floor)."""
    s, floor = vol_floor(sigma_forecast, sigma_history, quantile)
    size = target_risk / s
    if cap is not None:
        size = min(size, cap)
    return size, s, floor


def stationary_bootstrap_indices(n, mean_block, rng):
    """Politis and Romano (1994) stationary bootstrap: random blocks with geometric lengths,
    which keeps volatility clustering that an i.i.d. resample destroys."""
    idx = np.empty(n, dtype=np.int64)
    p = 1.0 / mean_block
    i = rng.integers(0, n)
    for k in range(n):
        idx[k] = i
        i = rng.integers(0, n) if rng.random() < p else (i + 1) % n
    return idx


def normal_kelly(returns):
    r = np.asarray(returns, float)
    return float(r.mean() / r.var(ddof=1))


def tail_aware_kelly(returns, conf=0.10, mean_block=10, n_boot=2000, grid=None, seed=5,
                     max_fraction=1.0):
    """Kelly fraction from the trades' own fat-tailed distribution, on a pessimistic mean.

    1. Block-bootstrap the mean per-trade return; take its `conf` quantile (lower bound).
    2. Shift the empirical returns so their mean equals that lower bound (shape and tails kept).
    3. Choose f in [0, max_fraction] maximising the average log growth E[log(1 + f r)] on the
       shifted returns; any f that allows a loss of 100% or more on the worst trade is excluded.
    Returns the fraction alongside normal Kelly, so the gap is visible."""
    r = np.asarray(returns, float)
    r = r[np.isfinite(r)]
    rng = np.random.default_rng(seed)
    means = np.array([r[stationary_bootstrap_indices(len(r), mean_block, rng)].mean() for _ in range(n_boot)])
    mu_lcb = float(np.quantile(means, conf))
    shifted = r - r.mean() + mu_lcb
    grid = np.linspace(0, max_fraction, 401) if grid is None else np.asarray(grid)
    worst = shifted.min()
    best_f, best_g = 0.0, 0.0
    for f in grid:
        if 1 + f * worst <= 0:
            break
        g = np.mean(np.log1p(f * shifted))
        if g > best_g:
            best_f, best_g = float(f), float(g)
    return {"n_trades": int(len(r)), "mean": float(r.mean()), "mean_lcb": mu_lcb, "conf": conf,
            "normal_kelly": normal_kelly(r), "normal_kelly_on_lcb": float(mu_lcb / r.var(ddof=1)),
            "tail_aware_kelly": best_f, "growth_per_trade": best_g,
            "note": "0 means the lower confidence bound of the edge is not positive: do not size up"}


def ruin_odds(returns, fraction, n_trades=500, n_paths=4000, ruin_level=0.5, mean_block=10, seed=9):
    """Share of block-bootstrapped paths whose bankroll ever falls below ruin_level x start."""
    r = np.asarray(returns, float)
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_paths):
        idx = stationary_bootstrap_indices(len(r), mean_block, rng)
        reps = int(np.ceil(n_trades / len(r)))
        path = np.concatenate([r[idx]] * reps)[:n_trades]
        eq = np.cumprod(1 + fraction * path)
        if eq.min() <= ruin_level:
            hits += 1
    return hits / n_paths
