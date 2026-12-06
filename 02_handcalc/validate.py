#!/usr/bin/env python3
"""
Validation helpers: compare CFD with independent estimates.

1. Stability: CFD centre of pressure (from 07_results/tables/stability.csv) vs the Barrowman
   estimate in handcalc.py and, optionally, the value OpenRocket reports.
2. Viscous drag: the CD difference between a RANS and an Euler run at the same Mach
   should be close to a flat-plate skin-friction estimate (rough, order-of-magnitude check).

Usage (from the repo root; without --euler it uses 07_results/tables/results_medium.csv when it exists):
    python3 02_handcalc/validate.py --cg 0.72 --sweep 30 --openrocket-margin 2.1
    python3 02_handcalc/validate.py --euler 07_results/tables/results_medium.csv --rans 07_results/tables/results_rans.csv
Either part is skipped when its input files are missing.
"""
import argparse
import math
from pathlib import Path

import pandas as pd

import handcalc as hc

RESULTS = Path(__file__).resolve().parents[1] / "07_results" / "tables"


def wetted_area(sweep_deg):
    """Approximate wetted area (m^2): von Karman nose + cylinder + 4 thin fins (both faces)."""
    n = 400
    area_nose = 0.0
    r_prev, x_prev = 0.0, 0.0
    for i in range(1, n + 1):
        x = hc.L_NOSE * i / n
        theta = math.acos(1.0 - 2.0 * x / hc.L_NOSE)
        r = (hc.D / 2) / math.sqrt(math.pi) * math.sqrt(max(theta - math.sin(2 * theta) / 2, 0.0))
        ds = math.hypot(x - x_prev, r - r_prev)
        area_nose += 2 * math.pi * 0.5 * (r + r_prev) * ds
        r_prev, x_prev = r, x
    area_body = math.pi * hc.D * (hc.L - hc.L_NOSE)
    planform = 0.5 * (hc.FIN_ROOT + hc.FIN_TIP) * hc.FIN_SPAN
    area_fins = hc.N_FINS * 2 * planform
    return area_nose + area_body + area_fins


def cf_turbulent(re, mach):
    """Turbulent flat-plate skin-friction coefficient with a simple compressibility factor."""
    return 0.455 / (math.log10(re) ** 2.58) / (1 + 0.144 * mach**2) ** 0.65


def part_stability(args):
    f = RESULTS / "stability.csv"
    if not f.exists():
        print("(stability.csv not found: run 06_analysis/postprocess.py after the AoA runs)\n")
        return
    cfd = pd.read_csv(f)
    bar = hc.barrowman(args.sweep, args.cg)
    print("STABILITY: CFD vs Barrowman" + (" vs OpenRocket" if args.openrocket_margin else ""))
    print(f"Barrowman (low-speed): x_CP = {bar['xcp']:.3f} m, margin = {bar['margin_cal']:.2f} cal")
    if args.openrocket_margin is not None:
        print(f"OpenRocket           : margin = {args.openrocket_margin:.2f} cal")
    print(f"{'Mach':>6} {'CFD x_CP':>9} {'CFD margin':>11} {'diff vs Barrowman':>18}")
    for _, r in cfd.iterrows():
        print(f"{r.mach:6.2f} {r.x_cp:9.3f} {r.static_margin_cal:11.2f} {r.static_margin_cal - bar['margin_cal']:+18.2f}")
    print("Explain differences in the report: Barrowman assumes small angles, subsonic flow and no\n"
          "body lift; CFD includes compressibility, body effects and the real nose shape.\n")


def part_drag(args):
    have_e = args.euler and Path(args.euler).exists()
    have_r = args.rans and Path(args.rans).exists()
    if not have_e:
        print("(drag part skipped: give --euler results_*.csv, and optionally --rans)\n")
        return
    e = pd.read_csv(args.euler)
    if "CD_mean" in e:
        e["CD"] = e["CD_mean"]
    e0 = e[e.aoa == 0]
    a_ref = math.pi * hc.D**2 / 4
    s_wet = wetted_area(args.sweep)

    def friction(mach):
        return cf_turbulent(hc.freestream(mach)["Re_L"], mach) * s_wet / a_ref

    if have_r:
        r = pd.read_csv(args.rans)
        if "CD_mean" in r:
            r["CD"] = r["CD_mean"]
        m = e0.merge(r[r.aoa == 0], on="mach", suffixes=("_euler", "_rans"))
        print(f"VISCOUS DRAG: (RANS CD - Euler CD) vs flat-plate estimate; wetted area = {s_wet:.3f} m^2")
        print(f"{'Mach':>6} {'CD RANS-Euler':>14} {'CD friction est':>16}")
        for _, row in m.iterrows():
            print(f"{row.mach:6.2f} {row.CD_rans - row.CD_euler:14.4f} {friction(row.mach):16.4f}")
        print("Use this only as a rough sanity check, not an exact target.\n")
    else:
        print("DRAG ESTIMATE without RANS: Euler CD (pressure and wave drag) + flat-plate skin friction")
        print(f"wetted area = {s_wet:.3f} m^2")
        print(f"{'Mach':>6} {'CD Euler':>9} {'+ friction est':>15} {'= total est':>12}")
        for _, row in e0.sort_values("mach").iterrows():
            cf = friction(row.mach)
            print(f"{row.mach:6.2f} {row.CD:9.4f} {cf:15.4f} {row.CD + cf:12.4f}")
        print("Euler flow has no friction and no separation, so subsonic Euler CD is close to zero\n"
              "(d'Alembert paradox). The total above is an engineering estimate, not a CFD result:\n"
              "it still omits realistic base drag and fin-body interference. Say so in the report.\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cg", type=float, default=hc.XCG_DEFAULT)
    ap.add_argument("--sweep", type=float, default=30.0)
    ap.add_argument("--openrocket-margin", type=float, default=None, help="static margin (calibers) from OpenRocket")
    ap.add_argument("--euler", default=None)
    ap.add_argument("--rans", default=None)
    args = ap.parse_args()
    if not args.euler and (RESULTS / "results_medium.csv").exists():
        args.euler = str(RESULTS / "results_medium.csv")
    part_stability(args)
    part_drag(args)


if __name__ == "__main__":
    main()
