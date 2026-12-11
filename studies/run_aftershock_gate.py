"""Aftershock clock by year and by event type: the Omori stability gate (plan item 2, gate 6.6).

Usage: python3 -I run_aftershock_gate.py <btc_1min_2023.npz> <out_dir>
Shocks as in run_omori.py (15-minute moves of 1.5%+ and 6x normal noise, largest per day),
classified as FOMC (14:00 ET on decision days), 08:30 ET US releases (CPI, jobs and others) or
unscheduled. Writes aftershock_gate.json and aftershock_events.csv.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investhub import aftershock as af  # noqa: E402
from investhub import gates  # noqa: E402


def main():
    src, out = sys.argv[1], Path(sys.argv[2])
    z = np.load(src)
    s = pd.Series(z["c"], index=pd.to_datetime(z["t"], unit="s", utc=True))
    s = s[~s.index.duplicated(keep="last")].asfreq("1min").ffill()
    ev = af.detect_shocks(s)
    curves, ev = af.response_curves(s, ev)
    fit = af.fit_omori(curves)
    clock = af.AftershockClock(fit)
    boot = af.bootstrap_p(curves, n_boot=400)
    years = [str(t.year) for t in ev.index]
    kinds = ["scheduled" if k != "unscheduled" else "unscheduled" for k in ev.kind]
    by_year = af.stability(curves, ev, years)
    by_kind = af.stability(curves, ev, kinds)
    by_kind_detail = af.stability(curves, ev, list(ev.kind), min_events=8)
    # shorter fit range for small groups: same answer?
    by_year_short = af.stability(curves, ev, years, fit_range=(2, 360))
    gate = gates.omori_gate(by_year, by_kind)
    pooled_act = af.activity_at(curves)
    yr_act = {y: af.activity_at(curves[np.array(years) == y]) for y in sorted(set(years))}
    gate_amended = gates.omori_activity_gate(yr_act, pooled_act)
    emp = af.EmpiricalClock(curves, fit)
    res = {"events": int(len(ev)), "from": str(ev.index[0]), "to": str(ev.index[-1]),
           "kinds": ev.kind.value_counts().to_dict(),
           "pooled": {"p": fit.p, "p_se": fit.p_se, "c_minutes": fit.c, "logK": fit.logK, "bootstrap": boot},
           "clock_table": clock.table(),
           "minutes_until_activity": {str(l): clock.minutes_until(l) for l in (3.0, 2.0, 1.5, 1.25)},
           "by_year": by_year, "by_year_fit_2_to_360": by_year_short, "by_kind": by_kind,
           "by_kind_detail": by_kind_detail, "gate": gate, "gate_proposed_amendment": gate_amended,
           "activity_by_year": yr_act, "activity_pooled": pooled_act,
           "empirical_clock": {"table": emp.table_for_js(),
                               "minutes_until_activity": {str(l): emp.minutes_until(l) for l in (3.0, 2.0, 1.5, 1.25)}},
           "stretch_examples": {str(n): af.AftershockClock.stretch_for_n(n) for n in (0.5, 0.6, 0.7, 0.8, 0.87, 0.9)}}
    # empirical activity after 30/60/90 min, by kind (no fit needed)
    emp = {}
    for k in sorted(set(kinds)):
        m = np.array([x == k for x in kinds])
        mc = np.nanmean(curves[m], axis=0)
        emp[k] = {str(w): float(np.nanmean(mc[w - 1:w + 14])) for w in (15, 30, 60, 90, 120, 240)}
    res["empirical_activity_by_kind"] = emp
    # does a high Hawkes n (prior 14 days) mean slower decay? (the proposed n-stretch)
    fpath = out / "fragility_daily.csv"
    if fpath.exists():
        fr = pd.read_csv(fpath, index_col=0, parse_dates=True)
        nn = fr.n.reindex(ev.index.tz_convert(None).normalize()).values
        ok = np.isfinite(nn)
        q = np.nanquantile(nn, [1 / 3, 2 / 3])
        res["decay_by_n_tercile"] = {"n_cuts": q.tolist(), **{
            name: {"events": int(m.sum()), **af.activity_at(curves[m])}
            for name, m in (("low_n", ok & (nn <= q[0])), ("mid_n", ok & (nn > q[0]) & (nn <= q[1])), ("high_n", ok & (nn > q[1])))}}
    ev.assign(year=years).to_csv(out / "aftershock_events.csv")
    (out / "aftershock_gate.json").write_text(json.dumps(res, indent=2, default=str))
    print(json.dumps({k: res[k] for k in ("events", "kinds", "pooled", "by_year", "by_kind", "by_kind_detail",
                                          "by_year_fit_2_to_360", "empirical_activity_by_kind")}, indent=1, default=str))
    print("AMENDED", gate_amended["status"], gate_amended["evidence"]["largest_deviation_by_group"])
    print("EMPIRICAL", res["empirical_clock"]["minutes_until_activity"])
    print("GATE", gate["status"], gate["evidence"]["outside_band"], gate["evidence"]["too_few_events"])


if __name__ == "__main__":
    main()
