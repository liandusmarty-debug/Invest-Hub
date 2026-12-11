"""Little Big Short simulation engine (plan section 7: "Realistic black swans" and "Sandpile engine").

The market runs on the maths in this plan, not on scripted events:
  * returns are normal shocks times a log-normal, persistent volatility (section 2.5)
  * rare outside shocks have power-law sizes (alpha about 3, the cubic law, section 2.2)
  * after each shock, volatility decays like Omori's law (section 6.5)
  * leverage builds while the market is calm (the volatility paradox, section 6.7) and sits as a
    pile of forced sellers below the price; a fall can trip them and cascade by 1/(1 - n) (section 4.2)
  * foreshadowing: a SKEW-like gauge rises with the load, so attentive players see the pile growing.
Defaults are tuned so that, over 10-year runs, the tail exponent is about 3.4, days beyond four
sigma are about 60 times what a normal curve allows, and the volatility paradox matches real BTC on
the same weekly metric (calm weeks: about half see a move beyond 2x what volatility implied; wild
weeks: about 4%; BTC 2015-2026: 51% and 5%). Check any new settings with paradox_check.
Each step is one trading day. The engine is deterministic for a given seed, so a "WASTED" screen
can replay the odds the player ignored.
"""
import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Params:
    sigma_bar: float = 0.012        # median daily volatility (a stock index; use 0.035 for BTC)
    s_log: float = 0.40             # spread of log volatility
    phi: float = 0.96               # daily persistence of log volatility
    shock_rate: float = 1 / 300     # outside shocks per day
    shock_alpha: float = 3.0        # power-law tail of shock sizes
    shock_min: float = 0.03         # smallest outside shock (3% move)
    omori_p: float = 0.94           # aftershock decay exponent (measured on BTC)
    omori_c: float = 1.0            # days before the power-law fade takes hold
    omori_k: float = 1.5            # extra volatility multiple right after a shock
    load_build: float = 0.01        # leverage added per calm day
    load_decay: float = 0.01        # leverage shed per wild day
    n_max: float = 0.97             # branching number when the pile is fully loaded
    stop_depth: float = 2.0         # a fall of this many daily vols reaches the stops
    shed: float = 0.25              # share of the load left after a cascade
    drift: float = 0.0002           # daily drift


@dataclass
class State:
    price: float = 100.0
    log_vol: float = 0.0
    load: float = 0.3               # 0..1, how crowded the forced sellers are
    shocks: list = field(default_factory=list)   # days of past shocks
    day: int = 0


class Market:
    def __init__(self, params=None, seed=0):
        self.p = params or Params()
        self.rng = np.random.default_rng(seed)
        self.s = State(log_vol=math.log(self.p.sigma_bar))
        self.log = []

    # -- pieces -------------------------------------------------------------------------------
    def branching(self):
        return self.p.n_max * self.s.load

    def aftershock_boost(self):
        p = self.p
        return 1.0 + sum(p.omori_k * (p.omori_c / (self.s.day - d + p.omori_c)) ** p.omori_p for d in self.s.shocks[-20:])

    def skew_gauge(self):
        """A SKEW-like reading: 100 = log-normal tails; rises with the pile's load."""
        return 100 + 60 * self.s.load ** 1.5

    def power_law_shock(self):
        u = self.rng.random()
        size = self.p.shock_min * u ** (-1.0 / self.p.shock_alpha)
        return -min(size, 0.6) if self.rng.random() < 0.75 else min(size, 0.6) * 0.7

    # -- one day ------------------------------------------------------------------------------
    def step(self):
        p, s, rng = self.p, self.s, self.rng
        mu = math.log(p.sigma_bar)
        s.log_vol = mu + p.phi * (s.log_vol - mu) + p.s_log * math.sqrt(1 - p.phi ** 2) * rng.standard_normal()
        vol = math.exp(s.log_vol) * self.aftershock_boost()
        r = p.drift + vol * rng.standard_normal()
        event = None
        if rng.random() < p.shock_rate:
            j = self.power_law_shock()
            r += j
            s.shocks.append(s.day)
            event = {"type": "outside shock", "size": j}
        cascade = 0.0
        if r < -p.stop_depth * vol:              # a fall deep enough to reach the stops
            n = self.branching()
            cascade = r * (1.0 / (1.0 - n) - 1.0)
            cascade = max(cascade, -0.5)
            if cascade < -0.01:
                event = {"type": "forced-seller cascade", "push": r, "extra": cascade, "n": n}
                s.shocks.append(s.day)
            s.load *= p.shed                      # the pile sheds its load
        r_total = r + cascade
        calm = vol < p.sigma_bar
        s.load = min(1.0, s.load + p.load_build) if calm else max(0.0, s.load - p.load_decay)
        s.price *= math.exp(r_total)
        s.day += 1
        rec = {"day": s.day, "price": s.price, "ret": r_total, "vol": vol, "load": s.load,
               "n": self.branching(), "skew": self.skew_gauge(), "event": event}
        self.log.append(rec)
        return rec

    def run(self, days):
        for _ in range(days):
            self.step()
        return self.log

    def odds_ignored(self, day, horizon=20, threshold=-0.15, n_paths=400):
        """For the WASTED screen: from the state at `day`, how often did a 15% fall within 20 days
        happen across fresh simulations? (What the gauges were saying, quantified.)"""
        rec = self.log[day - 1]
        hits = 0
        for k in range(n_paths):
            m = Market(self.p, seed=10_000 + k)
            m.s.load, m.s.log_vol, m.s.day = rec["load"], math.log(max(rec["vol"], 1e-6)), 0
            pr = 1.0
            lo = 1.0
            for _ in range(horizon):
                pr *= math.exp(m.step()["ret"])
                lo = min(lo, pr)
            hits += lo - 1 <= threshold
        return hits / n_paths


def paradox_check(params=None, seeds=20, days=2520):
    """Validate a parameter set: tail exponent, the volatility paradox on 5-day windows, and the
    share of 7%+ falls that came out of a loaded pile (load >= 0.6 the day before)."""
    from .tails import hill_alpha
    calm, wild, hills, big, loaded = [], [], [], 0, 0
    for seed in range(seeds):
        m = Market(params, seed=seed)
        log = m.run(days)
        r = np.array([d["ret"] for d in log])
        hills.append(hill_alpha(np.abs(r), int(0.05 * len(r))))
        tv = np.array([r[i - 5:i].std() if i >= 5 else np.nan for i in range(len(r))])
        q = np.nanquantile(tv, [0.2, 0.8])
        for i in range(10, len(r) - 5, 5):
            dmg = np.abs(np.cumsum(r[i:i + 5])).max() / (tv[i] * np.sqrt(5))
            if tv[i] <= q[0]:
                calm.append(dmg > 2)
            elif tv[i] >= q[1]:
                wild.append(dmg > 2)
        for i in np.where(r <= -0.07)[0]:
            big += 1
            loaded += int(i > 0 and log[i - 1]["load"] >= 0.6)
    return {"hill_median": float(np.median(hills)), "calm_week_surprise": float(np.mean(calm)),
            "wild_week_surprise": float(np.mean(wild)), "falls_7pct_per_10y": big / seeds * 2520 / days,
            "share_from_loaded_pile": loaded / max(big, 1)}
