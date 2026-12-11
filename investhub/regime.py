"""Regime tags (plan section 7: BTC detector V8.8/V8.9 and no-gap candles).

The determinism framework says edges are regime-conditional. These tags give each day, and each
trade timestamp, a measured regime so hit rates can be compared by regime. Every tag uses only
information available at the time.

Daily tags (booleans) and a primary label, in priority order:
  post_shock   a shock (detected on 1-minute data) in the previous 24 hours
  bubble_up    LPPLS up-confidence >= 0.2 at the latest weekly reading
  bubble_down  LPPLS down-confidence >= 0.1
  wild         trailing 7-day volatility in the top fifth of its history so far
  calm         ... in the bottom fifth
  normal       none of the above
"""
import numpy as np
import pandas as pd

from .aftershock import AftershockClock

ORDER = ["post_shock", "bubble_up", "bubble_down", "wild", "calm"]


def daily_tags(prices, lppls_weekly=None, shocks=None, vol_window=7, min_hist=180):
    p = prices.dropna().astype(float)
    lr = np.log(p).diff()
    vol = lr.rolling(vol_window).std()
    pct = pd.Series(np.nan, index=p.index)
    v = vol.values
    for i in range(min_hist, len(v)):
        h = v[:i + 1]
        h = h[np.isfinite(h)]
        pct.iloc[i] = (h <= v[i]).mean()
    # a tag for day D must be known at the start of D: use vol up to D-1
    pct = pct.shift(1)
    df = pd.DataFrame({"vol7": vol.shift(1), "vol_pct": pct}, index=p.index)
    df["calm"] = df.vol_pct <= 0.2
    df["wild"] = df.vol_pct >= 0.8
    if lppls_weekly is not None:
        w = lppls_weekly[["ci_pos", "ci_neg"]].copy()
        w.index = pd.to_datetime(w.index)
        # a weekly reading dated D uses the close of D, so it is usable from D+1
        w.index = w.index + pd.Timedelta(days=1)
        w = w.reindex(df.index.union(w.index)).ffill().reindex(df.index)
        df["ci_pos"], df["ci_neg"] = w.ci_pos, w.ci_neg
        df["bubble_up"] = df.ci_pos >= 0.2
        df["bubble_down"] = df.ci_neg >= 0.1
    else:
        df["bubble_up"] = df["bubble_down"] = False
    df["post_shock"] = False
    if shocks is not None and len(shocks):
        st = pd.DatetimeIndex(shocks.index).tz_convert(None) if shocks.index.tz is not None else pd.DatetimeIndex(shocks.index)
        for d in df.index:
            df.loc[d, "post_shock"] = bool(((st < d) & (st >= d - pd.Timedelta(hours=24))).any())
    df["regime"] = "normal"
    for tag in reversed(ORDER):
        df.loc[df[tag].fillna(False).astype(bool), "regime"] = tag
    return df


def tag_trades(trades, day_tags, shocks=None, clock: AftershockClock = None, time_col="time_utc"):
    """Attach regime tags to trades. `trades` needs a UTC timestamp column. With shocks and a clock,
    each trade also gets minutes since the last shock and the clock's expected activity then."""
    t = trades.copy()
    ts = pd.to_datetime(t[time_col], utc=True)
    day = ts.dt.tz_convert(None).dt.normalize()
    tags = day_tags.reindex(day.values)
    for c in ["regime", "vol_pct", "ci_pos", "ci_neg"]:
        if c in tags:
            t[c] = tags[c].values
    if shocks is not None and clock is not None and len(shocks):
        st = pd.DatetimeIndex(shocks.index)
        st = st.tz_localize("UTC") if st.tz is None else st
        pos = st.searchsorted(ts, side="right") - 1
        mins = np.where(pos >= 0, (ts.values - st.values[np.maximum(pos, 0)]) / np.timedelta64(1, "m"), np.nan)
        t["minutes_since_shock"] = mins
        t["aftershock_activity"] = [clock.activity_after(m) if np.isfinite(m) and m < 2880 else 1.0 for m in mins]
    return t


def hit_rate_by_regime(tagged, win_col="win"):
    """The first task in plan section 7: compare hit rates by regime."""
    g = tagged.groupby("regime")[win_col]
    return pd.DataFrame({"trades": g.size(), "hit_rate": g.mean()}).sort_values("trades", ascending=False)
