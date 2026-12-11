"""Desk tools on real BTC data: fat-tail option panel (Greeks Desk), tail-aware Kelly and the
scorecard's fat-tailed null, the quantum sandbox, and the Little Big Short engine's statistics.

Usage: python3 -I run_desk_tools.py <btc_daily.csv> <btc_1min_2019.npz> <out_dir>
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investhub import data, pricing, quantum, scorecard, sizing, tails, volatility  # noqa: E402
from investhub.game import Market, Params  # noqa: E402


def main():
    daily, mins, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    p = data.btc_daily(daily)
    pc = p.iloc[:-1]                                  # complete days
    r = np.log(pc).diff().dropna()
    r15 = r[r.index >= "2015-01-01"]
    r19 = r[r.index >= "2019-01-01"]
    S = float(p.iloc[-1])
    res = {"spot": S, "spot_time": "2026-12-10 11:35 UTC"}

    # ---- 1. Greeks Desk: fat-tail panel, 30-day options
    T = 30
    strikes = np.round(S * np.array([0.5, 0.6, 0.7, 0.8, 0.9, 1.0]), -2)
    sig_lr = float(r19.std())
    rd = data.realized_daily(data.btc_minutes(mins))
    har = volatility.fit_har_log(np.log(rd.sig).values)
    feats = volatility.har_features(np.log(rd.sig).values)
    sig_today = float(har.predict_sigma(feats.iloc[[-1]])[0])
    x = r19.values
    hist_scaled = (x - x.mean()) / x.std() * sig_lr
    models = {
        "student_t3": pricing.mc_student_t(S, strikes, T, sig_lr, nu=3, kind="put"),
        "historical": pricing.mc_historical(S, strikes, T, hist_scaled, kind="put"),
        # jumps: 2 a month of -6% +/- 8%, diffusion shrunk so total variance matches sig_lr
        "merton": np.array([pricing.merton_price(S, k, T, math.sqrt(sig_lr ** 2 - 0.02 * (0.06 ** 2 + 0.08 ** 2)),
                                                 0.02, -0.06, 0.08, kind="put") for k in strikes]),
    }
    res["panel_like_for_like"] = {"sigma_daily": sig_lr, "sigma_annual": sig_lr * math.sqrt(365), "T_days": T,
                                  "rows": pricing.tail_premium_panel(S, strikes, T, sig_lr, models, "put")}
    # today: BS at the HAR forecast vs log-normal vol that starts there and mean-reverts (HAR dynamics)
    models_today = {
        "har_lognormal_vol": pricing.mc_lognormal_vol(S, strikes, T, sig_today, har=har, kind="put"),
        "historical": pricing.mc_historical(S, strikes, T, (x - x.mean()) / x.std() * sig_today, kind="put"),
    }
    res["panel_today"] = {"sigma_daily_har_forecast": sig_today, "sigma_annual": sig_today * math.sqrt(365),
                          "rows": pricing.tail_premium_panel(S, strikes, T, sig_today, models_today, "put")}
    res["greeks_atm_today"] = pricing.bs_greeks(S, S, T, sig_today, kind="put")

    # ---- 2. Sizing: normal Kelly vs tail-aware Kelly on a simple real rule
    ma = pc.rolling(200).mean()
    inpos = (pc > ma).shift(1).fillna(False)
    rule = np.exp(r15[inpos.reindex(r15.index).fillna(False).values]) - 1
    k = sizing.tail_aware_kelly(rule.values, conf=0.10, n_boot=2000, max_fraction=3.0)
    k["rule"] = "long BTC on days after a close above its 200-day average, 2015 to 2026"
    k["ruin_odds_halving_500_days"] = {
        "normal_kelly_capped_3x": sizing.ruin_odds(rule.values, min(k["normal_kelly"], 3.0), n_trades=500, n_paths=2000),
        "tail_aware": sizing.ruin_odds(rule.values, k["tail_aware_kelly"], n_trades=500, n_paths=2000),
        "half_tail_aware": sizing.ruin_odds(rule.values, k["tail_aware_kelly"] / 2, n_trades=500, n_paths=2000)}
    res["kelly"] = k

    # ---- 3. Scorecard: the same rule, normal t-test vs block bootstrap; and lucky strategies
    res["scorecard_rule"] = scorecard.edge_test(rule.values, n_boot=3000)
    res["scorecard_lucky"] = scorecard.lucky_strategy_rate(r15.values, n_strategies=200)

    # ---- 4. Quantum sandbox
    q = quantum.compare(r15.values, n_qubits=5, trials=200)
    probs, edges, tail = quantum.discretise(r15.values, 5)
    q["qiskit_matches_numpy"] = bool(np.allclose(quantum.qiskit_check(probs, tail, (0, 1, 2, 4)),
                                                 quantum.qae_statevector(probs, tail, (0, 1, 2, 4)), atol=1e-9))
    res["quantum"] = q

    # ---- 5. Little Big Short engine: does the simulated market look like the real one?
    from investhub.game import paradox_check
    res["game_validation"] = paradox_check(seeds=30)
    sims = []
    for seed in range(60):
        m = Market(Params(), seed=seed)
        log = m.run(2520)
        rr = np.array([d["ret"] for d in log])
        z = (rr - rr.mean()) / rr.std()
        casc = [d for d in log if d["event"] and d["event"]["type"].startswith("forced")]
        big = np.where(rr <= -0.07)[0]
        sims.append({"hill": tails.hill_alpha(np.abs(rr), int(0.05 * len(rr))), "kurt": float(stats.kurtosis(rr)),
                     "beyond_4sd": int((np.abs(z) > 4).sum()), "cascades": len(casc),
                     "big_falls": int(len(big)),
                     "big_falls_after_calm_load": int(sum(1 for i in big if i > 0 and log[i - 1]["load"] >= 0.6))})
    sd = pd.DataFrame(sims)
    res["game"] = {"sims": len(sd), "years_each": 10, "hill_median": float(sd.hill.median()),
                   "hill_range": [float(sd.hill.quantile(0.1)), float(sd.hill.quantile(0.9))],
                   "kurtosis_median": float(sd["kurt"].median()), "beyond_4sd_per_10y": float(sd.beyond_4sd.mean()),
                   "normal_expects_beyond_4sd_per_10y": float(2520 * 2 * stats.norm.sf(4)),
                   "cascades_per_10y": float(sd.cascades.mean()),
                   "share_7pct_falls_with_loaded_pile": float(sd.big_falls_after_calm_load.sum() / max(sd.big_falls.sum(), 1))}
    (out / "desk_tools.json").write_text(json.dumps(res, indent=2, default=str))
    show = {k: res[k] for k in ("kelly", "scorecard_rule", "scorecard_lucky", "quantum", "game", "greeks_atm_today")}
    print(json.dumps(show, indent=1, default=str))
    for nm in ("panel_like_for_like", "panel_today"):
        print(nm)
        for row in res[nm]["rows"]:
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})


if __name__ == "__main__":
    main()
