"""Tests for the InvestHub package. Run: python3 -m pytest -q tests/"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investhub import (aftershock, card, data, game, gates, gauges, hawkes, lppls, pricing, quantum,  # noqa: E402
                       regime, sandpile, scorecard, sizing, tails, volatility)


def gbm(n=1500, sigma=0.02, seed=0, start="2018-01-01"):
    rng = np.random.default_rng(seed)
    lp = np.cumsum(sigma * rng.standard_normal(n)) + math.log(100)
    return pd.Series(np.exp(lp), index=pd.date_range(start, periods=n, freq="D"))


# ---------------------------------------------------------------- tails
def test_hill_recovers_cubic_law():
    rng = np.random.default_rng(1)
    x = rng.pareto(3.0, 200_000) + 1
    assert abs(tails.hill_alpha(x, 5000) - 3.0) < 0.15


def test_normal_vs_t_table_shape():
    rows = tails.normal_vs_t_probabilities()
    assert rows[0]["ratio"] < 1 < rows[-1]["ratio"]       # fewer 2-sigma moves, far more 6-sigma moves


# ---------------------------------------------------------------- LPPLS
def lppls_path(n=500, tc=520, m=0.5, w=8.0, B=-0.6, C=0.04, seed=3):
    t = np.arange(n, dtype=float)
    f = (tc - t) ** m / tc ** m
    lp = 5 + B * f + C * f * np.cos(w * np.log(tc - t)) + 0.003 * np.random.default_rng(seed).standard_normal(n)
    return pd.Series(np.exp(lp), index=pd.date_range("2020-01-01", periods=n, freq="D"))


def test_lppls_sees_a_synthetic_bubble_and_not_a_random_walk():
    dts = np.arange(60, 481, 30)
    bub = lppls.lppls_confidence(lppls_path(), [lppls_path().index[-1]], dts, relerr_tol=0.15)
    rw = lppls.lppls_confidence(gbm(500, 0.01), [gbm(500, 0.01).index[-1]], dts, relerr_tol=0.15)
    assert bub.ci_pos.iloc[0] > rw.ci_pos.iloc[0]
    assert bub.ci_pos.iloc[0] >= 0.3


def test_superexp_sign():
    t = np.arange(400.0)
    up = pd.Series(np.exp(0.00001 * t ** 2 + 4.6), index=pd.date_range("2020-01-01", periods=400))
    assert gauges.superexp_score(up, 180)["t_stat"] > 2


# ---------------------------------------------------------------- aftershock
def test_omori_fit_recovers_exponent_and_clock_inverts():
    tau = np.arange(1, 1441, dtype=float)
    rng = np.random.default_rng(0)
    curves = np.array([1 + 60 / (tau + 20) ** 0.9 * np.exp(0.05 * rng.standard_normal(1440)) for _ in range(40)])
    fit = aftershock.fit_omori(curves)
    assert abs(fit.p - 0.9) < 0.08
    clock = aftershock.AftershockClock(fit)
    m = clock.minutes_until(1.5)
    assert abs(clock.activity_after(m) - 1.5) < 1e-6
    assert clock.minutes_until(1.0) == math.inf


def test_empirical_clock_ignores_daily_cycle():
    tau = np.arange(1, 1441, dtype=float)
    cyc = 1 + 1 / (tau + 20) ** 0.9 * 60 + 0.4 * (tau > 900)        # a fake daily-cycle bump late on
    fit = aftershock.fit_omori(np.array([cyc] * 5), fit_range=(2, 600))
    ec = aftershock.EmpiricalClock(np.array([cyc] * 5), fit)
    vals = [ec.activity_after(m) for m in (600, 720, 1000, 1440, 5000)]
    assert all(a >= b for a, b in zip(vals, vals[1:]))


@pytest.mark.parametrize("ts,kind", [
    ("2026-12-09 19:10:00+00:00", "fomc"),          # 14:10 ET on a decision day
    ("2026-12-04 13:40:00+00:00", "us_0830"),       # Friday 08:40 ET
    ("2026-12-05 13:40:00+00:00", "unscheduled"),   # Saturday
    ("2026-12-03 09:53:00+00:00", "unscheduled"),   # the encryption-warning crash
])
def test_shock_classification(ts, kind):
    assert aftershock.classify_shock(ts) == kind


def test_detect_shocks_finds_injected_drop():
    rng = np.random.default_rng(4)
    idx = pd.date_range("2026-01-01", periods=5000, freq="1min", tz="UTC")
    lr = 0.0004 * rng.standard_normal(5000)
    lr[3000:3015] += math.log(0.96) / 15
    ev = aftershock.detect_shocks(pd.Series(50000 * np.exp(np.cumsum(lr)), index=idx))
    assert len(ev) == 1 and ev.move.iloc[0] < -0.035


# ---------------------------------------------------------------- Hawkes
def simulate_hawkes(mu, n, beta, T, seed=0):
    rng = np.random.default_rng(seed)
    t, events, lam_ex = 0.0, [], 0.0
    while t < T:
        lam_bar = mu + lam_ex
        w = rng.exponential(1 / lam_bar)
        lam_ex *= math.exp(-beta * w)
        t += w
        if t >= T:
            break
        if rng.random() * lam_bar <= mu + lam_ex:
            events.append(t)
            lam_ex += n * beta
    return np.array(events)


def test_hawkes_recovers_branching_ratio():
    ev = simulate_hawkes(0.01, 0.6, 0.1, 200_000, seed=2)
    _, n, _ = hawkes.fit_hawkes(ev, 200_000.0)
    assert abs(n - 0.6) < 0.1


# ---------------------------------------------------------------- volatility and sizing
def test_har_beats_naive_on_persistent_log_vol():
    rng = np.random.default_rng(5)
    lv = np.zeros(3000)
    for i in range(1, 3000):
        lv[i] = 0.97 * lv[i - 1] + 0.25 * rng.standard_normal()
    sig = np.exp(lv - 3.5)
    R = sig * rng.standard_normal(3000)
    rd = pd.DataFrame({"R": R, "sig": sig * np.exp(0.2 * rng.standard_normal(3000))},
                      index=pd.date_range("2015-01-01", periods=3000))
    ev, _, _ = volatility.evaluate_forecasts(rd, split="2020-01-01")
    assert ev["models"]["har_log"]["mse_log"] < ev["models"]["yesterday_rv"]["mse_log"]


def test_vol_floor_binds_only_in_calm():
    hist = np.linspace(0.01, 0.05, 101)
    assert volatility.vol_floor(0.005, hist)[0] == pytest.approx(0.03)
    assert volatility.vol_floor(0.04, hist)[0] == 0.04


def test_tail_aware_kelly_is_conservative():
    rng = np.random.default_rng(6)
    r = 0.003 + 0.02 * rng.standard_t(3, 1500) / math.sqrt(3)
    k = sizing.tail_aware_kelly(r, n_boot=300, max_fraction=20)
    assert 0 < k["tail_aware_kelly"] < k["normal_kelly"]
    bad = sizing.tail_aware_kelly(-0.001 + 0.02 * rng.standard_normal(1500), n_boot=300)
    assert bad["tail_aware_kelly"] == 0.0


# ---------------------------------------------------------------- pricing
def test_bs_parity_and_implied_vol():
    c = float(pricing.bs_price(100, 90, 30, 0.03, 0, "call"))
    p = float(pricing.bs_price(100, 90, 30, 0.03, 0, "put"))
    assert c - p == pytest.approx(10, abs=1e-9)
    assert pricing.implied_vol(p, 100, 90, 30, kind="put") == pytest.approx(0.03, abs=1e-8)


def test_merton_without_jumps_is_black_scholes():
    assert pricing.merton_price(100, 95, 30, 0.02, 0.0, 0.0, 0.1, kind="put") == pytest.approx(
        float(pricing.bs_price(100, 95, 30, 0.02, 0, "put")), rel=1e-9)


def test_student_t_with_many_dof_matches_bs():
    K = np.array([90.0, 100.0])
    mc = pricing.mc_student_t(100, K, 20, 0.02, nu=200, n_paths=200_000)
    bs = pricing.bs_price(100, K, 20, 0.02, 0, "put")
    assert np.allclose(mc, bs, rtol=0.03)


def test_lognormal_vol_makes_a_smile():
    K = np.array([60.0, 100.0])
    mc = pricing.mc_lognormal_vol(100, K, 30, 0.03, s_log=0.55, phi=0.97, n_paths=150_000)
    bs = pricing.bs_price(100, K, 30, 0.03, 0, "put")
    assert mc[0] > 1.5 * bs[0] and mc[1] < bs[1]


# ---------------------------------------------------------------- scorecard, quantum, game, sandpile
def test_scorecard_binomial():
    res = scorecard.hit_or_miss({"hit": [True] * 14 + [False] * 6}, base_rate=0.5)
    assert res["hit_rate"] == 0.7 and res["p_value"] < 0.06


def test_qae_matches_theory():
    probs = np.array([0.05, 0.15, 0.3, 0.5])
    tail = np.array([True, False, False, False])
    th = math.asin(math.sqrt(0.05))
    got = quantum.qae_statevector(probs, tail, [0, 1, 3])
    assert np.allclose(got, [math.sin((2 * k + 1) * th) ** 2 for k in (0, 1, 3)])


def test_game_is_deterministic_and_fat_tailed():
    a = game.Market(seed=9).run(2520)
    b = game.Market(seed=9).run(2520)
    assert a[-1]["price"] == b[-1]["price"]
    r = np.array([d["ret"] for d in a])
    assert tails.hill_alpha(np.abs(r), 126) < 5


def test_cascade_multiplier_grows_with_n():
    lo = sandpile.cascade(0.5, 0.3)["multiplier"]
    hi = sandpile.cascade(0.5, 0.9)["multiplier"]
    assert 1 < lo < hi
    assert sandpile.multiplier(0.5) == 2.0


# ---------------------------------------------------------------- data, regimes, cards, gates
def test_read_prices_yahoo_paste_and_day_first():
    days = pd.bdate_range("2021-01-04", periods=320)
    yahoo = "Date\tOpen\tHigh\tLow\tClose\tAdj Close\tVolume\n" + "\n".join(
        f"{d:%b %d, %Y}\t1,0{i % 9}0.00\t1,100.00\t990.00\t1,0{i % 9}5.50\t1,0{i % 9}5.50\t12,345" for i, d in enumerate(days[::-1]))
    df = data.read_prices(yahoo)
    assert len(df) == 320 and df.index.is_monotonic_increasing and df.close.iloc[0] > 1000
    dayfirst = "Date,Close\n" + "\n".join(f"{d:%d/%m/%Y},{100 + i}" for i, d in enumerate(days))
    df2 = data.read_prices(dayfirst)
    assert df2.index[0] == days[0] and df2.index[-1] == days[-1]


def test_regime_tags_do_not_look_ahead():
    p = gbm(900, 0.03, seed=8)
    t1 = regime.daily_tags(p)
    p2 = p.copy()
    p2.iloc[-50:] *= np.exp(np.linspace(0, 1.5, 50))          # change only the future
    t2 = regime.daily_tags(p2)
    cut = p.index[-51]
    assert (t1.loc[:cut, "regime"] == t2.loc[:cut, "regime"]).all()


def test_card_builds_and_dial_is_a_known_position():
    c = card.build_card(gbm(1200, 0.02), "Test", 365, lppls_dts=np.arange(60, 241, 60))
    assert c["dial"]["position"] in {"aftershock", "up-bubble", "down-bubble", "calm", "normal"}
    assert len(card.stat_lines(c)) == 2 and "criticality card" in card.card_markdown(c)


def test_gates():
    ok = {"2023": {"p": 0.9}, "2024": {"p": 1.0}}
    res = lambda *a: gates.omori_gate(*a)["evidence"]["result"]
    assert res(ok, {"scheduled": {"p": 0.95}, "unscheduled": {"p": 0.9}}) == "PASS"
    assert res({**ok, "2025": {"p": 0.6}}, {"x": {"p": 0.9}}) == "FAIL"
    assert res(ok, {"scheduled": {"p": None}}) == "INCOMPLETE"
    assert gates.omori_gate(ok, {"x": {"p": 0.9}})["status"] == "SUPERSEDED"
    assert gates.runup_jse_gate()["status"] == "BLOCKED"
    pooled = {"30": 2.5, "60": 2.0}
    assert gates.omori_activity_gate({"2024": {"30": 2.6, "60": 2.1}}, pooled)["status"] == "PASS"
    assert gates.omori_activity_gate({"2024": {"30": 3.5, "60": 2.1}}, pooled)["status"] == "FAIL"
    s = pd.Series([True] * 20 + [False] * 40)
    o = pd.Series([False] * 60)
    assert gates.retirement_check(s, o, 0.3, window=30, min_signals=5)["status"] in {"RETIRE", "TOO FEW SIGNALS"}
    assert gates.retirement_check(s, o, 0.3, window=52, min_signals=5)["status"] == "RETIRE"
