"""BTC criticality study: tails, LPPLS confidence history, validation, current gauges.

Usage: python3 -I run_btc_study.py <btc_daily.csv> <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import criticality as cr  # noqa: E402

DTS = np.arange(60, 721, 20)  # 34 window lengths, 60 to 720 days


def main():
    src, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    p = pd.read_csv(src, index_col=0, parse_dates=True)["close"].astype(float)
    res = {"asset": "BTC/USD (Bitstamp)", "data_from": str(p.index[0].date()), "data_to": str(p.index[-1].date()),
           "last_close": float(p.iloc[-1])}

    # 1. tails on daily log returns since 2015
    r = np.log(p).diff().dropna()
    r15 = r[r.index >= "2015-01-01"]
    hill = cr.hill_report(r15.values)
    nu = hill["abs_5pct"]
    res["daily_vol"] = float(r15.std())
    res["hill"] = hill
    res["tail_table"] = cr.tail_table(r15.values, ks=(3, 4, 5, 6), nu=nu)
    res["normal_vs_t3"] = cr.normal_vs_t_probabilities(nu=3.0)
    # big down days: observed vs normal with the same volatility
    sd = r15.std()
    big = []
    for drop in (0.10, 0.15, 0.20):
        obs = int((r15 <= np.log(1 - drop)).sum())
        from scipy import stats
        exp_n = len(r15) * stats.norm.cdf((np.log(1 - drop) - r15.mean()) / sd)
        big.append({"drop": drop, "observed_days": obs, "normal_expected_days": float(exp_n)})
    res["big_down_days"] = big

    # 2. LPPLS confidence, weekly since 2015 plus the latest day
    dates = list(pd.date_range("2015-01-04", p.index[-1], freq="7D"))
    if dates[-1] != p.index[-1]:
        dates.append(p.index[-1])
    ci = cr.lppls_confidence(p, dates, DTS)
    ci.to_csv(out / "btc_lppls_weekly.csv")

    # 3. validation against major peaks (40%+ fall within a year)
    peaks = [pk for pk in cr.major_peaks(p, 120, 0.40, 365) if pk["date"] >= pd.Timestamp("2015-06-01")]
    pk_rows = []
    for pk in peaks:
        win = ci[(ci.index >= pk["date"] - pd.Timedelta(days=90)) & (ci.index <= pk["date"] + pd.Timedelta(days=7))]
        first = win[win.ci_pos >= 0.1]
        pk_rows.append({
            "peak_date": str(pk["date"].date()), "peak_price": pk["price"],
            "fall_next_year": pk["drawdown_next_year"],
            "max_ci_pos_90d_before": float(win.ci_pos.max()) if len(win) else None,
            "first_ci_pos_ge_0.1_days_before": int((pk["date"] - first.index[0]).days) if len(first) else None,
        })
    res["peaks"] = pk_rows

    # signal precision vs base rate: does a 20%+ fall follow within 120 days?
    fwd = pd.Series({d: cr.drawdown_after(p, d, 120) for d in ci.index})
    ci["fwd_dd_120"] = fwd
    usable = ci[ci.index <= p.index[-1] - pd.Timedelta(days=120)]
    base_rate = float((usable.fwd_dd_120 <= -0.20).mean())
    prec = {}
    for thr in (0.1, 0.2, 0.3):
        sig = usable[usable.ci_pos >= thr]
        prec[str(thr)] = {"n_signal_weeks": int(len(sig)),
                          "share_followed_by_20pct_fall": float((sig.fwd_dd_120 <= -0.20).mean()) if len(sig) else None}
    res["precision"] = {"base_rate_20pct_fall_within_120d": base_rate, "by_threshold": prec,
                        "n_weeks": int(len(usable))}
    # negative bubbles vs subsequent rebounds
    fwd_up = pd.Series({d: (p.iloc[p.index.searchsorted(d):p.index.searchsorted(d) + 121].max()
                            / p.iloc[p.index.searchsorted(d)] - 1) for d in usable.index})
    usable = usable.assign(fwd_up_120=fwd_up)
    base_up = float((usable.fwd_up_120 >= 0.30).mean())
    negsig = usable[usable.ci_neg >= 0.1]
    res["negative_bubble_check"] = {
        "base_rate_30pct_rise_within_120d": base_up,
        "n_weeks_ci_neg_ge_0.1": int(len(negsig)),
        "share_followed_by_30pct_rise": float((negsig.fwd_up_120 >= 0.30).mean()) if len(negsig) else None,
    }
    ci.to_csv(out / "btc_lppls_weekly.csv")

    # 4. current gauges
    res["now"] = {
        "lppls": ci.iloc[-1][["ci_pos", "ci_neg", "tc_days_pos_median", "tc_days_neg_median"]].to_dict(),
        "superexp_180d": cr.superexp_score(p, 180),
        "superexp_365d": cr.superexp_score(p, 365),
        "slowing_down": cr.slowing_down(p),
        "runup": cr.runup_flag(p),
        "peak_since_2025": {"date": str(p[p.index >= "2025-01-01"].idxmax().date()),
                            "price": float(p[p.index >= "2025-01-01"].max())},
        "drawdown_from_peak": float(p.iloc[-1] / p[p.index >= "2025-01-01"].max() - 1),
        "low_dec_2026": {"date": str(p[p.index >= "2026-11-01"].idxmin().date()),
                         "price": float(p[p.index >= "2026-11-01"].min())},
    }
    (out / "btc_study.json").write_text(json.dumps(res, indent=2, default=str))
    print(json.dumps({k: res[k] for k in ("peaks", "precision", "negative_bubble_check", "now")}, indent=1, default=str))


if __name__ == "__main__":
    main()
