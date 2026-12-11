"""Build clean BTC/USD series from the Bitstamp 1-minute files.

Usage: python3 -I prep_btc.py <historical_csv_gz> <updates_csv> <out_dir>

Writes:
  btc_daily.csv     date, close (last trade of each UTC day), from 2013-01-01
  btc_1min_2023.npz timestamps (int64 s) and closes (float64) from 2023-01-01
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def load(path):
    df = pd.read_csv(path, usecols=["timestamp", "close"],
                     dtype={"timestamp": "int64", "close": "float64"})
    return df


def main():
    hist, upd, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    df = pd.concat([load(hist), load(upd)], ignore_index=True)
    df = df.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
    df = df[(df.close > 0) & np.isfinite(df.close)]
    ts = pd.to_datetime(df.timestamp, unit="s", utc=True)
    s = pd.Series(df.close.values, index=ts)

    daily = s.resample("1D").last().dropna()
    daily = daily[daily.index >= "2013-01-01"]
    daily.index = daily.index.tz_convert(None).normalize()
    daily.rename("close").to_frame().rename_axis("date").to_csv(out / "btc_daily.csv")

    recent = df[df.timestamp >= int(pd.Timestamp("2023-01-01", tz="UTC").timestamp())]
    np.savez_compressed(out / "btc_1min_2023.npz",
                        t=recent.timestamp.values.astype("int64"),
                        c=recent.close.values.astype("float64"))
    print("daily rows", len(daily), daily.index[0].date(), "->", daily.index[-1].date(),
          "last close", round(float(daily.iloc[-1]), 2))
    print("1-min rows since 2023", len(recent))
    gaps = daily.index.to_series().diff().dt.days
    print("max gap between daily rows (days):", int(gaps.max()))


if __name__ == "__main__":
    main()
