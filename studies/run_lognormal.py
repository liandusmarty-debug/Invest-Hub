"""Where does the log-normal belong? Tests on BTC (5-minute data, 2019-2026) and the VIX.

Usage: python3 -I run_lognormal.py <btc_1min_2019.npz> <vix-daily.csv> <out_dir>

1. Daily realized volatility (sum of squared 5-minute log returns): is log-vol normal?
2. Daily returns divided by that day's realized volatility: are they normal?
3. Fit daily returns with normal, Student-t and a normal-lognormal mixture (Clark 1973).
4. Tail of |returns|: power law vs lognormal (Clauset, Shalizi and Newman method, `powerlaw` package).
5. Roughness of log-vol: Hurst exponent H from m(q, lag) = E|log s(t+lag) - log s(t)|^q ~ lag^(qH).
6. VIX: is log VIX closer to normal than VIX?
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import powerlaw
from scipy import optimize, stats

warnings.filterwarnings("ignore")


def moments(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    jb = stats.jarque_bera(x)
    return {"n": int(len(x)), "mean": float(x.mean()), "std": float(x.std(ddof=1)),
            "skew": float(stats.skew(x)), "excess_kurtosis": float(stats.kurtosis(x)),
            "jarque_bera": float(jb.statistic)}


def nln_negll(params, r, gh_x, gh_w):
    """Normal-lognormal mixture: r = m + sigma*eps, ln sigma ~ N(mu, s^2)."""
    m, mu, log_s = params
    s = np.exp(log_s)
    sig = np.exp(mu + s * np.sqrt(2.0) * gh_x)          # quadrature nodes for ln sigma
    dens = (gh_w / np.sqrt(np.pi))[None, :] * stats.norm.pdf((r[:, None] - m) / sig[None, :]) / sig[None, :]
    f = dens.sum(axis=1)
    return -np.sum(np.log(np.maximum(f, 1e-300)))


def main():
    src, vix_src, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    z = np.load(src)
    t = pd.to_datetime(z["t"], unit="s", utc=True)
    c = pd.Series(z["c"], index=t)
    c5 = c.resample("5min").last().dropna()
    r5 = np.log(c5).diff().dropna()
    day = r5.index.floor("D")
    rv = (r5 ** 2).groupby(day).sum()
    cnt = r5.groupby(day).count()
    R = r5.groupby(day).sum()
    keep = cnt >= 280                       # full days only
    rv, R = rv[keep], R[keep]
    rv = rv[rv > 0]
    R = R.loc[rv.index]
    sig = np.sqrt(rv)
    res = {"sample": {"from": str(rv.index[0].date()), "to": str(rv.index[-1].date()), "days": int(len(rv))}}

    # 1-2. log-vol and standardized returns
    res["raw_daily_returns"] = moments(R)
    res["realized_vol_level"] = moments(sig)
    res["log_realized_vol"] = moments(np.log(sig))
    zstd = R / sig
    res["returns_over_realized_vol"] = moments(zstd)
    zz = (zstd - zstd.mean()) / zstd.std()
    rr = (R - R.mean()) / R.std()
    res["share_beyond_k_sigma"] = {str(k): {"raw": float((np.abs(rr) > k).mean()),
                                             "vol_standardized": float((np.abs(zz) > k).mean()),
                                             "normal": float(2 * stats.norm.sf(k))} for k in (2, 3, 4, 5)}

    # 3. model comparison on daily returns
    r = R.values - 0.0
    n = len(r)
    mu_n, sd_n = r.mean(), r.std()
    ll_norm = stats.norm.logpdf(r, mu_n, sd_n).sum()
    df_t, loc_t, sc_t = stats.t.fit(r)
    ll_t = stats.t.logpdf(r, df_t, loc_t, sc_t).sum()
    gh_x, gh_w = np.polynomial.hermite.hermgauss(40)
    best = None
    for s0 in (0.3, 0.6, 0.9):
        x0 = [mu_n, np.log(sd_n) - s0 ** 2 / 2, np.log(s0)]
        o = optimize.minimize(nln_negll, x0, args=(r, gh_x, gh_w), method="Nelder-Mead",
                              options={"maxiter": 4000, "xatol": 1e-7, "fatol": 1e-7})
        if best is None or o.fun < best.fun:
            best = o
    ll_nln = -best.fun
    m_hat, mu_hat, s_hat = best.x[0], best.x[1], float(np.exp(best.x[2]))
    ll_oracle = stats.norm.logpdf(r, 0.0, sig.values).sum()   # if you knew each day's realized vol
    aic = lambda ll, k: 2 * k - 2 * ll  # noqa: E731
    res["model_fit_daily_returns"] = {
        "normal": {"loglik": float(ll_norm), "aic": float(aic(ll_norm, 2))},
        "student_t": {"loglik": float(ll_t), "aic": float(aic(ll_t, 3)), "df": float(df_t)},
        "normal_lognormal_mixture": {"loglik": float(ll_nln), "aic": float(aic(ll_nln, 3)),
                                     "s_of_log_vol": s_hat, "median_daily_vol": float(np.exp(mu_hat))},
        "normal_given_realized_vol_oracle": {"loglik": float(ll_oracle),
                                             "note": "uses the same day's realized vol, so it is an upper bound, not a forecast"},
        "log_realized_vol_sd_observed": float(np.log(sig).std()),
    }

    # 4. tails: power law vs lognormal (and others) on |daily| and |hourly| returns
    tails = {}
    c60 = c.resample("60min").last().dropna()
    r60 = np.log(c60).diff().dropna()
    for name, x in (("daily_abs_returns", np.abs(R.values)), ("hourly_abs_returns", np.abs(r60.values))):
        x = x[x > 0]
        fit = powerlaw.Fit(x, verbose=False)
        row = {"n": int(len(x)), "alpha": float(fit.power_law.alpha), "xmin": float(fit.power_law.xmin),
               "n_tail": int((x >= fit.power_law.xmin).sum())}
        for other in ("lognormal", "exponential", "truncated_power_law"):
            Rr, p = fit.distribution_compare("power_law", other, normalized_ratio=True)
            row[f"vs_{other}"] = {"loglik_ratio_R": float(Rr), "p": float(p)}
        tails[name] = row
    res["tail_tests"] = tails

    # 5. rough volatility: H from log realized vol increments
    ls = np.log(sig.values)
    lags = np.arange(1, 51)
    qs = [0.5, 1.0, 1.5, 2.0, 3.0]
    zeta = {}
    for q in qs:
        mq = [np.mean(np.abs(ls[l:] - ls[:-l]) ** q) for l in lags]
        slope = np.polyfit(np.log(lags), np.log(mq), 1)[0]
        zeta[str(q)] = float(slope)
    H_by_q = {k: v / float(k) for k, v in zeta.items()}
    res["rough_vol"] = {"zeta_q": zeta, "H_by_q": H_by_q, "H_q2": H_by_q["2.0"],
                        "note": "measurement noise in realized vol biases H down a little"}
    # long memory: autocorrelation of log-vol at chosen lags
    acf = {str(L): float(np.corrcoef(ls[L:], ls[:-L])[0, 1]) for L in (1, 5, 20, 60, 120, 250)}
    res["log_vol_autocorrelation"] = acf

    # 6. VIX
    vix = pd.read_csv(vix_src, parse_dates=["DATE"]).set_index("DATE")["CLOSE"].astype(float).dropna()
    res["vix"] = {"from": str(vix.index[0].date()), "to": str(vix.index[-1].date()),
                  "level": moments(vix.values), "log_level": moments(np.log(vix.values)),
                  "daily_log_change": moments(np.diff(np.log(vix.values)))}

    # series for charts
    pd.DataFrame({"R": R, "rv": rv, "sig": sig}).to_csv(out / "btc_daily_realized.csv")
    (out / "lognormal.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
