"""Fat-tail pricing panel for the Greeks Desk (plan section 7, item 11).

Price the same option four ways and show the gap to Black-Scholes as the "tail premium":
  bs            Black-Scholes: log-normal price, normal returns, one volatility
  student_t     daily Student-t shocks (the cubic law, nu = 3 by default), same variance
  lognormal_vol normal daily shocks times a log-normal, persistent volatility (section 2.5's model,
                driven by the HAR-log forecaster)
  merton        Merton (1976) jump-diffusion, closed form
Monte Carlo models are made risk-neutral with the empirical martingale correction (Duan and
Simonato, 1998): terminal prices are rescaled so their mean equals the forward. A pure Student-t
has no finite exponential moment, so that correction is what makes the t price usable; treat it
as a stress price, not a fair value.
Units: T in days, volatilities per day, r per day (BTC trades every day; for stocks use trading days).
"""
import math

import numpy as np
from scipy import optimize, stats


def bs_price(S, K, T, sigma, r=0.0, kind="call"):
    S, K, T, sigma = map(np.asarray, (S, K, T, sigma))
    sd = sigma * np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / sd
    d2 = d1 - sd
    if kind == "call":
        return S * stats.norm.cdf(d1) - K * np.exp(-r * T) * stats.norm.cdf(d2)
    return K * np.exp(-r * T) * stats.norm.cdf(-d2) - S * stats.norm.cdf(-d1)


def bs_greeks(S, K, T, sigma, r=0.0, kind="call"):
    sd = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / sd
    pdf = stats.norm.pdf(d1)
    delta = stats.norm.cdf(d1) if kind == "call" else stats.norm.cdf(d1) - 1
    return {"delta": float(delta), "gamma": float(pdf / (S * sd)), "vega_per_vol_point": float(S * pdf * math.sqrt(T))}


def implied_vol(price, S, K, T, r=0.0, kind="call"):
    """Black-Scholes implied volatility (per day) by bracketing; NaN if the price is outside bounds."""
    intrinsic = max(0.0, (S - K * math.exp(-r * T)) if kind == "call" else (K * math.exp(-r * T) - S))
    if not np.isfinite(price) or price <= intrinsic + 1e-12:
        return float("nan")
    f = lambda s: float(bs_price(S, K, T, s, r, kind)) - price  # noqa: E731
    try:
        return optimize.brentq(f, 1e-6, 5.0, xtol=1e-10)
    except ValueError:
        return float("nan")


def merton_price(S, K, T, sigma, lam, mu_j, sig_j, r=0.0, kind="call", n_terms=60):
    """Merton jump-diffusion: lam jumps per day, log-jump ~ N(mu_j, sig_j^2), diffusion sigma per day."""
    k = math.exp(mu_j + 0.5 * sig_j ** 2) - 1
    lam_p = lam * (1 + k)
    total = 0.0
    for n in range(n_terms):
        s_n = math.sqrt(sigma ** 2 + n * sig_j ** 2 / T)
        r_n = r - lam * k + n * math.log(1 + k) / T
        w = math.exp(-lam_p * T + n * math.log(lam_p * T) - math.lgamma(n + 1)) if lam_p * T > 0 else (1.0 if n == 0 else 0.0)
        total += w * float(bs_price(S, K, T, s_n, r_n, kind))
    return total


def _price_from_terminal(S, K, T, X, r, kind):
    ST = S * np.exp(X)
    ST *= S * math.exp(r * T) / ST.mean()          # empirical martingale correction
    pay = np.maximum(ST[:, None] - K[None, :], 0) if kind == "call" else np.maximum(K[None, :] - ST[:, None], 0)
    return math.exp(-r * T) * pay.mean(axis=0)


def mc_student_t(S, K, T, sigma, nu=3.0, r=0.0, kind="put", n_paths=200_000, seed=1):
    """Daily Student-t(nu) shocks scaled to daily volatility sigma, summed over T days."""
    rng = np.random.default_rng(seed)
    K = np.atleast_1d(np.asarray(K, float))
    scale = sigma / math.sqrt(nu / (nu - 2))
    X = np.zeros(n_paths)
    for _ in range(int(T)):
        X += scale * rng.standard_t(nu, n_paths)
    return _price_from_terminal(S, K, T, X, r, kind)


def mc_lognormal_vol(S, K, T, sig0, har=None, s_log=0.55, phi=0.9, sig_bar=None, r=0.0, kind="put",
                     n_paths=200_000, seed=2):
    """Normal shocks times a log-normal volatility. With `har` (a volatility.HarLog), log-volatility
    follows the fitted HAR-log dynamics with its residual spread; without it, an AR(1) in log-vol with
    persistence phi and stationary spread s_log. By default the level is set so the average variance
    equals sig0^2 (a like-for-like comparison with Black-Scholes at sig0); pass sig_bar to set the
    median volatility instead."""
    rng = np.random.default_rng(seed)
    K = np.atleast_1d(np.asarray(K, float))
    X = np.zeros(n_paths)
    if har is not None:
        b0, bd, bw, bm = har.coef
        hist = np.full((n_paths, 30), math.log(sig0))
        for _ in range(int(T)):
            d, w, m = hist[:, -1], hist[:, -7:].mean(axis=1), hist.mean(axis=1)
            lv = b0 + bd * d + bw * w + bm * m + har.resid_sd * rng.standard_normal(n_paths)
            X += np.exp(lv) * rng.standard_normal(n_paths)
            hist = np.column_stack([hist[:, 1:], lv])
    else:
        mu = math.log(sig_bar) if sig_bar else math.log(sig0) - s_log ** 2
        e = s_log * math.sqrt(1 - phi ** 2)
        lv = mu + s_log * rng.standard_normal(n_paths)          # start from the stationary spread
        for _ in range(int(T)):
            lv = mu + phi * (lv - mu) + e * rng.standard_normal(n_paths)
            X += np.exp(lv) * rng.standard_normal(n_paths)
    return _price_from_terminal(S, K, T, X, r, kind)


def mc_historical(S, K, T, daily_returns, r=0.0, kind="put", n_paths=100_000, mean_block=10, seed=3):
    """Block-bootstrapped historical daily returns (keeps clustering and the real tails), demeaned."""
    rng = np.random.default_rng(seed)
    K = np.atleast_1d(np.asarray(K, float))
    x = np.asarray(daily_returns, float)
    x = x[np.isfinite(x)] - np.nanmean(x)
    n = len(x)
    p = 1.0 / mean_block
    X = np.zeros(n_paths)
    pos = rng.integers(0, n, n_paths)
    for _ in range(int(T)):
        X += x[pos]
        jump = rng.random(n_paths) < p
        pos = np.where(jump, rng.integers(0, n, n_paths), (pos + 1) % n)
    return _price_from_terminal(S, K, T, X, r, kind)


def tail_premium_panel(S, strikes, T, sigma, prices_by_model, kind="put"):
    """Rows per strike: each model's price, its premium over Black-Scholes, and its implied vol
    (annualised on 365 days), so the model smile can sit next to Deribit's when that feed exists."""
    strikes = np.asarray(strikes, float)
    bs = bs_price(S, strikes, T, sigma, 0.0, kind)
    rows = []
    for i, K in enumerate(strikes):
        row = {"strike": float(K), "moneyness": float(K / S), "bs": float(bs[i]),
               "bs_iv_annual": float(sigma * math.sqrt(365))}
        for name, pr in prices_by_model.items():
            p = float(pr[i])
            row[name] = p
            row[f"{name}_premium"] = p / float(bs[i]) - 1 if bs[i] > 0 else float("nan")
            row[f"{name}_iv_annual"] = implied_vol(p, S, K, T, 0.0, kind) * math.sqrt(365)
        rows.append(row)
    return rows
