"""Command line: python3 -m investhub <command>

  refresh                      rebuild cards, regime tags and gate verdicts from results/
  gates                        print every IFF gate and its status
  card <csv> [--name NAME]     criticality card for any daily price CSV (Yahoo, Bloomberg, Sharenet)
  clock <minutes>              aftershock clock: activity after a wait, and waits for 3x / 2x / 1.5x
"""
import argparse
import json

from . import card, data, pipeline


def main(argv=None):
    ap = argparse.ArgumentParser(prog="investhub")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("refresh")
    sub.add_parser("gates")
    c = sub.add_parser("card")
    c.add_argument("csv")
    c.add_argument("--name", default=None)
    c.add_argument("--stock", action="store_true", help="252 trading days a year (default 365, crypto)")
    k = sub.add_parser("clock")
    k.add_argument("minutes", type=float)
    a = ap.parse_args(argv)
    if a.cmd == "refresh":
        st = pipeline.refresh()
        print(st["card_markdown"]["btc"])
        print()
        for g in st["gates"]:
            print(f"{g['status']:<10} {g['gate']}")
    elif a.cmd == "gates":
        st = json.loads((data.RESULTS / "investhub_state.json").read_text())
        for g in st["gates"]:
            print(f"{g['status']:<10} {g['gate']}\n           rule: {g['rule']}")
    elif a.cmd == "card":
        df = data.read_prices(a.csv, a.name)
        cd = card.build_card(df.close, a.name or df.attrs["name"], 252 if a.stock else 365)
        print(card.card_markdown(cd))
    elif a.cmd == "clock":
        st = json.loads((data.RESULTS / "investhub_state.json").read_text())
        import math

        import numpy as np
        tab = st["clock"]["table"]
        xs, ys = [math.log(m) for m, _ in tab], [v for _, v in tab]
        act = float(np.interp(math.log(max(a.minutes, 1)), xs, ys))
        print(f"Expected activity {a.minutes:.0f} minutes after a shock: {act:.2f}x a normal day")
        for lvl, m in st["clock"]["minutes_until"].items():
            print(f"  wait until expected activity is {float(lvl):.2f}x: {m:.0f} minutes")
        print("Paper mode only: the Omori stability gate failed; the proposed activity gate passed (needs sign-off).")


if __name__ == "__main__":
    main()
