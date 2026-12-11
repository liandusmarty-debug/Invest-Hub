"""Charts for the InvestHub plan (light mode, reference palette from the dataviz skill).

Usage: python3 -I make_charts.py <out_dir_with_results> <assets_dir>
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
BLUE = "#257de0"     # series 1 / negative bubble pole
ORANGE = "#f47230"   # series 2
AQUA = "#00b894"     # series 3
RED = "#ec4647"      # positive bubble pole

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlecolor": TEXT, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})


def chart_btc_lppls(out, assets):
    ci = pd.read_csv(out / "btc_lppls_weekly.csv", index_col=0, parse_dates=True)
    p = pd.read_csv(out / "btc_daily.csv", index_col=0, parse_dates=True)["close"]
    p = p[p.index >= "2015-01-01"]
    study = json.loads((out / "btc_study.json").read_text())
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True,
                                   gridspec_kw={"height_ratios": [1.6, 1], "hspace": 0.12})
    ax1.semilogy(p.index, p.values, color=TEXT, linewidth=1.1)
    offsets = {"2021-04": (-6, 6, "right"), "2021-11": (6, 6, "left"), "2019-06": (-4, 6, "right"),
               "2020-02": (4, 6, "left")}
    for pk in study["peaks"]:
        d = pd.Timestamp(pk["peak_date"])
        dx, dy, ha = offsets.get(d.strftime("%Y-%m"), (0, 7, "center"))
        ax1.plot(d, pk["peak_price"], "o", ms=5, color=RED, mec=SURFACE, mew=1.5, zorder=5)
        ax1.annotate(d.strftime("%b %Y"), (d, pk["peak_price"]), xytext=(dx, dy), textcoords="offset points",
                     ha=ha, fontsize=8, color=TEXT2)
    ax1.set_ylabel("BTC price, USD (log)")
    ax1.set_title("BTC price and LPPLS bubble confidence, weekly, 2015 to 9 Dec 2026")
    ax2.fill_between(ci.index, 0, ci.ci_pos, step="mid", color=RED, alpha=0.85, linewidth=0, label="Up-bubble: crash risk")
    ax2.fill_between(ci.index, 0, -ci.ci_neg, step="mid", color=BLUE, alpha=0.85, linewidth=0, label="Down-bubble: capitulation")
    ax2.axhline(0, color=TEXT2, linewidth=0.6)
    ax2.set_ylabel("Share of windows")
    ax2.set_ylim(-0.8, 0.8)
    ax2.set_yticks([-0.5, -0.25, 0, 0.25, 0.5, 0.75])
    ax2.set_yticklabels(["0.5", "0.25", "0", "0.25", "0.5", "0.75"])
    ax2.legend(loc="lower right", fontsize=8, ncol=2, bbox_to_anchor=(1.0, 0.0))
    fig.text(0.01, 0.005, "Red dots: peaks followed by a 40%+ fall within a year. Confidence = share of 34 windows (60 to 720 days) with a\n"
             "qualifying LPPLS fit; filters after Shu and Zhu (2019), error bar scaled to volatility. A gauge, not a forecast.",
             fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.93, bottom=0.12)
    fig.savefig(assets / "btc_lppls.png", dpi=160)
    plt.close(fig)


def chart_tails(out, assets):
    p = pd.read_csv(out / "btc_daily.csv", index_col=0, parse_dates=True)["close"]
    r = np.log(p).diff().dropna()
    r = r[r.index >= "2015-01-01"]
    z = np.abs((r - r.mean()) / r.std())
    study = json.loads((out / "btc_study.json").read_text())
    nu = study["hill"]["abs_5pct"]
    zs = np.sort(z.values)[::-1]
    surv = np.arange(1, len(zs) + 1) / len(zs)
    grid = np.logspace(np.log10(0.5), np.log10(12), 200)
    p_norm = 2 * stats.norm.sf(grid)
    scale = np.sqrt(nu / (nu - 2))
    p_t = 2 * stats.t.sf(grid * scale, df=nu)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.loglog(zs, surv, ".", ms=3, color=BLUE, label="BTC daily moves, 2015 to 2026")
    ax.loglog(grid, p_norm, color=TEXT2, linewidth=2, linestyle="--", label="Normal curve (what most models assume)")
    ax.loglog(grid, p_t, color=ORANGE, linewidth=2, label=f"Power-law tail, Student-t with ν = {nu:.1f}")
    ax.set_ylim(1e-5, 1.2)
    ax.set_xlim(0.5, 14)
    ax.set_xlabel("Size of the day's move, in standard deviations (either direction)")
    ax.set_ylabel("Share of days at least this big")
    ax.set_title("How often BTC moves k standard deviations in a day")
    n = len(z)
    for k, txt_norm in ((4, "0.3"), (6, "0.00001")):
        cnt = int((z.values > k).sum())
        obs = cnt / n
        ax.annotate(f"Beyond {k}σ: {cnt} days seen;\nnormal curve expects {txt_norm}", (k, obs),
                    xytext=(10, 12), textcoords="offset points", fontsize=7.5, color=TEXT,
                    arrowprops=dict(arrowstyle="-", color=TEXT2, linewidth=0.6))
    ax.legend(loc="lower left", fontsize=8)
    fig.text(0.01, 0.005, f"{len(z):,} daily log returns (Bitstamp). Standard deviation from the full sample; tails estimated with the Hill method (top 5%).",
             fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.92, bottom=0.15)
    fig.savefig(assets / "btc_tails.png", dpi=160)
    plt.close(fig)


def chart_omori(out, assets):
    om = json.loads((out / "omori.json").read_text())
    mean_curve = np.load(out / "omori_mean_curve.npy")
    tau = np.arange(1, len(mean_curve) + 1)
    bt, be = np.array(om["binned"]["tau"]), np.array(om["binned"]["excess"])
    f = om["fit"]
    grid = np.logspace(0, np.log10(1440), 200)
    fit = np.exp(f["logK"] - f["p"] * np.log(grid + f["c_minutes"]))
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.loglog(tau, np.clip(mean_curve - 1, 1e-3, None), color=BLUE, alpha=0.25, linewidth=0.8, label="Minute by minute")
    ax.loglog(bt, be, "o", ms=5, color=BLUE, mec=SURFACE, mew=1.2, label="Averaged in log-spaced bins")
    ax.loglog(grid, fit, color=ORANGE, linewidth=2,
              label=f"Omori fit: excess ∝ 1/(t + {f['c_minutes']:.0f})^{f['p']:.2f}")
    for w, ylab in ((15, 0.012), (30, 0.034), (60, 0.012), (90, 0.034)):
        lvl = om["activity_vs_baseline_after_W_minutes"][str(w)]
        ax.axvline(w, color=GRID, linewidth=1, zorder=0)
        ax.annotate(f"wait {w} min:\n{lvl:.1f}× normal", (w, ylab), fontsize=7.5, color=TEXT2, ha="center",
                    bbox=dict(boxstyle="square,pad=0.15", fc=SURFACE, ec="none"))
    ax.set_ylim(0.01, 20)
    ax.set_xlim(1, 1440)
    ax.set_xlabel("Minutes after the shock")
    ax.set_ylabel("Excess activity (× normal, minus 1)")
    ax.set_title(f"How BTC simmers down after {om['events']} big 15-minute shocks, 2023 to 2026")
    ax.legend(loc="upper right", fontsize=8)
    fig.text(0.01, 0.005, "Shock = 15-minute move of 1.5%+ and 6+ times normal 15-minute noise, largest per day. Activity = |1-min return| / pre-shock day's average.\n"
             "The lift after about 1,000 minutes is the daily cycle: the same busy hours come round again the next day.",
             fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.92, bottom=0.17)
    fig.savefig(assets / "btc_omori.png", dpi=160)
    plt.close(fig)


def chart_spx(out, assets):
    d = pd.read_csv(out / "spx_monthly_lppls.csv", index_col=0, parse_dates=True)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 4.8), sharex=True,
                                   gridspec_kw={"height_ratios": [1.4, 1], "hspace": 0.12})
    ax1.semilogy(d.index, d.close, color=TEXT, linewidth=1.2)
    ax1.set_yticks([2000, 3000, 4000, 6000, 8000])
    ax1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax1.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    pk = d.close.idxmax()
    ax1.plot(pk, d.close.max(), "o", ms=5, color=RED, mec=SURFACE, mew=1.5)
    ax1.annotate(f"{pk.strftime('%b %Y')}, highest monthly average", (pk, d.close.max()), xytext=(-10, -4),
                 textcoords="offset points", ha="right", va="top", fontsize=8, color=TEXT2)
    ax1.set_ylabel("S&P 500 (log)")
    ax1.set_title("S&P 500 and LPPLS bubble confidence, monthly, 2015 to Dec 2026")
    ax2.fill_between(d.index, 0, d.ci_pos, step="mid", color=RED, alpha=0.85, linewidth=0)
    ax2.set_ylabel("Share of windows")
    ax2.set_ylim(0, 0.75)
    fig.text(0.01, 0.005, "Shiller monthly averages (smoother than daily closes). 25 windows of 24 to 120 months; unscaled 15% error bar. Coarse look only.",
             fontsize=7, color=TEXT2, va="bottom")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.92, bottom=0.11)
    fig.savefig(assets / "spx_lppls.png", dpi=160)
    plt.close(fig)


def main():
    out, assets = Path(sys.argv[1]), Path(sys.argv[2])
    assets.mkdir(parents=True, exist_ok=True)
    which = sys.argv[3:] or ["btc_lppls", "tails", "omori", "spx"]
    if "btc_lppls" in which:
        chart_btc_lppls(out, assets)
    if "tails" in which:
        chart_tails(out, assets)
    if "omori" in which:
        chart_omori(out, assets)
    if "spx" in which:
        chart_spx(out, assets)
    print("charts written to", assets)


if __name__ == "__main__":
    main()
