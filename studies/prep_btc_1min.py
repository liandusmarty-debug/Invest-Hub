"""1-minute BTC/USD close and volume from 2019, for the log-normal and fragility studies.

Usage: python3 -I prep_btc_1min.py <historical_csv_gz> <updates_csv> <out_dir>
Writes btc_1min_2019.npz with t (int64 seconds, regular 1-minute grid), c (close, ffilled),
v (BTC volume, 0 where the minute had no trades).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

START = int(pd.Timestamp("2019-01-01", tz="UTC").timestamp())


def load(path):
    df = pd.read_csv(path, usecols=["timestamp", "close", "volume"],
                     dtype={"timestamp": "int64", "close": "float64", "volume": "float64"})
    return df[df.timestamp >= START]


def main():
    hist, upd, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    df = pd.concat([load(hist), load(upd)], ignore_index=True)
    df = df.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
    df = df[(df.close > 0) & np.isfinite(df.close)]
    s = df.set_index(pd.to_datetime(df.timestamp, unit="s", utc=True))
    s = s[~s.index.duplicated(keep="last")]
    full = pd.date_range(s.index[0], s.index[-1], freq="1min")
    c = s["close"].reindex(full).ffill()
    v = s["volume"].reindex(full).fillna(0.0)
    t = ((full - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).astype("int64")
    t = np.asarray(t)
    np.savez_compressed(out / "btc_1min_2019.npz", t=t, c=c.values.astype("float64"), v=v.values.astype("float32"))
    print("minutes", len(full), full[0], "->", full[-1], "missing filled:", int(s["close"].reindex(full).isna().sum()))


if __name__ == "__main__":
    main()
