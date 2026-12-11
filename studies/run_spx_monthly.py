"""Exploratory LPPLS check on the S&P 500 using Shiller's monthly data (monthly averages).

Usage: python3 -I run_spx_monthly.py <spx-monthly.csv> <out_dir>
Caveat: monthly averages smooth the path; this is a coarse look, not a trading signal.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import criticality as cr  # noqa: E402


def main():
    src, out = sys.argv[1], Path(sys.argv[2])
    df = pd.read_csv(src, parse_dates=["Date"]).set_index("Date")
    p = df["SP500"].astype(float).dropna()
    logp = np.log(p.values)
    dts = np.arange(24, 121, 4).astype(np.int64)
    flt = dict(cr.FILTER)
    rows_out = []
    for d in p.index[p.index >= "2015-01-01"]:
        end = p.index.get_loc(d)
        if end < dts.max():
            continue
        rows = cr._fits_for_end(logp, end, dts)
        rows = rows[np.isfinite(rows[:, 0])]
        # monthly data: keep Shu and Zhu's unscaled 15% error bar
        pos, neg = cr.qualify(rows, flt, relerr_tol=0.15)
        rows_out.append({"date": d, "close": float(p.iloc[end]), "ci_pos": float(pos.mean()),
                         "ci_neg": float(neg.mean()),
                         "tc_months_pos_median": float(np.median(rows[pos, 1] - rows[pos, 0])) if pos.any() else None})
    res = pd.DataFrame(rows_out).set_index("date")
    res.to_csv(out / "spx_monthly_lppls.csv")
    tail = res.iloc[-24:]
    cape = df["PE10"].dropna()
    summary = {
        "last_rows": {str(k.date()): v for k, v in tail.round(3).to_dict(orient="index").items()},
        "max_ci_pos_2026": float(res[res.index >= "2026-01-01"].ci_pos.max()),
        "cape_latest": {"date": str(cape.index[-1].date()), "value": float(cape.iloc[-1])},
        "cape_max_2026": float(cape[cape.index >= "2026-01-01"].max()),
        "cape_dotcom_peak": float(cape[(cape.index >= "1999-01-01") & (cape.index <= "2000-12-31")].max()),
        "runup": cr.runup_flag(p, days_2y=24, days_6m=6),
        "superexp_36m": cr.superexp_score(p, 36),
    }
    (out / "spx_monthly.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
