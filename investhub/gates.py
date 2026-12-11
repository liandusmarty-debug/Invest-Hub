"""The IFF gates (plan section 6.6), as code. Nothing goes live in the terminal, Simmer Mode or the
JSE screen unless its gate returns PASS. Each gate returns a dict: gate, status (PASS, FAIL,
BLOCKED, INCOMPLETE or SUPERSEDED), rule, evidence.

Sign-offs: a gate that was changed after seeing data needs the owner's sign-off before it counts.
They are recorded in SIGN_OFFS below.
"""
import numpy as np
import pandas as pd

from . import gauges


SIGN_OFFS = {
    # The measured-activity test replaces the Omori-exponent test for the aftershock clock.
    "aftershock_activity": {"by": "Melusi", "date": "2026-12-11",
                            "note": "replaces the Omori-exponent test (plan v2, section 6.6)"},
}


def _g(name, status, rule, evidence):
    return {"gate": name, "status": status, "rule": rule, "evidence": evidence}


def lppls_gate(weekly, prices, split="2021-01-01", threshold=0.2, horizon=120, fall=-0.20, min_weeks=30,
               lift_needed=1.5):
    """Ship the LPPLS gauge into the live risk dial IFF weeks with up-confidence >= 0.2 are followed by
    a 20%+ fall within 120 days at least 1.5x as often as the base rate, on 30+ signal weeks, in
    held-out data. Every weekly reading already uses only past prices; the held-out period is
    everything from `split` on, and the threshold (0.2) was fixed in the plan before this test.
    Also reports the same numbers before the split and a rolling base rate known at the time."""
    w = weekly.copy()
    w.index = pd.to_datetime(w.index)
    if "fwd_dd_120" not in w or w.fwd_dd_120.isna().all():
        w["fwd_dd_120"] = [gauges.drawdown_after(prices, d, horizon) for d in w.index]
    known = w[w.index <= prices.index[-1] - pd.Timedelta(days=horizon)]
    out = {}
    for name, part in (("before_split", known[known.index < split]), ("held_out", known[known.index >= split])):
        base = float((part.fwd_dd_120 <= fall).mean())
        sig = part[part.ci_pos >= threshold]
        prec = float((sig.fwd_dd_120 <= fall).mean()) if len(sig) else float("nan")
        out[name] = {"weeks": int(len(part)), "base_rate": base, "signal_weeks": int(len(sig)),
                     "precision": prec, "lift": prec / base if base > 0 and len(sig) else float("nan")}
    # walk-forward base rate: what you'd have known at each signal week
    ho = known[known.index >= split]
    exp_base = []
    for d in ho[ho.ci_pos >= threshold].index:
        past = known[known.index <= d - pd.Timedelta(days=horizon)]
        exp_base.append(float((past.fwd_dd_120 <= fall).mean()))
    out["held_out"]["walk_forward_base_rate"] = float(np.mean(exp_base)) if exp_base else float("nan")
    h = out["held_out"]
    if h["signal_weeks"] < min_weeks:
        status = "INCOMPLETE"
    else:
        status = "PASS" if h["lift"] >= lift_needed else "FAIL"
    return _g("LPPLS gauge into the live risk dial", status,
              f"held-out weeks with up-confidence >= {threshold}: 20%+ fall within {horizon} days at >= "
              f"{lift_needed}x the base rate, on >= {min_weeks} signal weeks", out)


def omori_gate(stab_years, stab_kinds, lo=0.8, hi=1.1):
    """The original 10 Dec gate: replace Simmer Mode's fixed timers with the aftershock clock IFF the
    Omori exponent stays in [0.8, 1.1] fitted separately on 2023, 2024, 2025 and 2026, and separately
    on scheduled releases and unscheduled shocks. It failed, and on 11 Dec it was superseded by
    omori_activity_gate (see SIGN_OFFS). It still runs as a diagnostic: the raw result is kept in
    evidence["result"] and the status reads SUPERSEDED."""
    rows = {**{f"year {k}": v for k, v in stab_years.items()}, **{f"kind {k}": v for k, v in stab_kinds.items()}}
    missing = [k for k, v in rows.items() if v.get("p") is None]
    outside = [k for k, v in rows.items() if v.get("p") is not None and not lo <= v["p"] <= hi]
    if outside:
        status = "FAIL"
    elif missing:
        status = "INCOMPLETE"
    else:
        status = "PASS"
    superseded = "aftershock_activity" in SIGN_OFFS
    return _g("Omori exponent stable (original clock gate)", "SUPERSEDED" if superseded else status,
              f"Omori p in [{lo}, {hi}] for every year 2023-2026 and for scheduled and unscheduled shocks",
              {"result": status, "fits": rows, "outside_band": outside, "too_few_events": missing,
               "superseded_by": "Aftershock clock replaces fixed Simmer Mode timers" if superseded else None})


def omori_activity_gate(activity_by_group, pooled, tolerance=0.2):
    """Replace Simmer Mode's fixed timers with the aftershock clock IFF, in every year, mean activity
    after 30, 60, 90 and 240 minutes is within +/- tolerance of the pooled value. Simmer Mode uses
    the expected activity after a wait, not the exponent itself, and p and c trade off in the fit.
    Proposed 11 Dec after the exponent test failed; signed off the same day (SIGN_OFFS). Without
    the sign-off it reports PROPOSED instead of PASS."""
    worst = {}
    ok = True
    for g, row in activity_by_group.items():
        dev = {w: row[w] / pooled[w] - 1 for w in pooled}
        worst[g] = max(dev.values(), key=abs)
        ok &= all(abs(d) <= tolerance for d in dev.values())
    signed = SIGN_OFFS.get("aftershock_activity")
    status = ("PASS" if signed else "PROPOSED") if ok else "FAIL"
    return _g("Aftershock clock replaces fixed Simmer Mode timers", status,
              f"activity after 30/60/90/240 min within +/-{tolerance:.0%} of pooled, every year",
              {"largest_deviation_by_group": worst, "pooled": pooled, "by_group": activity_by_group,
               "signed_off": signed})


def runup_jse_gate(jse_prices=None, known_blowups=None):
    """Add the run-up check to the JSE screen IFF it flags at least two known JSE blow-ups before they
    happen, using only data available at the time. Needs daily JSE CSVs and a list of blow-ups."""
    if not jse_prices or not known_blowups:
        return _g("Run-up check on the JSE screen", "BLOCKED",
                  "flags >= 2 known JSE blow-ups in advance, point-in-time data only",
                  {"needs": "daily price CSVs for the JSE names and the list of blow-up dates to test",
                   "how": "pass {name: price Series} and [(name, peak_date)] to runup_jse_gate"})
    flagged = []
    for name, peak in known_blowups:
        p = jse_prices[name]
        before = p[p.index <= pd.Timestamp(peak) - pd.Timedelta(days=1)]
        r = gauges.runup_flag(before, days_2y=504, days_6m=126)
        hits = 0 if r is None else int(r["flag_100pct"]) + int(r["flag_accelerating"]) + int(r["flag_vol_rising"])
        flagged.append({"name": name, "peak": str(peak), "danger_signs": hits, "flagged": hits == 3})
    n = sum(f["flagged"] for f in flagged)
    return _g("Run-up check on the JSE screen", "PASS" if n >= 2 else "FAIL",
              "flags >= 2 known JSE blow-ups in advance", {"cases": flagged, "flagged": n})


def fragility_gate(positioning=None):
    """Add a fragility card to the risk dial IFF a positioning-based load measure predicts next-week
    moves beyond what volatility implies, out of sample, better than the calm-market rule alone."""
    if positioning is None:
        return _g("Fragility card in the risk dial", "BLOCKED",
                  "positioning-based load beats the calm-market rule out of sample",
                  {"needs": "open interest, funding, liquidation levels, options open interest by strike "
                            "(Deribit, exchanges) or margin debt and short interest for stocks",
                   "network": "these hosts are not on this workspace's allow-list; add them in settings or send CSVs"})
    raise NotImplementedError("wire the positioning test once a feed exists")


def forecaster_gate(evaluation, rival="trailing_30d_std"):
    """Proposed gate for the log-volatility forecaster: ship IFF it beats the trailing standard deviation
    out of sample on both QLIKE and log MSE."""
    m = evaluation["models"]
    ok = m["har_log"]["qlike"] < m[rival]["qlike"] and m["har_log"]["mse_log"] < m[rival]["mse_log"]
    return _g("Log-volatility forecaster scales signals", "PASS" if ok else "FAIL",
              f"beats {rival} out of sample on QLIKE and log MSE",
              {k: {"qlike": v["qlike"], "mse_log": v["mse_log"]} for k, v in m.items()})


def floor_gate(backtest):
    """Proposed gate for the volatility floor: keep it IFF it cuts calm-week 2x-target breaches."""
    a, b = backtest["no_floor"], backtest["floor"]
    ok = b["calm_breach_2x"] < a["calm_breach_2x"]
    return _g("Volatility floor in sizing", "PASS" if ok else "FAIL",
              "cuts the share of calm weeks whose P&L breaches 2x the risk target", {"no_floor": a, "floor": b})


def retirement_check(signal, outcome, base_rate, window=52, min_signals=8):
    """Retire any gauge whose rolling 52-week precision falls below its base rate. `signal` and
    `outcome` are aligned boolean weekly Series. Returns the latest rolling precision and the verdict."""
    s = pd.Series(signal).astype(bool)
    o = pd.Series(outcome).astype(bool)
    hits = (s & o).rolling(window).sum()
    sigs = s.rolling(window).sum()
    prec = hits / sigs.replace(0, np.nan)
    last = prec.dropna()
    n_last = int(sigs.iloc[-1]) if len(sigs.dropna()) else 0
    if last.empty or n_last < min_signals:
        return {"status": "TOO FEW SIGNALS", "signals_last_window": n_last, "min_signals": min_signals,
                "rolling_precision": float(last.iloc[-1]) if len(last) else None, "base_rate": base_rate}
    return {"status": "RETIRE" if last.iloc[-1] < base_rate else "KEEP", "signals_last_window": n_last,
            "rolling_precision": float(last.iloc[-1]), "base_rate": base_rate}
