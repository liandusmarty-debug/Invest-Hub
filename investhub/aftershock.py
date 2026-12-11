"""Aftershock clock for Simmer Mode (plan sections 6.5 and 7).

After a large shock, excess 1-minute activity fades like Omori's law:
    activity(t) = 1 + K / (t + c)^p        (t in minutes, activity relative to the prior day)
The clock answers: how much excess is left after waiting t minutes, and how long until activity
falls below a level you choose. There is no "all clear" minute: a power law has no time scale.
"""
import json
import math
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

HORIZON = 1440       # minutes followed after each shock
PRE = 1440           # baseline window before the shock
SHOCK_WIN = 15       # shock = 15-minute move
Z_MIN = 6.0          # at least 6x normal 15-minute noise
ABS_MIN = 0.015      # and at least 1.5%
SEP = 1440           # one shock per day-long cluster (the largest)

# FOMC decision days (statement at 14:00 US Eastern). Source: Federal Reserve calendars.
FOMC_DAYS = [
    "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13",
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09",
]


def _et(ts):
    return ts.tz_convert("America/New_York")


def classify_shock(ts_end):
    """Label a shock by its 15-minute window [ts_end - 15 min, ts_end]:
      'fomc'      the window overlaps 14:00 to 14:45 ET on an FOMC decision day
      'us_0830'   it overlaps 08:30 to 09:15 ET on a weekday: CPI, jobs, PPI, retail sales, claims
      'unscheduled' anything else.
    The 08:30 rule catches every US release at that time, not only CPI and jobs; the event list in
    the Simmer Mode spec can replace it when it is wired in (see classify_with_calendar)."""
    end = _et(pd.Timestamp(ts_end))
    start = end - pd.Timedelta(minutes=SHOCK_WIN)
    day = end.normalize()

    def overlaps(h, m, width=45):
        a = day + pd.Timedelta(hours=h, minutes=m)
        return start <= a + pd.Timedelta(minutes=width) and end >= a

    if end.strftime("%Y-%m-%d") in FOMC_DAYS and overlaps(14, 0):
        return "fomc"
    if end.weekday() < 5 and overlaps(8, 30):
        return "us_0830"
    return "unscheduled"


def classify_with_calendar(ts_end, calendar, before=15, after=45):
    """Use an explicit event list (DataFrame with columns time_utc, kind) instead of the clock rule."""
    t = pd.Timestamp(ts_end)
    hit = calendar[(calendar.time_utc >= t - pd.Timedelta(minutes=after))
                   & (calendar.time_utc <= t + pd.Timedelta(minutes=before))]
    return hit.kind.iloc[0] if len(hit) else "unscheduled"


def detect_shocks(close, z_min=Z_MIN, abs_min=ABS_MIN, sep=SEP):
    """Shocks in a 1-minute close Series (UTC index, regular grid). Returns a DataFrame indexed by the
    minute at the END of each shock's 15-minute window, with move and z (size vs pre-shock noise)."""
    s = close.asfreq("1min").ffill()
    lr = np.log(s).diff()
    sig1 = lr.rolling(PRE, min_periods=PRE // 2).std().shift(SHOCK_WIN)
    r15 = np.log(s / s.shift(SHOCK_WIN))
    zs = r15.abs() / (sig1 * np.sqrt(SHOCK_WIN))
    cand = zs[(zs >= z_min) & (r15.abs() >= abs_min)].dropna()
    events = []
    for ts in cand.sort_values(ascending=False).index:
        if all(abs((ts - e).total_seconds()) / 60 >= sep for e in events):
            events.append(ts)
    events = sorted(events)
    ev = pd.DataFrame({"move": [float(r15.loc[e]) for e in events], "z": [float(zs.loc[e]) for e in events]},
                      index=pd.DatetimeIndex(events, name="time_utc"))
    ev["kind"] = [classify_shock(e) for e in ev.index]
    return ev


def response_curves(close, events, horizon=HORIZON):
    """Per-event activity curves: |1-min return| over the next `horizon` minutes divided by the mean
    |1-min return| of the day before the shock window. Rows align with the events kept."""
    s = close.asfreq("1min").ffill()
    a = np.log(s).diff().abs().values
    idx = s.index
    curves, kept = [], []
    for ts in events.index:
        i0 = idx.get_loc(ts)
        if i0 - PRE - SHOCK_WIN < 0 or i0 + horizon >= len(a):
            continue
        base = np.nanmean(a[i0 - SHOCK_WIN - PRE:i0 - SHOCK_WIN])
        if not np.isfinite(base) or base <= 0:
            continue
        curves.append(a[i0 + 1:i0 + 1 + horizon] / base)
        kept.append(ts)
    return np.array(curves), events.loc[kept]


def _omori_log(tau, logK, c, p):
    return logK - p * np.log(tau + c)


@dataclass
class OmoriFit:
    p: float
    p_se: float
    c: float
    logK: float
    events: int
    fit_range: tuple = (2, 720)

    def excess(self, t):
        """Excess activity (multiple of normal, minus one) t minutes after the shock."""
        return np.exp(self.logK) / (np.asarray(t, float) + self.c) ** self.p

    def activity(self, t):
        return 1.0 + self.excess(t)


def fit_omori(curves, fit_range=(2, 720), n_bins=30):
    """Fit Omori's law to the mean excess curve, log-binned in time (as in the kit's study)."""
    curves = np.atleast_2d(curves)
    excess = np.nanmean(curves, axis=0) - 1.0
    H = excess.shape[0]
    edges = np.unique(np.round(np.logspace(0, np.log10(H), n_bins)).astype(int))
    bt, be = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        seg = excess[lo - 1:hi - 1]
        if len(seg) and np.nanmean(seg) > 0:
            bt.append(math.sqrt(lo * hi))
            be.append(np.nanmean(seg))
    bt, be = np.array(bt), np.array(be)
    m = (bt >= fit_range[0]) & (bt <= fit_range[1])
    if m.sum() < 5:
        raise ValueError("Too few positive bins to fit Omori's law")
    popt, pcov = curve_fit(_omori_log, bt[m], np.log(be[m]), p0=[np.log(be[m][0]) + 1, 2.0, 0.8],
                           bounds=([-10, 0.01, 0.05], [20, 60, 3.0]), maxfev=20000)
    logK, c, p = popt
    return OmoriFit(p=float(p), p_se=float(np.sqrt(np.diag(pcov))[2]), c=float(c), logK=float(logK),
                    events=int(len(curves)), fit_range=tuple(fit_range))


def bootstrap_p(curves, n_boot=300, seed=11, fit_range=(2, 720)):
    """Event-level bootstrap of the Omori exponent: resample whole events, refit."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        ii = rng.integers(0, len(curves), len(curves))
        try:
            out.append(fit_omori(curves[ii], fit_range).p)
        except (ValueError, RuntimeError):
            continue
    out = np.array(out)
    return {"p_median": float(np.median(out)), "p_ci90": [float(np.percentile(out, 5)), float(np.percentile(out, 95))],
            "n_boot": int(len(out))}


class AftershockClock:
    """The Simmer Mode clock. Given an Omori fit, answer:
      activity_after(minutes)     expected activity vs a normal day, e.g. 1.6x
      minutes_until(level)        wait needed for expected activity to fall to `level` (e.g. 1.5)
      stretch_for_n(n)            tested and NOT supported: kept for the record, do not use
    """

    def __init__(self, fit: OmoriFit):
        self.fit = fit

    def activity_after(self, minutes):
        return float(self.fit.activity(minutes))

    def minutes_until(self, level):
        """Solve 1 + K/(t+c)^p = level for t. level must be above 1 (activity never quite reaches 1)."""
        if level <= 1.0:
            return math.inf
        t = (math.exp(self.fit.logK) / (level - 1.0)) ** (1.0 / self.fit.p) - self.fit.c
        return max(0.0, float(t))

    def share_of_excess_left(self, minutes, ref=5.0):
        return float(self.fit.excess(minutes) / self.fit.excess(ref))

    @staticmethod
    def stretch_for_n(n, n_ref=0.6, cap=3.0):
        """Section 7 proposed stretching the sit-out when the Hawkes branching ratio n is high, by the
        cascade size 1/(1-n) relative to the median n_ref. TESTED AND NOT SUPPORTED (11 Dec 2026):
        on 243 BTC shocks in 2023-2026, shocks in the top third of n decayed no slower relative to
        their pre-shock baseline than those in the bottom third (activity after 60 minutes 2.13x vs
        2.18x; after 240 minutes 1.33x vs 1.46x). Kept for experiments; Simmer Mode does not use it."""
        n = min(max(n, 0.0), 0.995)
        return float(min(cap, max(1.0, (1 - n_ref) / (1 - n))))

    def table(self, waits=(15, 30, 60, 90, 120, 240)):
        return [{"wait_min": w, "activity": self.activity_after(w), "excess_left_vs_5min": self.share_of_excess_left(w)}
                for w in waits]

    def to_json(self):
        return json.dumps({"p": self.fit.p, "c": self.fit.c, "logK": self.fit.logK, "events": self.fit.events})


def activity_at(curves, waits=(30, 60, 90, 240), width=15):
    """Mean activity in the `width` minutes starting at each wait (the quantity Simmer Mode uses)."""
    mc = np.nanmean(np.atleast_2d(curves), axis=0)
    return {str(w): float(np.nanmean(mc[w - 1:w - 1 + width])) for w in waits}


class EmpiricalClock(AftershockClock):
    """The clock read straight off the measured mean activity curve (smoothed), for use while the
    Omori exponent fails its stability gate. The measured curve is used up to `trust` minutes (720):
    beyond that it starts to rise again with the daily trading cycle, which is not an aftershock, so
    the clock continues on the Omori fit's slope from the 720-minute level."""

    def __init__(self, curves, fit: OmoriFit, trust=720):
        super().__init__(fit)
        mc = pd.Series(np.nanmean(np.atleast_2d(curves), axis=0)).rolling(15, center=True, min_periods=1).mean()
        self.trust = trust
        self.minutes = np.arange(1, trust + 1, dtype=float)
        self.curve = mc.values[:trust]

    def activity_after(self, minutes):
        if minutes <= self.trust:
            return float(np.interp(minutes, self.minutes, self.curve))
        scale = (self.curve[-1] - 1.0) / max(float(self.fit.excess(self.trust)), 1e-9)
        return float(1.0 + scale * self.fit.excess(minutes))

    def minutes_until(self, level):
        if level <= 1.0:
            return math.inf
        above = np.where(self.curve > level)[0]
        if not len(above):
            return 0.0
        if above[-1] + 2 < self.trust:
            return float(above[-1] + 2)
        lo, hi = float(self.trust), 1e7
        for _ in range(100):
            mid = math.sqrt(lo * hi)
            lo, hi = (mid, hi) if self.activity_after(mid) > level else (lo, mid)
        return hi

    def table_for_js(self, points=(1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 480, 720, 1080, 1440)):
        return [[int(m), round(self.activity_after(m), 4)] for m in points]


def stability(curves, events, groups, min_events=15, fit_range=(2, 720)):
    """Omori exponent fitted separately for each group label (e.g. year, event kind)."""
    out = {}
    for g in sorted(set(groups)):
        m = np.array([x == g for x in groups])
        if m.sum() < min_events:
            out[str(g)] = {"events": int(m.sum()), "p": None, "note": f"fewer than {min_events} events"}
            continue
        try:
            f = fit_omori(curves[m], fit_range)
            bs = bootstrap_p(curves[m], n_boot=200, fit_range=fit_range)
            out[str(g)] = {"events": int(m.sum()), "p": f.p, "p_se": f.p_se, "c_minutes": f.c,
                           "p_ci90_bootstrap": bs["p_ci90"]}
        except (ValueError, RuntimeError) as e:
            out[str(g)] = {"events": int(m.sum()), "p": None, "note": str(e)}
    return out
