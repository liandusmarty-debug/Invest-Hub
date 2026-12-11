"""Strategy scorecard with a fat-tailed null (plan section 7, item 13).

Lucky tails make bad strategies look skilled under normal t-tests. Test instead against a
stationary block bootstrap of the returns with the mean removed (the null of no edge), which keeps
the fat tails and volatility clustering.
"""
import numpy as np
import pandas as pd
from scipy import stats

from .sizing import stationary_bootstrap_indices


def sharpe(r, periods=365):
    r = np.asarray(r, float)
    return float(r.mean() / r.std(ddof=1) * np.sqrt(periods))


def edge_test(strategy_returns, mean_block=10, n_boot=5000, seed=17, periods=365):
    """One-sided tests that the strategy's mean return is above zero.
    normal_t_p      classic t-test p-value (assumes independent, normal returns)
    bootstrap_p     share of null bootstrap samples (demeaned, block-resampled) whose mean is at
                    least the observed mean
    Also the Sharpe ratio with a 90% bootstrap interval."""
    r = np.asarray(strategy_returns, float)
    r = r[np.isfinite(r)]
    n = len(r)
    t = r.mean() / (r.std(ddof=1) / np.sqrt(n))
    p_t = float(stats.t.sf(t, n - 1))
    rng = np.random.default_rng(seed)
    null = r - r.mean()
    nm, sh = [], []
    for _ in range(n_boot):
        idx = stationary_bootstrap_indices(n, mean_block, rng)
        nm.append(null[idx].mean())
        sh.append(sharpe(r[idx], periods))
    p_b = float((np.array(nm) >= r.mean()).mean())
    return {"n": n, "mean": float(r.mean()), "sharpe": sharpe(r, periods),
            "sharpe_ci90": [float(np.percentile(sh, 5)), float(np.percentile(sh, 95))],
            "normal_t_p": p_t, "bootstrap_p": p_b,
            "verdict": "edge" if p_b < 0.05 else "indistinguishable from luck"}


def hit_or_miss(table, base_rate=0.5):
    """Annual-report scorecard: `table` has one row per stated strategy with a boolean column 'hit'.
    Tests the hit rate against a base rate (what a coin, or the sector, would score) with an exact
    binomial test."""
    df = pd.DataFrame(table)
    k, n = int(df.hit.sum()), int(len(df))
    test = stats.binomtest(k, n, base_rate, alternative="greater")
    ci = test.proportion_ci(0.90)
    return {"strategies": n, "hits": k, "hit_rate": k / n if n else float("nan"), "base_rate": base_rate,
            "p_value": float(test.pvalue), "hit_rate_ci90": [float(ci.low), float(ci.high)]}


def lucky_strategy_rate(returns, n_strategies=200, hold=20, mean_block=10, seed=23, periods=365):
    """How often does a strategy with no edge pass a normal t-test at 5%? Random long/flat timing
    rules on the real returns: under the t-test the rate is inflated when returns cluster."""
    r = np.asarray(returns, float)
    r = r[np.isfinite(r)]
    rng = np.random.default_rng(seed)
    passes_t = passes_b = 0
    for _ in range(n_strategies):
        blocks = rng.random(len(r) // hold + 1) < 0.5
        pos = np.repeat(blocks, hold)[:len(r)].astype(float)
        s = (pos * r)[pos > 0]
        if len(s) < 50:
            continue
        res = edge_test(s - r.mean(), mean_block, n_boot=400, seed=int(rng.integers(1e9)), periods=periods)
        passes_t += res["normal_t_p"] < 0.05
        passes_b += res["bootstrap_p"] < 0.05
    return {"strategies": n_strategies, "false_pass_rate_t_test": passes_t / n_strategies,
            "false_pass_rate_bootstrap": passes_b / n_strategies}
