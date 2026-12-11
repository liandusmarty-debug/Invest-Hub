"""Log-normal volatility forecaster and the volatility floor (plan sections 2.5, 6.7, items 19 and 7).

Section 2.5 found daily volatility close to log-normal, persistent and rough, and returns close to
normal once divided by it. So forecast volatility in logs, from recent realized volatility at daily,
weekly and monthly horizons (a HAR model in logs; Corsi, 2009), and scale signals by the forecast.

Section 6.7 found calm weeks hide the biggest surprises, so the risk dial never assumes volatility
below its long-run median: the volatility floor.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


def har_features(log_sig):
    """Daily, weekly (5-day) and monthly (22-day) averages of log volatility, known at the close of t."""
    x = pd.Series(log_sig)
    return pd.DataFrame({"d": x, "w": x.rolling(7).mean(), "m": x.rolling(30).mean()})


@dataclass
class HarLog:
    coef: np.ndarray
    resid_sd: float

    def predict_log(self, feats):
        X = np.column_stack([np.ones(len(feats)), feats[["d", "w", "m"]].values])
        return X @ self.coef

    def predict_sigma(self, feats):
        """Forecast of tomorrow's volatility (mean, with the log-normal correction exp(s^2/2))."""
        return np.exp(self.predict_log(feats) + 0.5 * self.resid_sd ** 2)


def fit_har_log(log_sig):
    """Fit log sig_{t+1} = b0 + bd * d_t + bw * w_t + bm * m_t by least squares. Windows are 7 and 30
    calendar days because BTC trades every day (use 5 and 22 for stocks)."""
    f = har_features(log_sig)
    y = pd.Series(log_sig).shift(-1)
    ok = f.notna().all(axis=1) & y.notna()
    X = np.column_stack([np.ones(ok.sum()), f[ok].values])
    b, *_ = np.linalg.lstsq(X, y[ok].values, rcond=None)
    res = y[ok].values - X @ b
    return HarLog(coef=b, resid_sd=float(res.std(ddof=4)))


def evaluate_forecasts(rd, split="2023-01-01"):
    """Out-of-sample test on daily realized data (columns R, sig): train before `split`, test after.
    Compares the HAR-log forecast with two naive ones: yesterday's realized vol, and the trailing
    30-day standard deviation of daily returns (what most risk tools use). Scores:
      mse_log   mean squared error of log volatility
      qlike     QLIKE loss on variance (lower is better; robust to noisy proxies, Patton 2011)
      r2_log    out-of-sample R^2 of log volatility
      z_kurt    excess kurtosis of next-day returns divided by the forecast (0 = normal)
      share_4sd share of days beyond 4 forecast standard deviations (normal: 0.006%)."""
    ls = np.log(rd.sig)
    tr = ls[ls.index < split]
    model = fit_har_log(tr.values)
    feats = har_features(ls.values)
    pred_log = pd.Series(model.predict_log(feats), index=ls.index)
    pred_sig = np.exp(pred_log + 0.5 * model.resid_sd ** 2)
    cand = {
        "har_log": pred_sig,
        "yesterday_rv": rd.sig,
        "trailing_30d_std": rd.R.rolling(30).std(),
    }
    actual_log = ls.shift(-1)
    R_next = rd.R.shift(-1)
    rv_next = (rd.sig ** 2).shift(-1)
    test = ls.index >= split
    out = {"train_days": int((~test).sum()), "test_days": int(test.sum()),
           "coef": {"const": float(model.coef[0]), "daily": float(model.coef[1]),
                    "weekly": float(model.coef[2]), "monthly": float(model.coef[3])},
           "resid_sd_log": model.resid_sd, "models": {}}
    for name, s in cand.items():
        m = test & s.notna().values & actual_log.notna().values
        f = s[m]
        el = np.log(f) - actual_log[m]
        var_f = f ** 2
        qlike = rv_next[m] / var_f - np.log(rv_next[m] / var_f) - 1
        z = R_next[m] / f
        zz = (z - z.mean()) / z.std()
        ss_tot = ((actual_log[m] - actual_log[m].mean()) ** 2).sum()
        out["models"][name] = {"mse_log": float((el ** 2).mean()), "qlike": float(qlike.mean()),
                               "r2_log": float(1 - (el ** 2).sum() / ss_tot),
                               "z_excess_kurtosis": float(((zz ** 4).mean()) - 3),
                               "share_beyond_4sd": float((np.abs(z) > 4 * 1.0).mean())}
    out["latest"] = {"date": str(ls.index[-1].date()), "forecast_next_day_sigma": float(pred_sig.iloc[-1]),
                     "last_realized_sigma": float(rd.sig.iloc[-1])}
    return out, model, pred_sig


def vol_floor(sigma_forecast, sigma_history, quantile=0.5):
    """Section 6.7 rule: never assume volatility below its long-run median (or another quantile)."""
    floor = float(np.nanquantile(np.asarray(sigma_history, float), quantile))
    return max(float(sigma_forecast), floor), floor


def floor_backtest(returns, window=7, horizon=7, target=0.02, quantile=0.5, min_hist=365):
    """Does the floor keep realized risk near target? Size each week so that position x trailing
    vol x sqrt(horizon) = target, with and without the floor (the floor uses only past vol).
    Report how often the next `horizon` days' P&L breached 2x and 3x the target, overall and in the
    calmest fifth of weeks, and what the floor costs in average exposure."""
    r = pd.Series(returns).dropna()
    vol = r.rolling(window).std()
    rows = []
    for i in range(min_hist, len(r) - horizon, horizon):
        v = vol.iloc[i - 1]
        hist = vol.iloc[:i].dropna()
        floor = hist.quantile(quantile)
        pct = (hist <= v).mean()
        fwd = r.iloc[i:i + horizon].sum()
        for name, sv in (("no_floor", v), ("floor", max(v, floor))):
            size = target / (sv * np.sqrt(horizon))
            rows.append({"date": r.index[i], "rule": name, "size": size, "pnl": size * fwd, "vol_pct": pct})
    df = pd.DataFrame(rows)
    out = {}
    for name, g in df.groupby("rule"):
        calm = g[g.vol_pct <= 0.2]
        out[name] = {"weeks": int(len(g)), "mean_size": float(g["size"].mean()),
                     "breach_2x": float((g.pnl.abs() > 2 * target).mean()),
                     "breach_3x": float((g.pnl.abs() > 3 * target).mean()),
                     "worst_loss_multiple": float(-g.pnl.min() / target),
                     "calm_weeks": int(len(calm)),
                     "calm_breach_2x": float((calm.pnl.abs() > 2 * target).mean()),
                     "calm_breach_3x": float((calm.pnl.abs() > 3 * target).mean()),
                     "realized_risk_vs_target": float(g.pnl.std() / target)}
    return out
