"""One refresh: read the study outputs in results/, build the criticality cards, regime tags and gate
verdicts, and write results/investhub_state.json plus dashboard/data.js for the InvestHub page.

Run the studies first (see README: `make studies`), then `python3 -m investhub refresh`.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import __version__, aftershock, card, data, gates, regime

R = data.RESULTS
DASH = data.ROOT / "dashboard"


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not math.isfinite(float(o)) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp,)):
        return str(o)
    return o


def _load(name):
    f = R / name
    return json.loads(f.read_text()) if f.exists() else None


def refresh(write=True):
    p = data.btc_daily()
    weekly = pd.read_csv(R / "btc_lppls_weekly.csv", index_col=0, parse_dates=True)
    af = _load("aftershock_gate.json")
    fr = _load("fragility.json")
    vol = _load("volatility.json")
    desk = _load("desk_tools.json")
    ln = _load("lognormal.json")
    spx = _load("spx_monthly.json")

    # ---- gates
    lp_gate = gates.lppls_gate(weekly, p)
    g_list = [lp_gate, af["gate"], af["gate_proposed_amendment"], vol["forecaster_gate"], vol["floor_gate"],
              gates.runup_jse_gate(), gates.fragility_gate()]
    known = weekly[weekly.index <= p.index[-1] - pd.Timedelta(days=120)]
    retire = gates.retirement_check(known.ci_pos >= 0.2, known.fwd_dd_120 <= -0.2,
                                    lp_gate["evidence"]["held_out"]["base_rate"])
    gate_status = {"LPPLS": lp_gate["status"], "aftershock clock": af["gate"]["status"]}

    # ---- aftershock clock: last shock, activity now
    ev = pd.read_csv(R / "aftershock_events.csv", index_col=0, parse_dates=True)
    last_shock = ev.index[-1]
    now = pd.Timestamp("2026-12-10 11:35:00", tz="UTC")
    mins_since = (now - last_shock).total_seconds() / 60
    table = af["empirical_clock"]["table"]
    act_now = float(np.interp(math.log(mins_since), [math.log(m) for m, _ in table], [a for _, a in table])) \
        if mins_since <= table[-1][0] else 1.0

    # ---- cards
    extra = {"aftershock_n": {"value": fr["now"]["n"], "pct": fr["now"]["n_pct_vs_history"],
                              "multiplier": fr["now"]["multiplier"],
                              "label": "the pile is still avalanching" if fr["now"]["n"] >= 0.8 else "normal excitability"},
             "aftershock_clock": {"activity": act_now, "minutes_since": mins_since, "last_shock": str(last_shock),
                                  "label": "fresh shock: wait on the clock" if act_now > 1.5 else "no fresh shock"}}
    btc_card = card.build_card(p, "Bitcoin (BTC/USD, Bitstamp)", 365, extra=extra, gate_status=gate_status)
    spx_p = data.spx_monthly()
    spx_card = card.build_card(spx_p, "S&P 500 (monthly averages, Shiller)", 12,
                               lppls_dts=np.arange(24, 121, 4).astype(np.int64), relerr_tol=0.15,
                               superexp_windows=(36,), gate_status=gate_status)

    # ---- regime tags for BTC
    shocks = ev.copy()
    shocks.index = shocks.index.tz_localize("UTC") if shocks.index.tz is None else shocks.index
    tags = regime.daily_tags(p, weekly, shocks)
    tags.to_csv(R / "btc_regimes.csv")
    fwd = np.log(p).diff().shift(-1)
    t15 = tags[tags.index >= "2015-01-01"].copy()
    t15["next_day_abs"] = fwd.abs().reindex(t15.index)
    reg_summary = (t15.groupby("regime").agg(days=("regime", "size"), next_day_abs_move=("next_day_abs", "mean"))
                   .sort_values("days", ascending=False))
    reg_summary["share"] = reg_summary.days / reg_summary.days.sum()

    # ---- headline numbers for the page
    vix = data.vix_daily()
    state = {
        "version": __version__, "built": "2026-12-11", "data_to": "2026-12-10 11:35 UTC",
        "cards": {"btc": btc_card, "spx": spx_card},
        "card_markdown": {"btc": card.card_markdown(btc_card), "spx": card.card_markdown(spx_card)},
        "stat_lines": {"btc": card.stat_lines(btc_card), "spx": card.stat_lines(spx_card)},
        "gates": g_list, "retirement_lppls": retire,
        "clock": {"omori": af["pooled"], "table": table, "activity_by_year": af["activity_by_year"],
                  "minutes_until": af["empirical_clock"]["minutes_until_activity"],
                  "events": af["events"], "kinds": af["kinds"], "last_shock": str(last_shock),
                  "decay_by_n_tercile": af.get("decay_by_n_tercile")},
        "volatility": {"forecast_next_day": vol["forecaster"]["latest"], "models": vol["forecaster"]["models"],
                       "floor": vol["floor_backtest_vol7"], "long_run_median": vol["long_run_median_daily_vol_since_2015"],
                       "har": vol["har_model"]},
        "desk": desk, "fragility_now": fr["now"], "lognormal": {"kurtosis_raw": ln["raw_daily_returns"]["excess_kurtosis"],
                                                                 "kurtosis_scaled": ln["returns_over_realized_vol"]["excess_kurtosis"]},
        "spx": {"ci_latest": spx["last_rows"], "cape": spx["cape_latest"]},
        "vix": {"date": str(vix.index[-1].date()), "close": float(vix.iloc[-1]), "prev": float(vix.iloc[-2])},
        "regimes": {"summary": reg_summary.reset_index().to_dict(orient="records"),
                    "latest": {"date": str(tags.index[-1].date()), "regime": tags.regime.iloc[-1]}},
        "btc_series": {"dates": [str(d.date()) for d in p.index[p.index >= "2015-01-01"]][::7],
                       "close": [round(float(x), 2) for x in p[p.index >= "2015-01-01"].values][::7]},
        "lppls_weekly": {"dates": [str(d.date()) for d in weekly.index], "ci_pos": weekly.ci_pos.round(3).tolist(),
                         "ci_neg": weekly.ci_neg.round(3).tolist()},
    }
    state = _clean(state)
    if write:
        (R / "investhub_state.json").write_text(json.dumps(state, indent=1))
        (R / "cards.md").write_text(state["card_markdown"]["btc"] + "\n\n---\n\n" + state["card_markdown"]["spx"] + "\n")
        DASH.mkdir(exist_ok=True)
        (DASH / "data.js").write_text("window.INVESTHUB=" + json.dumps(state, separators=(",", ":")) + ";\n")
    return state
