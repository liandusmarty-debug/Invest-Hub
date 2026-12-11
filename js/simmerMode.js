// Simmer Mode clock: the drop-in replacement for Simmer Mode's fixed 15/30/60/90-minute sit-outs.
// Gate passed and signed off 11 Dec 2026 (measured-activity test, plan section 6.6).
//
// Simmer Mode asks one question after news: "may I trade yet?". The old answer was a fixed timer.
// This answer is "once expected activity has fallen below your threshold", read off the measured
// BTC aftershock curve (248 shocks, 2023-2026). The clock decides *when* Simmer Mode may trade; it
// says nothing about *whether* a trade has an edge, so Simmer Mode's trades stay on paper until
// Simmer Mode itself shows one.
//
// Wiring, in three calls:
//   import { createSimmerClock } from './simmerMode.js';
//   const simmer = createSimmerClock({ table: INVESTHUB.clock.table, omori: INVESTHUB.clock.omori });
//   // on every closed 1-minute candle (one per minute, oldest first; repeat the last close for a gap):
//   simmer.onBar(candle.closeTime, candle.close);
//   // where Simmer Mode used to check its timer:
//   if (simmer.canTrade(Date.now())) { ...existing entry logic... }
//   // scheduled news (FOMC, CPI, jobs) can start the clock before the price reacts:
//   simmer.recordShock({ time: Date.parse('2026-12-09T19:00:00Z'), kind: 'fomc' });
//
// To keep a familiar setting, pick the threshold that matches an old timer:
//   simmer.setThreshold(legacyLevels(simmer.clock)[30])   // same activity the 30-minute timer waited for

import { createClock, detectShock } from './aftershockClock.js';

export const LEGACY_WINDOWS = [15, 30, 60, 90];
const MIN = 60000;

// Expected activity at the end of each old fixed window: what each timer was implicitly waiting for.
export function legacyLevels(clock, windows = LEGACY_WINDOWS) {
  return Object.fromEntries(windows.map((w) => [w, clock.activityAfter(w)]));
}

export function createSimmerClock({
  table,
  omori = { p: 0.94, c_minutes: 21.1 },
  maxActivity = 2.0,          // trade again once activity is at or below this multiple of a normal day
  minMinutes = 0,             // optional hard floor on the wait, in minutes
  detector = {},              // options for detectShock: win, pre, zMin, absMin
  refractoryMinutes = 15,     // ignore re-detections of the same move within this many minutes
} = {}) {
  const clock = createClock(table, { p: omori.p, c: omori.c ?? omori.c_minutes });
  const opts = { win: 15, pre: 1440, zMin: 6, absMin: 0.015, ...detector };
  const keep = opts.pre + opts.win + 1;
  const closes = [];
  let lastBarTime = null;
  let shock = null;           // { time, move, z, kind }
  const history = [];         // every shock seen, newest last

  function recordShock({ time, move = null, z = null, kind = 'manual' }) {
    if (!Number.isFinite(time)) throw new Error('recordShock needs a time in milliseconds');
    shock = { time, move, z, kind };
    history.push(shock);
    return shock;
  }

  function onBar(time, close) {
    if (!Number.isFinite(close) || close <= 0) return status(time);
    if (lastBarTime !== null && time <= lastBarTime) return status(time);   // ignore duplicates
    lastBarTime = time;
    closes.push(close);
    if (closes.length > keep) closes.shift();
    const fresh = shock && (time - shock.time) < refractoryMinutes * MIN;
    if (!fresh) {
      const hit = detectShock(closes, opts);
      if (hit) recordShock({ time, move: hit.move, z: hit.z, kind: 'detected' });
    }
    return status(time);
  }

  function status(now) {
    if (!shock) return { state: 'no-shock', canTrade: true, threshold: maxActivity };
    const minutesSince = Math.max(0, (now - shock.time) / MIN);
    const activity = clock.activityAfter(minutesSince);
    const need = Math.max(clock.minutesUntil(maxActivity), minMinutes);
    const waitMinutes = Math.max(0, need - minutesSince);
    const ready = waitMinutes === 0;
    return {
      state: ready ? 'ready' : 'simmering',
      canTrade: ready,
      shock,
      minutesSince,
      activity,
      threshold: maxActivity,
      waitMinutes,
      readyAt: shock.time + need * MIN,
      label: ready
        ? `Activity ${activity.toFixed(2)}x normal: clear to trade (threshold ${maxActivity}x)`
        : `Activity ${activity.toFixed(2)}x normal: wait about ${Math.ceil(waitMinutes)} min more (threshold ${maxActivity}x)`,
    };
  }

  function canTrade(now) { return status(now).canTrade; }

  function setThreshold(level) {
    if (!(level > 1)) throw new Error('threshold must be above 1 (1 = a normal day, which never fully returns)');
    maxActivity = level;
  }

  // One row for the Simmer Mode paper journal.
  function journal(now, decision = null) {
    const s = status(now);
    return {
      time: new Date(now).toISOString(),
      shock_time: s.shock ? new Date(s.shock.time).toISOString() : null,
      shock_kind: s.shock?.kind ?? null,
      shock_move: s.shock?.move ?? null,
      minutes_since: s.minutesSince ?? null,
      activity: s.activity ?? null,
      threshold: s.threshold,
      clock_says: s.state,
      decision,
    };
  }

  return { onBar, status, canTrade, recordShock, setThreshold, journal, history, clock,
           get threshold() { return maxActivity; } };
}
