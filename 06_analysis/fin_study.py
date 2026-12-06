#!/usr/bin/env python3
"""
Fin sweep study: effect of leading-edge sweep on CD and static margin.

Prerequisite (from the repo root), one mesh and one tag per sweep angle, same mesh level:
    python3 03_geometry/make_mesh.py --level medium --sweep 20
    python3 05_cases/sweep.py --mesh 07_results/meshes/rocket_medium_sw20.su2 --tag medium_sw20 --mach 0.8 2.0 --aoa 0 4 --jobs 8
    (repeat for 40; the baseline 30 deg comes from 07_results/tables/results_medium.csv)
Then:
    python3 06_analysis/fin_study.py --cg 0.72
Outputs 07_results/tables/fin_study.csv, 07_results/figures/fin_cd_vs_sweep.png and fin_margin_vs_sweep.png
"""
import argparse
import glob
import math
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from postprocess import fit_slopes

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "07_results" / "tables"
FIGS = ROOT / "07_results" / "figures"


def load():
    frames = []
    base = TABLES / "results_medium.csv"
    if base.exists():
        d = pd.read_csv(base); d["sweep"] = 30.0; frames.append(d)
    for p in glob.glob(str(TABLES / "results_medium_sw*.csv")):
        sw = float(re.search(r"sw([0-9.]+)\.csv$", p).group(1))
        d = pd.read_csv(p); d["sweep"] = sw; frames.append(d)
    if not frames:
        raise SystemExit("no results_medium*.csv files found in 07_results/tables")
    df = pd.concat(frames, ignore_index=True)
    for n in ("CD", "CL", "CMy"):
        if f"{n}_mean" in df.columns:
            df[n] = df[f"{n}_mean"]
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cg", type=float, default=0.72)
    ap.add_argument("--lref", type=float, default=0.1)
    ap.add_argument("--aoa-max", type=float, default=6.0, help="largest angle (deg) used for the slope fit")
    args = ap.parse_args()
    df = load()

    rows = []
    for (mach, sweep), g in df.groupby(["mach", "sweep"]):
        a0 = g[g.aoa == 0]
        row = dict(mach=mach, sweep=sweep, CD0=a0.CD.iloc[0] if not a0.empty else float("nan"))
        fit = fit_slopes(g, args.cg, args.lref, args.aoa_max)
        if fit:
            row.update(CLalpha=fit["CLalpha_per_rad"], Cmalpha=fit["Cmalpha_per_rad"], x_cp=fit["x_cp"],
                       margin_cal=fit["static_margin_cal"], n_angles=fit["n_angles"],
                       cl_nonlinearity=fit["cl_nonlinearity"])
        rows.append(row)
    out = pd.DataFrame(rows).sort_values(["mach", "sweep"])
    FIGS.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLES / "fin_study.csv", index=False)
    print(out.to_string(index=False))

    for col, fname, ylab in (("CD0", "fin_cd_vs_sweep.png", "$C_D$ (AoA = 0)"),
                              ("margin_cal", "fin_margin_vs_sweep.png", "static margin (calibers)")):
        if col not in out:
            continue
        plt.figure(figsize=(6, 4))
        for m, g in out.groupby("mach"):
            plt.plot(g.sweep, g[col], "o-", label=f"M={m:g}")
        plt.xlabel("fin leading-edge sweep (deg)"); plt.ylabel(ylab)
        plt.grid(alpha=0.3); plt.legend(); plt.tight_layout()
        plt.savefig(FIGS / fname, dpi=200); plt.close()
        print(f"wrote {FIGS / fname}")


if __name__ == "__main__":
    main()
