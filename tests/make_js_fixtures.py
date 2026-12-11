"""Write js/test/fixtures.json: values computed by the Python package that the JavaScript ports must match."""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from investhub import pricing, volatility  # noqa: E402

st = json.loads((ROOT / "results" / "investhub_state.json").read_text())
table = st["clock"]["table"]
xs, ys = [math.log(m) for m, _ in table], [a for _, a in table]
clock_points = {str(m): float(np.interp(math.log(m), xs, ys)) for m in (1, 4, 30, 45, 100, 500, 1000)}
S, T = 48123.22, 30
bs = {f"{k}_{s}_{kind}": float(pricing.bs_price(S, k, T, s, 0.0, kind))
      for k in (24100, 38500, 48100, 57700) for s in (0.02, 0.035) for kind in ("put", "call")}
rng = np.random.default_rng(1)
sig_hist = list(np.exp(rng.normal(math.log(0.03), 0.4, 60)))
har = st["volatility"]["har"]
model = volatility.HarLog(np.array(har["coef"]), har["resid_sd"])
feats = volatility.har_features(np.log(sig_hist))
har_fc = float(model.predict_sigma(feats.iloc[[-1]])[0])
fx = {"clock_table": table, "clock_points": clock_points, "omori": {"p": st["clock"]["omori"]["p"], "c": st["clock"]["omori"]["c_minutes"]},
      "bs": bs, "S": S, "T": T, "sigma_history": sig_hist, "har": har, "har_forecast": har_fc,
      "median_sigma_history": float(np.median(sig_hist))}
(ROOT / "js" / "test" / "fixtures.json").write_text(json.dumps(fx, indent=1))
print("wrote", len(bs), "BS fixtures and", len(clock_points), "clock points")
