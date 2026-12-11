import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createSimmerClock, legacyLevels } from '../simmerMode.js';
import { mulberry32 } from '../fatTail.js';

const fx = JSON.parse(readFileSync(new URL('./fixtures.json', import.meta.url)));
const MIN = 60000;
const T0 = Date.parse('2026-12-03T00:00:00Z');

// 1-minute closes: quiet noise, then a 3% drop spread over 15 minutes starting at minute `at`.
function feed(simmer, minutes, at) {
  const rnd = mulberry32(7);
  let p = 50000;
  let last;
  for (let i = 0; i < minutes; i++) {
    p *= Math.exp((rnd() - 0.5) * 0.001);
    if (i >= at && i < at + 15) p *= Math.exp(Math.log(0.97) / 15);
    last = simmer.onBar(T0 + i * MIN, p);
  }
  return last;
}

test('no shock means no wait', () => {
  const s = createSimmerClock({ table: fx.clock_table, omori: fx.omori });
  const st = feed(s, 1500, Infinity);
  assert.equal(st.state, 'no-shock');
  assert.equal(s.canTrade(T0 + 1500 * MIN), true);
  assert.equal(s.history.length, 0);
});

test('a detected shock holds trading until activity falls below the threshold', () => {
  const s = createSimmerClock({ table: fx.clock_table, omori: fx.omori, maxActivity: 2 });
  feed(s, 1500, 1470);
  assert.equal(s.history.length, 1, 'one shock, no re-detection inside the refractory window');
  const shockT = s.history[0].time;
  assert.ok(s.history[0].move < -0.015);
  const early = s.status(shockT + 20 * MIN);
  assert.equal(early.state, 'simmering');
  assert.ok(early.activity > 2 && early.waitMinutes > 0);
  const need = s.clock.minutesUntil(2);
  assert.equal(s.canTrade(shockT + (need - 1) * MIN), false);
  assert.equal(s.canTrade(shockT + (need + 1) * MIN), true);
  assert.ok(Math.abs(s.status(shockT + 30 * MIN).readyAt - (shockT + need * MIN)) < 1);
});

test('scheduled news can start the clock by hand, and minMinutes is a hard floor', () => {
  const s = createSimmerClock({ table: fx.clock_table, omori: fx.omori, maxActivity: 3, minMinutes: 60 });
  s.recordShock({ time: T0, kind: 'fomc' });
  assert.ok(s.clock.minutesUntil(3) < 60);
  assert.equal(s.canTrade(T0 + 45 * MIN), false);
  assert.equal(s.canTrade(T0 + 61 * MIN), true);
  assert.equal(s.journal(T0 + 45 * MIN, 'skip').clock_says, 'simmering');
});

test('legacy levels map each old timer to the activity it waited for', () => {
  const s = createSimmerClock({ table: fx.clock_table, omori: fx.omori });
  const L = legacyLevels(s.clock);
  assert.ok(L[15] > L[30] && L[30] > L[60] && L[60] > L[90] && L[90] > 1);
  s.setThreshold(L[30]);
  s.recordShock({ time: T0 });
  assert.equal(s.canTrade(T0 + 29 * MIN), false);
  assert.equal(s.canTrade(T0 + 31 * MIN), true);
  assert.throws(() => s.setThreshold(1));
});
