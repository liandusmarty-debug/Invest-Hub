"""The criticality card (plan sections 6.1, 6.2 and 7: terminal, Brokerage card, trading cards).

One card per asset: every gauge's reading, a plain label, and a risk-dial position. The dial is a
risk dial, not a direction signal (section 6.2), and gauges whose IFF gate has not passed are
shown as information only.
"""
import math

import numpy as np
import pandas as pd

from . import gauges, lppls, tails

DTS_DAILY = np.arange(60, 721, 20)


def build_card(prices, name, periods_per_year=365, lppls_dts=DTS_DAILY, extra=None,
               gate_status=None, relerr_tol=None, superexp_windows=(180, 365)):
    """Criticality card for a price Series. Daily data: periods_per_year 365 (crypto) or 252 (stocks).
    Monthly data (periods_per_year=12) skips the weekly-volatility gauges and should pass monthly
    LPPLS windows, relerr_tol=0.15 and superexp_windows=(36,)."""
    p = prices.dropna().astype(float)
    lr = np.log(p).diff().dropna()
    last = p.index[-1]
    three_y = lr.iloc[-3 * periods_per_year:]
    k = max(10, int(round(0.05 * len(three_y))))
    alpha = tails.hill_alpha(np.abs(three_y.values), k)
    alpha_left = tails.hill_alpha(-three_y.values, max(5, int(round(0.05 * (three_y < 0).sum()))))
    card = {"name": name, "as_of": str(last.date()), "price": float(p.iloc[-1]),
            "from_high_1y": float(p.iloc[-1] / p.iloc[-periods_per_year:].max() - 1),
            "gauges": {}}
    g = card["gauges"]
    g["tail_exponent"] = {"value": alpha, "falls": alpha_left,
                          "label": "fatter than a typical stock" if alpha < 3 else "near the cubic law" if alpha < 3.5 else "thinner than the cubic law",
                          "how": f"Hill, top 5% of absolute daily moves over 3 years ({k} days)"}
    ci = None
    if len(p) > lppls_dts.max() + 1:
        ci = lppls.lppls_confidence(p, [last], lppls_dts, relerr_tol=relerr_tol)
        row = ci.iloc[-1]
        up, dn = float(row.ci_pos), float(row.ci_neg)
        g["lppls_up"] = {"value": up, "tc_days": None if math.isnan(row.tc_days_pos_median) else float(row.tc_days_pos_median),
                         "label": "strong" if up >= 0.4 else "worth a look" if up >= 0.2 else "no sign" if up == 0 else "faint"}
        g["lppls_down"] = {"value": dn, "tc_days": None if math.isnan(row.tc_days_neg_median) else float(row.tc_days_neg_median),
                           "label": "possible capitulation" if dn >= 0.2 else "faint" if dn > 0 else "no sign"}
    for w in superexp_windows:
        if len(p) > w:
            s = gauges.superexp_score(p, w)
            g[f"superexp_{w}"] = {"value": s["t_stat"], "label": "curving up" if s["t_stat"] > 2 else "curving down" if s["t_stat"] < -2 else "straight"}
    try:
        sd = gauges.slowing_down(p)
        g["slowing_down"] = {"ar1_trend": sd["kendall_tau_ar1"], "var_trend": sd["kendall_tau_var"],
                             "label": "both rising: closer to a tipping point" if sd["kendall_tau_ar1"] > 0 and sd["kendall_tau_var"] > 0 else "not both rising"}
    except Exception:  # noqa: BLE001
        pass
    ru = gauges.runup_flag(p, days_2y=2 * periods_per_year, days_6m=periods_per_year // 2)
    if ru:
        hits = int(ru["flag_100pct"]) + int(ru["flag_accelerating"]) + int(ru["flag_vol_rising"])
        g["runup"] = {"value": hits, "two_year_return": ru["two_year_return"],
                      "label": f"{hits} of 3 danger signs" + (" (high crash risk, not a timing signal)" if hits == 3 else "")}
    if periods_per_year >= 250:
        cs = gauges.calm_market_surprise(p)
        g["calm_surprise"] = {"value": cs["vol_percentile"], "quintile": cs["quintile"], "vol_daily": cs["vol_daily"],
                              "label": cs["label"]}
        vol_hist = lr.rolling(30).std().dropna()
        g["vol_floor"] = {"value": float(vol_hist.median()), "now": float(lr.iloc[-30:].std()),
                          "binding": bool(lr.iloc[-30:].std() < vol_hist.median()),
                          "label": "size as if volatility were at least its long-run median"}
    if extra:
        g.update(extra)
    card["dial"] = risk_dial(g)
    card["gate_status"] = gate_status or {}
    return card


def risk_dial(g):
    """Section 6.2 mapped to one reading. Order: aftershock, up-bubble, down-bubble, calm, normal."""
    n = g.get("aftershock_n", {}).get("value")
    if g.get("aftershock_clock", {}).get("activity", 1.0) > 1.5 or (n is not None and n >= 0.8 and g.get("calm_surprise", {}).get("quintile") == 5):
        return {"position": "aftershock", "action": "Wait on the aftershock clock after each shock (it does not need stretching for high n: tested). Plain crash odds are high, and volatility already prices most of it; size off the volatility forecast."}
    up = g.get("lppls_up", {}).get("value", 0)
    se = max([v.get("value", 0) for k, v in g.items() if k.startswith("superexp_")] or [0])
    if up >= 0.2 and se > 2:
        return {"position": "up-bubble", "action": "Shrink size and tighten stops; consider cheap convexity. Never short on this alone."}
    if g.get("lppls_down", {}).get("value", 0) >= 0.2:
        return {"position": "down-bubble", "action": "Stop adding to shorts; small defined-risk rebound entries only; wait for the clock."}
    if g.get("calm_surprise", {}).get("quintile") == 1:
        return {"position": "calm", "action": "Floor the volatility: calm weeks hide the biggest surprises."}
    return {"position": "normal", "action": "Normal strategies at normal size, with the volatility floor."}


def stat_lines(card):
    """Two stat lines for the trading-card template (plan section 7)."""
    g = card["gauges"]
    a = g["tail_exponent"]["value"]
    up = g.get("lppls_up", {}).get("value")
    dn = g.get("lppls_down", {}).get("value")
    crit = "n/a" if up is None else f"up {up:.2f} / down {dn:.2f}"
    return [f"Tail exponent {a:.1f} ({g['tail_exponent']['label']})", f"Criticality {crit} · dial: {card['dial']['position']}"]


def card_markdown(card):
    g = card["gauges"]
    rows = [f"### {card['name']} · criticality card · {card['as_of']}", "",
            f"Price {card['price']:,.2f} · {card['from_high_1y']:+.0%} from the one-year high", "",
            f"**Dial: {card['dial']['position']}.** {card['dial']['action']}", "", "| Gauge | Reading | Means |", "|---|---|---|"]
    fmt = {"tail_exponent": ("Tail exponent", lambda x: f"{x['value']:.2f} (falls {x['falls']:.2f})"),
           "lppls_up": ("LPPLS up-confidence", lambda x: f"{x['value']:.2f}"),
           "lppls_down": ("LPPLS down-confidence", lambda x: f"{x['value']:.2f}" + (f", t_c ~{x['tc_days']:.0f} days" if x.get("tc_days") else "")),
           "superexp_180": ("Super-exponential, 180 days", lambda x: f"t = {x['value']:+.1f}"),
           "superexp_365": ("Super-exponential, 365 days", lambda x: f"t = {x['value']:+.1f}"),
           "slowing_down": ("Critical slowing down", lambda x: f"AR(1) trend {x['ar1_trend']:+.2f}, variance trend {x['var_trend']:+.2f}"),
           "runup": ("Run-up check", lambda x: f"{x['value']} of 3 (two-year {x['two_year_return']:+.0%})"),
           "calm_surprise": ("Calm-market surprise", lambda x: f"volatility in the {round(x['value'] * 100)}th percentile"),
           "vol_floor": ("Volatility floor", lambda x: f"floor {x['value']:.2%}/day, now {x['now']:.2%}/day"),
           "aftershock_n": ("Aftershock intensity n", lambda x: f"{x['value']:.2f}"),
           "aftershock_clock": ("Aftershock clock", lambda x: f"{x['activity']:.1f}x normal activity, {x['minutes_since']:.0f} min after the last shock")}
    for k in g:
        if k.startswith("superexp_") and k not in fmt:
            fmt[k] = (f"Super-exponential, {k.split('_')[1]} periods", lambda x: f"t = {x['value']:+.1f}")
    for k, (lab, f) in fmt.items():
        if k in g:
            rows.append(f"| {lab} | {f(g[k])} | {g[k].get('label', '')} |")
    gs = card.get("gate_status") or {}
    if gs:
        rows += ["", "Gates: " + "; ".join(f"{k} {v}" for k, v in gs.items()) + "."]
    rows += ["", "A risk dial, not a direction signal. Not financial advice."]
    return "\n".join(rows)
