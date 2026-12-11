// InvestHub aftershock clock for Simmer Mode (plan sections 6.5 and 7).
// Replaces fixed 15/30/60/90-minute sit-outs with "wait until expected excess activity is below X".
// Gate signed off 11 Dec 2026 (measured-activity test, plan section 6.6): cleared to replace the fixed timers.
//
// Usage:
//   import { createClock } from './aftershockClock.js';
//   const clock = createClock(INVESTHUB.clock.table);       // measured BTC curve, 2023-2026
//   clock.activityAfter(45)        // -> 2.37 (x a normal day)
//   clock.minutesUntil(1.5)        // -> ~239
//   clock.decide({ minutesSinceShock: 50, maxActivity: 2.0 })  // -> { trade: false, activity, waitMore }
//
// A table is [[minutes, activity], ...] with minutes increasing; values between points are interpolated
// in log time. Past the last point, activity decays with Omori's law (p, c) toward 1.

export function createClock(table, omori = { p: 0.94, c: 21.1 }) {
  if (!Array.isArray(table) || table.length < 2) throw new Error('clock table needs at least two points');
  const xs = table.map(([m]) => Math.log(m));
  const ys = table.map(([, a]) => a);
  const lastM = table[table.length - 1][0];
  const lastExcess = ys[ys.length - 1] - 1;

  function activityAfter(minutes) {
    if (!(minutes >= 0)) return NaN;
    const m = Math.max(minutes, table[0][0]);
    if (m >= lastM) {
      const k = Math.pow((lastM + omori.c) / (m + omori.c), omori.p);
      return 1 + lastExcess * k;
    }
    const lx = Math.log(m);
    let i = 1;
    while (xs[i] < lx) i++;
    const t = (lx - xs[i - 1]) / (xs[i] - xs[i - 1]);
    return ys[i - 1] + t * (ys[i] - ys[i - 1]);
  }

  function minutesUntil(level) {
    if (level <= 1) return Infinity;
    if (activityAfter(table[0][0]) <= level) return 0;
    let lo = table[0][0], hi = lastM;
    if (activityAfter(hi) > level) {
      // beyond the table: invert the Omori tail
      return (lastM + omori.c) * Math.pow(lastExcess / (level - 1), 1 / omori.p) - omori.c;
    }
    for (let it = 0; it < 60; it++) {
      const mid = Math.sqrt(lo * hi);
      if (activityAfter(mid) > level) lo = mid; else hi = mid;
    }
    return hi;
  }

  function decide({ minutesSinceShock, maxActivity = 2.0 }) {
    const activity = activityAfter(minutesSinceShock);
    const need = minutesUntil(maxActivity);
    return { trade: activity <= maxActivity, activity, waitMore: Math.max(0, need - minutesSinceShock) };
  }

  return { activityAfter, minutesUntil, decide, table };
}

// Shock detector for live 1-minute closes: a 15-minute move of at least absMin and zMin times the
// previous day's 15-minute noise. Feed it closes oldest-first; returns null or { move, z }.
export function detectShock(closes, { win = 15, pre = 1440, zMin = 6, absMin = 0.015 } = {}) {
  const n = closes.length;
  if (n < pre + win + 1) return null;
  const r = [];
  for (let i = n - pre - win; i < n - win; i++) r.push(Math.log(closes[i] / closes[i - 1]));
  const mean = r.reduce((a, b) => a + b, 0) / r.length;
  const sd = Math.sqrt(r.reduce((a, b) => a + (b - mean) ** 2, 0) / (r.length - 1));
  const move = Math.log(closes[n - 1] / closes[n - 1 - win]);
  const z = Math.abs(move) / (sd * Math.sqrt(win));
  return Math.abs(move) >= absMin && z >= zMin ? { move: Math.exp(move) - 1, z } : null;
}
