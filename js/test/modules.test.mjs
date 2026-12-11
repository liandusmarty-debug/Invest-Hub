import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createClock, detectShock } from '../aftershockClock.js';
import { volFloor, volTargetSize, harForecast, median } from '../sizing.js';
import { bsPrice, impliedVol, normCdf, tailPremiumPanel, mulberry32 } from '../fatTail.js';
import { createMarket } from '../littleBigShort.js';

const fx = JSON.parse(readFileSync(new URL('./fixtures.json', import.meta.url)));
const close = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b} (tol ${tol})`);

test('clock matches the Python interpolation inside the table', () => {
  const c = createClock(fx.clock_table, fx.omori);
  for (const [m, v] of Object.entries(fx.clock_points)) close(c.activityAfter(+m), v, 1e-9);
});

test('clock decays monotonically and never below 1', () => {
  const c = createClock(fx.clock_table, fx.omori);
  let prev = Infinity;
  for (const m of [5, 10, 20, 40, 80, 160, 320, 640, 1280, 5000, 20000]) {
    const a = c.activityAfter(m);
    assert.ok(a >= 1 && a <= prev + 0.05, `activity ${a} at ${m}`);
    prev = a;
  }
});

test('minutesUntil inverts activityAfter, and decide() agrees', () => {
  const c = createClock(fx.clock_table, fx.omori);
  for (const lvl of [3, 2, 1.5]) {
    const m = c.minutesUntil(lvl);
    close(c.activityAfter(m), lvl, 0.01);
  }
  const early = c.decide({ minutesSinceShock: 20, maxActivity: 2 });
  const late = c.decide({ minutesSinceShock: 400, maxActivity: 2 });
  assert.equal(early.trade, false);
  assert.ok(early.waitMore > 0);
  assert.equal(late.trade, true);
  assert.equal(c.minutesUntil(1), Infinity);
});

test('shock detector fires on a 4% 15-minute drop after a quiet day and not on noise', () => {
  const rnd = mulberry32(7);
  const closes = [50000];
  for (let i = 0; i < 1500; i++) closes.push(closes.at(-1) * Math.exp((rnd() - 0.5) * 0.001));
  assert.equal(detectShock(closes), null);
  for (let i = 0; i < 15; i++) closes.push(closes.at(-1) * Math.exp(Math.log(0.96) / 15));
  const s = detectShock(closes);
  assert.ok(s && s.move < -0.035 && s.z > 6);
});

test('volatility floor and sizing match Python', () => {
  close(median(fx.sigma_history), fx.median_sigma_history, 1e-12);
  const f = volFloor(0.001, fx.sigma_history);
  assert.equal(f.binding, true);
  close(f.sigma, fx.median_sigma_history, 1e-12);
  const s = volTargetSize(0.02, 0.5, fx.sigma_history);
  close(s.size, 0.04, 1e-12);
  assert.equal(s.binding, false);
});

test('HAR-log forecast matches Python', () => {
  close(harForecast(fx.sigma_history, fx.har), fx.har_forecast, 1e-12);
});

test('Black-Scholes matches Python and parity holds', () => {
  for (const [key, v] of Object.entries(fx.bs)) {
    const [K, s, kind] = key.split('_');
    close(bsPrice(fx.S, +K, fx.T, +s, kind), v, Math.max(1e-6 * fx.S, 1e-6));
  }
  const S = 100, K = 90, T = 30, sg = 0.03;
  close(bsPrice(S, K, T, sg, 'call') - bsPrice(S, K, T, sg, 'put'), S - K, 1e-4);
  close(normCdf(0), 0.5, 1e-7);
  close(impliedVol(bsPrice(S, K, T, sg, 'put'), S, K, T, 'put'), sg, 1e-6);
});

test('tail premium: fat-tailed history prices deep puts above Black-Scholes', () => {
  const rnd = mulberry32(11);
  const rets = Array.from({ length: 3000 }, () => {
    const u = rnd(), v = rnd(), g = Math.sqrt(-2 * Math.log(u || 1e-12)) * Math.cos(2 * Math.PI * v);
    return g * (rnd() < 0.05 ? 4 : 0.8) * 0.02;      // a scale mixture: fat tails
  });
  const panel = tailPremiumPanel(100, [60, 100], 30, 0.03, rets, { paths: 6000 });
  assert.ok(panel[0].premium > 0.5, `deep put premium ${panel[0].premium}`);
  assert.ok(Math.abs(panel[1].premium) < 0.15, `ATM premium ${panel[1].premium}`);
});

test('Little Big Short engine: deterministic, fat-tailed, cascades happen', () => {
  const a = createMarket({}, 3).run(2520), b = createMarket({}, 3).run(2520);
  assert.equal(a.at(-1).price, b.at(-1).price);
  const r = a.map((d) => d.ret), m = r.reduce((x, y) => x + y, 0) / r.length;
  const sd = Math.sqrt(r.reduce((x, y) => x + (y - m) ** 2, 0) / r.length);
  const beyond4 = r.filter((x) => Math.abs(x - m) > 4 * sd).length;
  assert.ok(beyond4 >= 3, `days beyond 4 sd: ${beyond4} (normal expects 0.16)`);
  let cascades = 0;
  for (let s = 0; s < 10; s++) cascades += createMarket({}, s).run(2520).filter((d) => d.event?.type === 'forced-seller cascade').length;
  assert.ok(cascades > 0);
  assert.ok(a.every((d) => d.skew >= 100 && d.skew <= 160));
});
