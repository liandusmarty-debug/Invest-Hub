"""Self-organized criticality: the Bak-Tang-Wiesenfeld sandpile and the forced-seller cascade
(plan sections 4.1 and 4.2). The same code drives the Sandpile lab's numbers and the Little Big
Short engine's crash mechanics."""
import numpy as np
from numba import njit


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


def multiplier(n):
    """Mean cascade size for branching number n: a push is multiplied by about 1/(1 - n)."""
    return float("inf") if n >= 1 else 1.0 / (1.0 - n)


def branching_from_positioning(forced_sales_per_1pct, impact_per_unit):
    """Section 4.2: n ~ (forced selling triggered per 1% fall) x (price impact per unit of selling),
    in consistent units (e.g. $ of forced sales per 1% fall, and % move per $). The forward-looking
    fragility card uses this once open interest, liquidation levels and depth feeds exist."""
    return float(forced_sales_per_1pct * impact_per_unit)
