"""Charts for the log-normal, sandpile and fragility sections.

Usage: python3 -I make_charts2.py <out_dir_with_results> <assets_dir>
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

SURFACE, TEXT, TEXT2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlecolor": TEXT, "axes.titlesize": 10.5,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})


def chart_lognormal(out, assets):
    ln = json.loads((out / "lognormal.json").read_text())
    d = pd.read_csv(out / "btc_daily_realized.csv", index_col=0)
    sig = d["sig"].values
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 4.0), gridspec_kw={"wspace": 0.28})
    lv = np.log(sig)
    bins = np.linspace(lv.min(), lv.max(), 45)
    a1.hist(lv, bins=bins, density=True, color=BLUE, alpha=0.85, edgecolor=SURFACE, linewidth=0.6,
            label="BTC days, 2019 to 2026")
    g = np.linspace(lv.min(), lv.max(), 300)
    a1.plot(g, stats.norm.pdf(g, lv.mean(), lv.std()), color=ORANGE, linewidth=2, label="Normal curve on log scale")
    ticks = [0.005, 0.01, 0.02, 0.04, 0.08, 0.16]
    a1.set_xticks(np.log(ticks))
    a1.set_xticklabels([f"{t * 100:g}%" for t in ticks])
    a1.set_xlabel("Daily realized volatility (log scale)")
    a1.set_ylabel("Density")
    m = ln["log_realized_vol"]
    a1.set_title("Daily volatility is close to log-normal")
    a1.text(0.98, 0.97, f"skew {m['skew']:.2f}\nexcess kurtosis {m['excess_kurtosis']:.2f}", transform=a1.transAxes,
            ha="right", va="top", fontsize=8, color=TEXT)
    a1.legend(loc="upper left", fontsize=7.5)

    sb = ln["share_beyond_k_sigma"]
    ks = [2, 3, 4, 5]
    floor = 3e-7
    raw = [sb[str(k)]["raw"] for k in ks]
    std = [sb[str(k)]["vol_standardized"] for k in ks]
    nrm = [sb[str(k)]["normal"] for k in ks]
    a2.semilogy(ks, raw, "o-", color=RED, linewidth=2, ms=6, label="Raw daily returns")
    a2.semilogy(ks, [max(v, floor) for v in std], "o-", color=BLUE, linewidth=2, ms=6,
                label="Returns ÷ that day's volatility")
    a2.semilogy(ks, nrm, "--", color=TEXT2, linewidth=1.6, label="Normal curve")
    for k, v in zip(ks, std):
        if v == 0:
            a2.annotate("none", (k, floor), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8, color=BLUE)
    a2.set_ylim(floor * 0.6, 0.2)
    a2.set_xticks(ks)
    a2.set_xticklabels([f"{k}σ" for k in ks])
    a2.set_xlabel("Move bigger than")
    a2.set_ylabel("Share of days")
    a2.set_title("Divide by that day's volatility: tails vanish")
    a2.legend(loc="lower left", fontsize=7.5)
    fig.text(0.01, 0.005, f"{ln['sample']['days']:,} full days of Bitstamp 5-minute data, {ln['sample']['from']} to {ln['sample']['to']}. "
             "Realized volatility = square root of the day's summed squared 5-minute returns.", fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.9, bottom=0.2)
    fig.savefig(assets / "lognormal.png", dpi=160)
    plt.close(fig)


def chart_sandpile(out, assets):
    sp = json.loads((out / "sandpile.json").read_text())
    h = sp["E1"]["hist"]
    edges, counts = np.array(h["edges"], float), np.array(h["counts"], float)
    centers = np.sqrt(edges[:-1] * edges[1:])
    dens = counts / np.diff(edges) / counts.sum()
    keep = dens > 0
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 4.0), gridspec_kw={"wspace": 0.28})
    a1.loglog(centers[keep], dens[keep], "o", ms=5, color=TEXT, mec=SURFACE, mew=1, label="Avalanches, 64×64 pile")
    tau = sp["E1"]["tau_fit_5_to_2000"]
    xx = np.logspace(np.log10(5), np.log10(2000), 50)
    ref = dens[keep][np.argmin(np.abs(centers[keep] - 30))] * (xx / 30) ** (-tau)
    a1.loglog(xx, ref, color=ORANGE, linewidth=2, label=f"Power law, slope −{tau:.2f}")
    a1.set_xlabel("Avalanche size (cells toppled)")
    a1.set_ylabel("Share per size")
    a1.set_title("One grain, avalanches of every size")
    a1.text(0.98, 0.97, f"{sp['E1']['share_no_avalanche'] * 100:.0f}% of grains: no avalanche\nbiggest: {sp['E1']['max']:,} cells",
            transform=a1.transAxes, ha="right", va="top", fontsize=8, color=TEXT)
    a1.legend(loc="lower left", fontsize=7.5)
    e3 = sp["E3"]
    x = [r["mean_height"] for r in e3]
    y = [r["mean_damage_per_grain"] for r in e3]
    a2.semilogy(x, y, "o-", color=RED, linewidth=2, ms=6)
    for r in e3:
        if r["mean_height"] in (1.0, 2.0, 2.125, 2.2):
            v = r["mean_damage_per_grain"]
            lab = f"{v:.2f}" if v < 1 else (f"{v:.1f}" if v < 10 else f"{v:,.0f}")
            a2.annotate(lab, (r["mean_height"], v), xytext=(8, -3), textcoords="offset points", ha="left", fontsize=8, color=TEXT)
    a2.axvline(2.1, color=TEXT2, linewidth=0.8, linestyle=":")
    a2.annotate("where a slowly fed pile\nsettles (mean height 2.1)", (2.1, 0.08), xytext=(-8, 0), textcoords="offset points",
                ha="right", fontsize=7.5, color=TEXT2)
    a2.set_xlabel("How loaded the pile is (mean grains per cell)")
    a2.set_ylabel("Cells toppled by one added grain (mean)")
    a2.set_title("Same grain, far more damage near the edge")
    fig.text(0.01, 0.005, "Bak-Tang-Wiesenfeld sandpile, our run. Left: 200,000 grains in the self-organized critical state. "
             "Right: random piles at each load, 1,800 test drops per point.", fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.2)
    fig.savefig(assets / "sandpile.png", dpi=160)
    plt.close(fig)


def chart_fragility(out, assets):
    g = pd.read_csv(out / "fragility_daily.csv", index_col=0, parse_dates=True)
    periods = {"2019 to 2022": g[g.index < "2023-01-01"], "2023 to 2026": g[g.index >= "2023-01-01"]}

    def by_q(d, fn):
        q = pd.qcut(d.vol7, 5, labels=False)
        return [fn(d[q == k]) for k in range(5)]
    surprise = lambda s: 100 * (s.dmg > 2).mean()  # noqa: E731
    crash = lambda s: 100 * s.crash10.mean()  # noqa: E731
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 4.0), gridspec_kw={"wspace": 0.28})
    xs = np.arange(1, 6)
    for ax, fn, title, ylab in ((a1, surprise, "Surprises beyond volatility come out of calm weeks",
                                 "Next week's biggest move > 2× what volatility implied (%)"),
                                (a2, crash, "Plain crash odds rise with volatility",
                                 "Next week had a 10% fall (%)")):
        allv = by_q(g, fn)
        ax.bar(xs, allv, color=BLUE if ax is a1 else RED, width=0.62, alpha=0.9, label="All years")
        per = [by_q(d, fn) for d in periods.values()]
        for (name, d), mk, dx, pv in zip(periods.items(), ("o", "s"), (-0.16, 0.16), per):
            ax.plot(xs + dx, pv, mk, ms=5, color=TEXT, mfc=SURFACE, mew=1.2, linestyle="none", label=name)
        for i, v in enumerate(allv):
            top = max(v, per[0][i], per[1][i])
            ax.text(xs[i], top + 1.4, f"{v:.0f}%", ha="center", fontsize=8.5, color=TEXT, fontweight="bold")
        ax.set_xticks(xs)
        ax.set_xticklabels(["Calmest\nfifth", "2", "3", "4", "Wildest\nfifth"])
        ax.set_xlabel("This week's volatility")
        ax.set_ylabel(ylab, fontsize=8)
        ax.set_title(title)
        ax.set_ylim(0, 42)
        ax.legend(loc="upper right" if ax is a1 else "upper left", fontsize=7.5)
    fig.text(0.01, 0.005, f"BTC, {len(g):,} days, Feb 2019 to Nov 2026 (Bitstamp 1-minute data). Each day starts a 7-day window; volatility\n"
             "is from the 7 days before. Bars: all years; markers: each period. Windows overlap, so the real sample is smaller.", fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.25)
    fig.savefig(assets / "fragility.png", dpi=160)
    plt.close(fig)


def main():
    out, assets = Path(sys.argv[1]), Path(sys.argv[2])
    chart_lognormal(out, assets)
    chart_sandpile(out, assets)
    chart_fragility(out, assets)
    print("ok")


if __name__ == "__main__":
    main()
