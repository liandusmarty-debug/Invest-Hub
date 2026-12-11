"""Price-path gauges: super-exponential score, critical slowing down, run-up check, peaks,
and the calm-market (volatility paradox) reading from plan section 6.7."""
import math

import numpy as np
import pandas as pd
from scipy import stats

def superexp_score(prices, window=180):
    """t-statistic of the quadratic term in ln p = a + b t + c t^2 over the trailing window.
    Positive and large = growth is accelerating (faster than exponential)."""
    y = np.log(prices.dropna().values[-window:].astype(float))
    t = np.arange(len(y), dtype=float)
    t = (t - t.mean()) / t.std()
    X = np.column_stack([np.ones_like(t), t, t ** 2])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    # Newey-West style inflation is skipped; residuals are autocorrelated, so treat as a gauge
    s2 = resid @ resid / (len(y) - 3)
    cov = s2 * np.linalg.inv(X.T @ X)
    return {"window": window, "convexity": float(beta[2]), "t_stat": float(beta[2] / math.sqrt(cov[2, 2]))}


def slowing_down(prices, detrend=60, roll=120, lookback=250):
    """Critical slowing down: lag-1 autocorrelation and variance of detrended log price,
    with Kendall tau of each over the lookback (positive tau = rising)."""
    lp = np.log(prices.dropna().astype(float))
    resid = lp - lp.rolling(detrend, center=False).mean()
    resid = resid.dropna()
    ar1 = resid.rolling(roll).apply(lambda v: np.corrcoef(v[:-1], v[1:])[0, 1], raw=True)
    var = resid.rolling(roll).var()
    a = ar1.dropna().iloc[-lookback:]
    v = var.dropna().iloc[-lookback:]
    tau_a = stats.kendalltau(np.arange(len(a)), a.values).statistic if len(a) > 10 else np.nan
    tau_v = stats.kendalltau(np.arange(len(v)), v.values).statistic if len(v) > 10 else np.nan
    return {"ar1_now": float(a.iloc[-1]), "kendall_tau_ar1": float(tau_a),
            "var_now": float(v.iloc[-1]), "kendall_tau_var": float(tau_v)}


def runup_flag(prices, days_2y=730, days_6m=182):
    """Run-up check in the spirit of Greenwood, Shleifer and You (2019): a 100%+ rise over
    two years, faster in the last six months than the two-year pace, with volatility rising."""
    p = prices.dropna().astype(float)
    if len(p) < days_2y + 1:
        return None
    r2 = math.log(p.iloc[-1] / p.iloc[-1 - days_2y])
    r6 = math.log(p.iloc[-1] / p.iloc[-1 - days_6m])
    lr = np.log(p).diff().dropna()
    vol6 = lr.iloc[-days_6m:].std()
    vol2 = lr.iloc[-days_2y:].std()
    return {
        "two_year_return": math.exp(r2) - 1,
        "six_month_share_of_2y_log_move": (r6 / r2) if r2 != 0 else float("nan"),
        "vol_6m_over_vol_2y": float(vol6 / vol2),
        "flag_100pct": bool(math.exp(r2) - 1 >= 1.0),
        "flag_accelerating": bool(r2 > 0 and r6 / r2 > days_6m / days_2y),
        "flag_vol_rising": bool(vol6 > vol2),
    }


def drawdown_after(prices, date, horizon_days):
    p = prices.dropna()
    i = p.index.searchsorted(pd.Timestamp(date))
    seg = p.iloc[i:i + horizon_days + 1]
    if len(seg) < 2:
        return np.nan
    return float(seg.min() / seg.iloc[0] - 1)


def major_peaks(prices, half_window=120, min_drawdown=0.40, horizon=365):
    """Local maxima (highest within +/- half_window days) followed by a fall of min_drawdown or more."""
    p = prices.dropna()
    roll_max = p.rolling(2 * half_window + 1, center=True, min_periods=half_window).max()
    cands = p[(p == roll_max)]
    peaks = []
    for d, v in cands.items():
        dd = drawdown_after(p, d, horizon)
        if dd <= -min_drawdown:
            peaks.append({"date": d, "price": float(v), "drawdown_next_year": dd})
    # de-duplicate peaks closer than half_window
    out = []
    for pk in peaks:
        if out and (pk["date"] - out[-1]["date"]).days < half_window:
            if pk["price"] > out[-1]["price"]:
                out[-1] = pk
        else:
            out.append(pk)
    return out


def vol_percentile(prices, window=7, history_days=None):
    """Where today's trailing volatility sits in its own history (0 = calmest, 1 = wildest).
    Uses only the past, so it can be read at any date."""
    lr = np.log(prices.dropna().astype(float)).diff().dropna()
    vol = lr.rolling(window).std().dropna()
    hist = vol if history_days is None else vol.iloc[-history_days:]
    return float((hist <= vol.iloc[-1]).mean()), float(vol.iloc[-1])


# Section 6.7 test, both halves of 2019-2026: share of weeks whose next-week biggest move topped
# twice what volatility implied, by quintile of this week's volatility.
CALM_SURPRISE_BY_QUINTILE = {1: 0.24, 5: 0.04}


def calm_market_surprise(prices, window=7):
    """Calm-market surprise card: this week's volatility quintile and the measured odds that next
    week's biggest move tops 2x what volatility implies (section 6.7)."""
    pct, vol = vol_percentile(prices, window)
    q = min(5, int(pct * 5) + 1)
    label = {1: "calmest fifth: volatility likely understates the risk",
             5: "wildest fifth: volatility already prices most of the danger"}.get(q, "middle")
    return {"vol_daily": vol, "vol_percentile": pct, "quintile": q, "label": label,
            "surprise_odds_calmest": CALM_SURPRISE_BY_QUINTILE[1],
            "surprise_odds_wildest": CALM_SURPRISE_BY_QUINTILE[5]}
