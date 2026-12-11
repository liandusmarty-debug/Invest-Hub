"""Loaders. Every gauge reads plain pandas Series; these functions turn our sources into them.

Sources wired in:
  Bitstamp BTC/USD 1-minute files (github.com/ff137/bitstamp-btcusd-minute-data), via
  studies/prep_btc.py and studies/prep_btc_1min.py
  datahub S&P 500 monthly (Shiller) and Cboe VIX daily
  Any daily price CSV or pasted table: Yahoo Finance, Bloomberg exports, Sharenet/JSE downloads
"""
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"


def btc_daily(path=None, complete_days_only=False):
    """Daily BTC close (last trade of each UTC day). The last row may be a partial day."""
    p = pd.read_csv(path or DATA / "btc_daily.csv", index_col=0, parse_dates=True)["close"].astype(float)
    if complete_days_only:
        p = p.iloc[:-1]
    return p.rename("BTC")


def btc_minutes(path=None, since=None):
    """1-minute BTC closes (and volume when present) as a DataFrame on a regular UTC grid."""
    z = np.load(path or DATA / "btc_1min_2019.npz")
    idx = pd.to_datetime(z["t"], unit="s", utc=True)
    df = pd.DataFrame({"close": z["c"]}, index=idx)
    if "v" in z:
        df["volume"] = z["v"].astype(float)
    df = df[~df.index.duplicated(keep="last")]
    if since is not None:
        df = df[df.index >= pd.Timestamp(since, tz="UTC")]
    return df


def spx_monthly(path=None):
    df = pd.read_csv(path or DATA / "spx_monthly.csv", parse_dates=["Date"]).set_index("Date")
    return df["SP500"].astype(float).dropna().rename("S&P 500")


def vix_daily(path=None):
    df = pd.read_csv(path or DATA / "vix_daily.csv", parse_dates=["DATE"]).set_index("DATE")
    return df["CLOSE"].astype(float).dropna().rename("VIX")


_MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def _num(s):
    if s is None:
        return np.nan
    s = str(s).strip().replace('"', "").replace(" ", "").replace(" ", "")
    if not s or s in ("-", "null", "nan", "NaN"):
        return np.nan
    mult = 1.0
    if s[-1].upper() in "KMB" and s[:-1].replace(".", "").replace(",", "").isdigit():
        mult = {"K": 1e3, "M": 1e6, "B": 1e9}[s[-1].upper()]
        s = s[:-1]
    try:
        return float(s.replace(",", "")) * mult
    except ValueError:
        return np.nan


def _date(s, day_first):
    s = str(s).strip().replace('"', "")
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return pd.Timestamp(int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"^([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})", s)
    if m and m[1].lower() in _MON:
        return pd.Timestamp(int(m[3]), _MON[m[1].lower()], int(m[2]))
    m = re.match(r"^(\d{1,2})[\s-]([A-Za-z]{3})[a-z]*[\s,-]+(\d{4})", s)
    if m and m[2].lower() in _MON:
        return pd.Timestamp(int(m[3]), _MON[m[2].lower()], int(m[1]))
    m = re.match(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", s)
    if m:
        a, b, y = int(m[1]), int(m[2]), int(m[3])
        y = y + (2000 if y < 50 else 1900) if y < 100 else y
        d, mo = (a, b) if day_first else (b, a)
        return pd.Timestamp(y, mo, d)
    return pd.NaT


def read_prices(src, name=None):
    """Read a daily price table from a path or pasted text: Yahoo Finance (copy the Historical
    Data table or download the CSV), Bloomberg or Sharenet exports, or any file with a Date
    column and a Close/Price/Last column. Returns a DataFrame with close and, where present,
    open/high/low/volume, sorted by date with duplicates dropped. Day-first dates (31/12/2025)
    are detected automatically."""
    text = Path(src).read_text() if (isinstance(src, (str, Path)) and "\n" not in str(src)
                                     and Path(src).exists()) else str(src)
    lines = [ln for ln in text.replace("\r", "").split("\n") if ln.strip()]
    sample = "\n".join(lines[:25])
    dl = "\t" if "\t" in sample else (";" if sample.count(";") > sample.count(",") else ",")
    hdr = None
    for i, ln in enumerate(lines[:40]):
        cells = [c.strip().lower() for c in ln.split(dl)]
        if any(re.search("date|time", c) for c in cells) and any(re.search("close|price|last", c) for c in cells):
            hdr = i
            break
    if hdr is None:
        raise ValueError("No header with a Date column and a Close/Price/Last column was found.")
    df = pd.read_csv(io.StringIO("\n".join(lines[hdr:])), sep=dl, dtype=str, engine="python")
    cols = {c: c.strip().lower() for c in df.columns}

    def find(pat, exclude=None):
        for c, lc in cols.items():
            if re.search(pat, lc) and (exclude is None or not re.search(exclude, lc)):
                return c
        return None

    cdate = find("date|time")
    cclose = find("close|price|last", "adj") or find("adj")
    raw_dates = df[cdate].astype(str)
    firsts = raw_dates.str.extract(r"^(\d{1,2})[/.-](\d{1,2})[/.-]")
    day_first = bool(len(firsts.dropna()) and (firsts[0].dropna().astype(int) > 12).any()
                     and not (firsts[1].dropna().astype(int) > 12).any())
    out = pd.DataFrame({"date": [_date(s, day_first) for s in raw_dates],
                        "close": [_num(x) for x in df[cclose]]})
    for key, pat, ex in (("open", "^open|open", None), ("high", "high", None), ("low", "low", None),
                         ("volume", "vol", None)):
        c = find(pat, ex)
        if c is not None:
            out[key] = [_num(x) for x in df[c]]
    out = out.dropna(subset=["date"])
    out = out[out.close > 0].sort_values("date").drop_duplicates("date", keep="last").set_index("date")
    if "volume" in out and (out.volume == 0).mean() < 0.5 and out.volume.notna().mean() > 0.8:
        out = out[out.volume != 0]          # Yahoo pads holidays with zero-volume rows
    if len(out) < 300:
        raise ValueError(f"Only {len(out)} usable daily prices; the gauges need at least 300, LPPLS 541.")
    out.attrs["name"] = name or "Your asset"
    return out


def realized_daily(minutes, bar="5min", min_bars=280):
    """Daily return R, realized variance rv (sum of squared 5-minute log returns) and sig = sqrt(rv),
    full UTC days only."""
    c5 = minutes["close"].resample(bar).last().dropna()
    r5 = np.log(c5).diff().dropna()
    day = r5.index.floor("D")
    rv = (r5 ** 2).groupby(day).sum()
    cnt = r5.groupby(day).count()
    R = r5.groupby(day).sum()
    keep = (cnt >= min_bars) & (rv > 0)
    out = pd.DataFrame({"R": R[keep], "rv": rv[keep]})
    out["sig"] = np.sqrt(out.rv)
    out.index = out.index.tz_convert(None)
    return out
