// InvestHub fat-tail pricing panel for the Greeks Desk (plan section 7, item 11).
// Black-Scholes next to a block-bootstrapped historical price; the gap is the "tail premium".
// Units: T in days, sigma per day (BTC trades every day).

export function normCdf(x) {
  // Abramowitz-Stegun 7.1.26 via erfc, |error| < 1.5e-7
  const z = Math.abs(x) / Math.SQRT2, t = 1 / (1 + 0.5 * z);
  const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 +
    t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
  return x >= 0 ? 1 - r / 2 : r / 2;
}

export function bsPrice(S, K, T, sigma, kind = 'put', r = 0) {
  const sd = sigma * Math.sqrt(T);
  const d1 = (Math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / sd, d2 = d1 - sd;
  return kind === 'call'
    ? S * normCdf(d1) - K * Math.exp(-r * T) * normCdf(d2)
    : K * Math.exp(-r * T) * normCdf(-d2) - S * normCdf(-d1);
}

export function impliedVol(price, S, K, T, kind = 'put') {
  let lo = 1e-5, hi = 1;
  if (!(price > bsPrice(S, K, T, lo, kind)) || price > bsPrice(S, K, T, hi, kind)) return NaN;
  for (let i = 0; i < 100; i++) { const m = (lo + hi) / 2; if (bsPrice(S, K, T, m, kind) > price) hi = m; else lo = m; }
  return (lo + hi) / 2;
}

export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// Block-bootstrapped historical returns (demeaned, rescaled to sigma), martingale-corrected.
export function historicalPrice(S, strikes, T, dailyReturns, sigma, { kind = 'put', paths = 20000, meanBlock = 10, seed = 3 } = {}) {
  const x = dailyReturns.filter(Number.isFinite);
  const m = x.reduce((a, b) => a + b, 0) / x.length;
  const sd = Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / (x.length - 1));
  const z = x.map((v) => ((v - m) / sd) * sigma);
  const rnd = mulberry32(seed), n = z.length, p = 1 / meanBlock;
  const ST = new Float64Array(paths);
  let mean = 0;
  for (let k = 0; k < paths; k++) {
    let pos = Math.floor(rnd() * n), X = 0;
    for (let t = 0; t < T; t++) { X += z[pos]; pos = rnd() < p ? Math.floor(rnd() * n) : (pos + 1) % n; }
    ST[k] = S * Math.exp(X); mean += ST[k] / paths;
  }
  const adj = S / mean;
  return strikes.map((K) => {
    let s = 0;
    for (let k = 0; k < paths; k++) { const v = ST[k] * adj; s += kind === 'call' ? Math.max(v - K, 0) : Math.max(K - v, 0); }
    return s / paths;
  });
}

export function tailPremiumPanel(S, strikes, T, sigma, dailyReturns, opts = {}) {
  const hist = historicalPrice(S, strikes, T, dailyReturns, sigma, opts);
  const kind = opts.kind || 'put';
  return strikes.map((K, i) => {
    const bs = bsPrice(S, K, T, sigma, kind);
    return { strike: K, moneyness: K / S, bs, historical: hist[i], premium: hist[i] / bs - 1,
      ivBs: sigma * Math.sqrt(365), ivHistorical: impliedVol(hist[i], S, K, T, kind) * Math.sqrt(365) };
  });
}
