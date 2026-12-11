// InvestHub sizing: log-volatility forecast (HAR in logs) and the volatility floor (plan 2.5, 6.7, 7).
// Both gates passed on BTC 2023-2026 out of sample (see results/volatility.json).

export function median(xs) {
  const s = xs.filter(Number.isFinite).slice().sort((a, b) => a - b);
  if (!s.length) return NaN;
  const m = (s.length - 1) / 2;
  return (s[Math.floor(m)] + s[Math.ceil(m)]) / 2;
}

// Never assume volatility below its long-run median (or another quantile of its history).
export function volFloor(sigmaForecast, sigmaHistory) {
  const floor = median(sigmaHistory);
  return { sigma: Math.max(sigmaForecast, floor), floor, binding: sigmaForecast < floor };
}

// Exposure such that exposure * volatility = targetRisk, with the floor applied.
export function volTargetSize(targetRisk, sigmaForecast, sigmaHistory, cap = Infinity) {
  const f = volFloor(sigmaForecast, sigmaHistory);
  return { size: Math.min(cap, targetRisk / f.sigma), ...f };
}

// Tomorrow's volatility from daily realized volatilities (oldest first), with the fitted HAR-log model:
// log s(t+1) = b0 + bd*log s(t) + bw*mean(last 7 log s) + bm*mean(last 30 log s); mean = exp(. + resid^2/2)
export function harForecast(sigmas, { coef, resid_sd }) {
  if (sigmas.length < 30) throw new Error('needs 30 days of realized volatility');
  const l = sigmas.map(Math.log);
  const n = l.length;
  const avg = (k) => l.slice(n - k).reduce((a, b) => a + b, 0) / k;
  const [b0, bd, bw, bm] = coef;
  return Math.exp(b0 + bd * l[n - 1] + bw * avg(7) + bm * avg(30) + 0.5 * resid_sd * resid_sd);
}
