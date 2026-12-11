"""Charts for the build-out (11 Dec 2026): aftershock stability, volatility forecaster and floor,
option tail premium, and the Little Big Short engine. Same palette as make_charts.py.

Usage: python3 -I make_charts3.py <results_dir> <assets_dir> <btc_1min_2023.npz>
"""
import json
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investhub import aftershock as af  # noqa: E402
from investhub.game import Market  # noqa: E402

SURFACE, TEXT, TEXT2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
GRAY = "#9a9a9a"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlecolor": TEXT, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})
YEARS = {"2023": BLUE, "2024": ORANGE, "2025": AQUA, "2026": RED}


def aftershock(res, assets, npz):
    z = np.load(npz)
    s = pd.Series(z["c"], index=pd.to_datetime(z["t"], unit="s", utc=True))
    s = s[~s.index.duplicated(keep="last")].asfreq("1min").ffill()
    ev = af.detect_shocks(s)
    cur, ev = af.response_curves(s, ev)
    yrs = np.array([str(t.year) for t in ev.index])
    g = json.loads((res / "aftershock_gate.json").read_text())
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.6, 1]})
    t = np.arange(1, 721)
    for y, c in YEARS.items():
        mc = pd.Series(np.nanmean(cur[yrs == y], 0)[:720]).rolling(15, center=True, min_periods=1).mean()
        a1.plot(t, mc, color=c, lw=2, label=f"{y} ({(yrs == y).sum()} shocks)")
    pooled = pd.Series(np.nanmean(cur, 0)[:720]).rolling(15, center=True, min_periods=1).mean()
    a1.plot(t, pooled, color=TEXT, lw=1.5, ls="--", label=f"all {len(yrs)} shocks")
    a1.legend(loc="upper right")
    a1.set_xscale("log")
    a1.set_xlim(3, 800)
    a1.set_ylim(1, 5)
    a1.set_xticks([5, 15, 30, 60, 120, 240, 720])
    a1.set_xticklabels(["5", "15", "30", "60", "120", "240", "720"])
    a1.set_xlabel("Minutes after the shock")
    a1.set_ylabel("Activity vs the day before (x)")
    a1.set_title("The decay curve is steady year to year")
    rows = [(y, g["by_year"][y]) for y in YEARS] + [("Scheduled", g["by_kind"]["scheduled"]),
                                                     ("Unscheduled", g["by_kind"]["unscheduled"])]
    a2.axhspan(0.8, 1.1, color=GRID, alpha=0.8, lw=0)
    a2.text(0.5, 1.115, "gate band 0.8 to 1.1", color=TEXT2, fontsize=8, ha="center", va="bottom")
    for i, (lab, v) in enumerate(rows):
        lo, hi = v["p_ci90_bootstrap"]
        c = YEARS.get(lab, GRAY)
        a2.plot([i, i], [lo, hi], color=c, lw=2, solid_capstyle="round")
        a2.plot(i, v["p"], "o", color=c, ms=8, mec=SURFACE, mew=2)
    a2.set_xticks(range(len(rows)))
    a2.set_xticklabels([r[0] for r in rows], rotation=30, ha="right")
    a2.set_ylabel("Omori exponent p (90% bootstrap range)")
    a2.set_title("…but the fitted exponent is not")
    a2.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(assets / "aftershock_stability.png", dpi=170)
    plt.close(fig)


def volatility(res, assets):
    v = json.loads((res / "volatility.json").read_text())
    d = pd.read_csv(res / "btc_vol_forecast.csv", index_col=0, parse_dates=True)
    d = d[d.index >= "2023-01-01"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.6, 1]})
    a1.plot(d.index, d.sig_realized * 100, color=GRAY, lw=0.8, label="realized (5-minute data)")
    a1.plot(d.index, d.sig_forecast_next.shift(1) * 100, color=BLUE, lw=1.6,
            label="log-volatility forecast, made the day before")
    a1.set_yscale("log")
    a1.set_yticks([0.5, 1, 2, 4, 8])
    a1.set_yticklabels(["0.5%", "1%", "2%", "4%", "8%"])
    a1.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    a1.set_ylim(0.3, 16)
    a1.legend(loc="upper left", ncol=2)
    m = v["forecaster"]["models"]
    a1.set_title(f"Forecast in logs: out-of-sample R² {m['har_log']['r2_log']:.2f} vs {m['trailing_30d_std']['r2_log']:.2f} for a 30-day std")
    a1.set_ylabel("BTC daily volatility, 2023 to 2026")
    fb = v["floor_backtest_vol7"]
    labels = ["All weeks", "Calmest fifth"]
    x = np.arange(2)
    no = [fb["no_floor"]["breach_2x"], fb["no_floor"]["calm_breach_2x"]]
    fl = [fb["floor"]["breach_2x"], fb["floor"]["calm_breach_2x"]]
    a2.bar(x - 0.21, np.array(no) * 100, 0.4, color=RED, label="no floor")
    a2.bar(x + 0.21, np.array(fl) * 100, 0.4, color=BLUE, label="floor at median vol")
    for xi, a, b in zip(x, no, fl):
        a2.text(xi - 0.21, a * 100 + 0.8, f"{a:.0%}", ha="center", color=TEXT, fontsize=9)
        a2.text(xi + 0.21, b * 100 + 0.8, f"{b:.0%}", ha="center", color=TEXT, fontsize=9)
    a2.set_xticks(x)
    a2.set_xticklabels(labels)
    a2.set_ylabel("Weeks losing or gaining over 2x the risk target")
    a2.set_title("The floor cuts calm-week blow-outs")
    a2.legend(loc="upper left")
    a2.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(assets / "vol_forecast_floor.png", dpi=170)
    plt.close(fig)


def smile(res, assets):
    dk = json.loads((res / "desk_tools.json").read_text())
    rows = dk["panel_like_for_like"]["rows"][1:]
    k = [r["moneyness"] * 100 for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    series = [("bs_iv_annual", "Black-Scholes", GRAY), ("historical_iv_annual", "BTC history, block bootstrap", BLUE),
              ("student_t3_iv_annual", "Student-t, 3 degrees of freedom", ORANGE), ("merton_iv_annual", "Merton jumps", AQUA)]
    for key, lab, c in series:
        y = [r[key] * 100 for r in rows]
        ax.plot(k, y, color=c, lw=2, marker="o", ms=8, mec=SURFACE, mew=2)
        dy = {"BTC history, block bootstrap": 0.5, "Student-t, 3 degrees of freedom": -0.5}.get(lab, 0)
        ax.text(k[0] - 1.5, y[0] + dy, lab, ha="right", va="center", color=TEXT, fontsize=8.5)
    ax.set_xlim(38, 103)
    ax.set_xlabel("Put strike, % of spot (30 days, spot $48,123)")
    ax.set_ylabel("Implied volatility, % a year")
    ax.set_title("Same variance, different tails: what a 30-day BTC put should cost")
    r0 = rows[0]
    ax.text(102, ax.get_ylim()[1] - 0.5, f"60% strike: Black-Scholes ${r0['bs']:.0f},\nhistory ${r0['historical']:.0f} ({r0['historical_premium'] + 1:.1f}x)",
            ha="right", va="top", color=TEXT2, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(assets / "tail_premium.png", dpi=170)
    plt.close(fig)


def game(assets, seed=3):
    m = Market(seed=seed)
    log = m.run(2520)
    d = np.arange(1, len(log) + 1) / 252
    price = np.array([x["price"] for x in log])
    load = np.array([x["load"] for x in log])
    casc = [i for i, x in enumerate(log) if x["event"] and x["event"]["type"].startswith("forced")]
    outs = [i for i, x in enumerate(log) if x["event"] and x["event"]["type"].startswith("outside")]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    a1.plot(d, price, color=TEXT, lw=1)
    a1.plot(d[casc], price[casc], "o", color=RED, ms=8, mec=SURFACE, mew=2, label="forced-seller cascade")
    a1.plot(d[outs], price[outs], "s", color=BLUE, ms=7, mec=SURFACE, mew=2, label="outside shock")
    a1.set_yscale("log")
    a1.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
    a1.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    a1.set_yticks([40, 60, 80, 100])
    a1.set_ylabel("Price (simulated)")
    a1.set_title("Little Big Short engine: one simulated decade, no scripted events")
    a1.legend(loc="lower left", framealpha=0.9, frameon=True, edgecolor=SURFACE)
    a2.fill_between(d, load, color=ORANGE, alpha=0.35, lw=0)
    a2.plot(d, load, color=ORANGE, lw=1.2)
    for i in casc:
        a2.axvline(d[i], color=RED, lw=1, alpha=0.6)
    a2.set_ylim(0, 1.05)
    a2.set_ylabel("Leverage load")
    a2.set_xlabel("Years (simulated)")
    a2.text(0.05, 0.9, "builds in calm, sheds in cascades", color=TEXT2, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(assets / "lbs_engine.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    res, assets, npz = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    aftershock(res, assets, npz)
    volatility(res, assets)
    smile(res, assets)
    game(assets)
    print("ok")
