"""Log-volatility forecaster and volatility floor (plan items 19 and the sizing rows of section 7).

Usage: python3 -I run_volatility.py <btc_1min_2019.npz> <btc_daily.csv> <out_dir>
1. HAR model in logs on daily 5-minute realized volatility: train 2019-2022, test 2023-2026, against
   yesterday's realized vol and the trailing 30-day standard deviation.
2. Volatility floor: weekly volatility-targeted sizing on BTC daily returns since 2015, with and without
   the floor at the long-run median, and how often next week's P&L breached 2x and 3x the target.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investhub import data, gates, volatility  # noqa: E402


def main():
    mins, daily, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    m = data.btc_minutes(mins)
    rd = data.realized_daily(m)
    ev, model, pred = volatility.evaluate_forecasts(rd, split="2023-01-01")
    p = data.btc_daily(daily, complete_days_only=True)
    r = np.log(p).diff().dropna()
    r = r[r.index >= "2015-01-01"]
    fb = volatility.floor_backtest(r, window=7, horizon=7, target=0.02)
    fb_30 = volatility.floor_backtest(r, window=30, horizon=7, target=0.02)
    res = {"forecaster": ev, "forecaster_gate": gates.forecaster_gate(ev),
           "floor_backtest_vol7": fb, "floor_backtest_vol30": fb_30,
           "floor_gate": gates.floor_gate(fb),
           "har_model": {"coef": model.coef.tolist(), "resid_sd": model.resid_sd},
           "long_run_median_daily_vol_since_2015": float(r.rolling(30).std().median())}
    pd.DataFrame({"sig_realized": rd.sig, "sig_forecast_next": pred}).to_csv(out / "btc_vol_forecast.csv")
    (out / "volatility.json").write_text(json.dumps(res, indent=2, default=str))
    print(json.dumps(res, indent=1, default=str)[:5000])


if __name__ == "__main__":
    main()
