// Little Big Short simulation engine (plan section 7), a port of investhub/game.py.
// Normal shocks x log-normal persistent volatility; power-law outside shocks with Omori aftershocks;
// leverage that builds in calm and cascades by 1/(1 - n) when a fall reaches the stops; a SKEW-like
// gauge that rises with the load (the foreshadowing). Deterministic for a seed.
import { mulberry32 } from './fatTail.js';

export const DEFAULTS = {
  sigmaBar: 0.012, sLog: 0.40, phi: 0.96, shockRate: 1 / 300, shockAlpha: 3.0, shockMin: 0.03,
  omoriP: 0.94, omoriC: 1.0, omoriK: 1.5, loadBuild: 0.01, loadDecay: 0.01, nMax: 0.97,
  stopDepth: 2.0, shed: 0.25, drift: 0.0002,
};

export function createMarket(params = {}, seed = 0) {
  const p = { ...DEFAULTS, ...params };
  const rnd = mulberry32(seed);
  let spare = null;
  const gauss = () => {
    if (spare !== null) { const v = spare; spare = null; return v; }
    let u = 0; while (u === 0) u = rnd();
    const v = rnd(), r = Math.sqrt(-2 * Math.log(u));
    spare = r * Math.sin(2 * Math.PI * v);
    return r * Math.cos(2 * Math.PI * v);
  };
  const s = { price: 100, logVol: Math.log(p.sigmaBar), load: 0.3, shocks: [], day: 0 };
  const log = [];
  const branching = () => p.nMax * s.load;
  const skew = () => 100 + 60 * Math.pow(s.load, 1.5);
  const boost = () => 1 + s.shocks.slice(-20).reduce((a, d) => a + p.omoriK * Math.pow(p.omoriC / (s.day - d + p.omoriC), p.omoriP), 0);

  function step() {
    const mu = Math.log(p.sigmaBar);
    s.logVol = mu + p.phi * (s.logVol - mu) + p.sLog * Math.sqrt(1 - p.phi * p.phi) * gauss();
    const vol = Math.exp(s.logVol) * boost();
    let r = p.drift + vol * gauss(), event = null;
    if (rnd() < p.shockRate) {
      const size = p.shockMin * Math.pow(rnd(), -1 / p.shockAlpha);
      const j = rnd() < 0.75 ? -Math.min(size, 0.6) : Math.min(size, 0.6) * 0.7;
      r += j; s.shocks.push(s.day); event = { type: 'outside shock', size: j };
    }
    let cascade = 0;
    if (r < -p.stopDepth * vol) {
      const n = branching();
      cascade = Math.max(r * (1 / (1 - n) - 1), -0.5);
      if (cascade < -0.01) { event = { type: 'forced-seller cascade', push: r, extra: cascade, n }; s.shocks.push(s.day); }
      s.load *= p.shed;
    }
    const ret = r + cascade;
    s.load = vol < p.sigmaBar ? Math.min(1, s.load + p.loadBuild) : Math.max(0, s.load - p.loadDecay);
    s.price *= Math.exp(ret); s.day += 1;
    const rec = { day: s.day, price: s.price, ret, vol, load: s.load, n: branching(), skew: skew(), event };
    log.push(rec);
    return rec;
  }
  return { step, run: (days) => { for (let i = 0; i < days; i++) step(); return log; }, log, state: s, params: p };
}
