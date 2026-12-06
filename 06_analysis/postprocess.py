#!/usr/bin/env python3
"""
Post-process SU2 sweep results.

Reads  07_results/tables/results_medium.csv   (from sweep.py: mach, aoa, CD, CL, CMy, ...)
Writes 07_results/figures/cd_vs_mach.png, 07_results/figures/cl_cm_vs_aoa.png, 07_results/tables/stability.csv
The mesh study is run by collect_mesh_study.py (columns of its table: level,cells,CD).

Usage:
    python3 06_analysis/postprocess.py --cg 0.72 --lref 0.1
"""
import argparse
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "07_results" / "tables"
FIGS = ROOT / "07_results" / "figures"
TABLES.mkdir(parents=True, exist_ok=True)
FIGS.mkdir(parents=True, exist_ok=True)


def fit_slopes(g, xcg, lref, aoa_max=6.0):
    """Lift and moment slopes from a straight-line fit through all angles 0 <= alpha <= aoa_max.
    g: rows of one Mach number (and one fin sweep) with columns aoa, CL, CMy.
    The fit has a free intercept, so a small non-zero CL or CMy at AoA = 0 (mesh noise)
    does not bias the slope. With only two angles this equals the old two-point slope.
    Returns None if fewer than two angles are available."""
    g = g[(g.aoa >= 0) & (g.aoa <= aoa_max)].sort_values("aoa")
    if g.aoa.nunique() < 2:
        return None
    alpha = np.radians(g.aoa.to_numpy(float))
    cl_a, cl_0 = np.polyfit(alpha, g.CL.to_numpy(float), 1)
    cm_a, _ = np.polyfit(alpha, g.CMy.to_numpy(float), 1)
    resid = g.CL.to_numpy(float) - (cl_a * alpha + cl_0)
    span = float(g.CL.max() - g.CL.min()) or 1.0
    # small-angle approximation CN ~ CL; sign: nose-up moment positive, stable means cm_a < 0
    xcp = xcg - cm_a / cl_a * lref if cl_a != 0 else float("nan")
    return dict(CLalpha_per_rad=cl_a, Cmalpha_per_rad=cm_a, x_cp=xcp,
                static_margin_cal=(xcp - xcg) / lref, n_angles=int(g.aoa.nunique()),
                aoa_max_used=float(g.aoa.max()), cl_nonlinearity=float(np.abs(resid).max() / span))


def plots_and_stability(path, xcg, lref, aoa_max=6.0):
    df = pd.read_csv(path)
    # use the window-averaged values written by sweep.py when they exist
    for name in ("CD", "CL", "CMy"):
        if f"{name}_mean" in df.columns:
            df[name] = df[f"{name}_mean"]
    if "verdict" in df.columns:
        bad = df[df.verdict == "no"]
        for _, r in bad.iterrows():
            print(f"WARNING: M={r.mach:g} AoA={r.aoa:g} did not converge; check its run folder before trusting it")
    df = df.sort_values(["aoa", "mach"])

    # CD vs Mach (alpha = 0 only)
    d0 = df[df.aoa == 0]
    if not d0.empty:
        plt.figure(figsize=(6, 4))
        plt.plot(d0.mach, d0.CD, "o-")
        plt.xlabel("Mach number")
        plt.ylabel("$C_D$")
        plt.title("Drag coefficient vs Mach (AoA = 0)")
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(FIGS / "cd_vs_mach.png", dpi=200)
        plt.close()

    # CL and CMy vs AoA, one line per Mach
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for m, g in df.groupby("mach"):
        g = g.sort_values("aoa")
        ax[0].plot(g.aoa, g.CL, "o-", label=f"M={m:g}")
        ax[1].plot(g.aoa, g.CMy, "o-", label=f"M={m:g}")
    ax[0].set_xlabel("AoA (deg)"); ax[0].set_ylabel("$C_L$")
    ax[1].set_xlabel("AoA (deg)"); ax[1].set_ylabel("$C_{m,y}$ (about CG)")
    for a in ax:
        a.grid(alpha=0.3); a.legend()
    plt.tight_layout()
    plt.savefig(FIGS / "cl_cm_vs_aoa.png", dpi=200)
    plt.close()

    # Stability: straight-line fit of CL(alpha) and CMy(alpha) through all angles up to aoa_max.
    # Sign convention: SU2 body-axis CMy is nose-up positive. For a statically stable
    # rocket dCm/dalpha < 0 and x_CP is aft of x_CG (checked against Barrowman in testing).
    rows = []
    for m, g in df.groupby("mach"):
        fit = fit_slopes(g, xcg, lref, aoa_max)
        if fit:
            rows.append(dict(mach=m, **fit))
    out = pd.DataFrame(rows)
    out.to_csv(TABLES / "stability.csv", index=False)
    print(out.to_string(index=False) if not out.empty else "Need at least two angles of attack per Mach number for stability.")


def mesh_study(path):
    df = pd.read_csv(path)
    order = {"coarse": 0, "medium": 1, "fine": 2}
    df = df.sort_values("level", key=lambda s: s.map(order)).reset_index(drop=True)
    cd = df.CD.tolist()
    n = df.cells.tolist()
    print(df.to_string(index=False))
    if len(df) == 3:
        # effective refinement ratio in 3D: r = (N_fine / N_coarse)^(1/3) per step
        r21 = (n[1] / n[0]) ** (1 / 3)
        r32 = (n[2] / n[1]) ** (1 / 3)
        e21, e32 = cd[1] - cd[0], cd[2] - cd[1]
        print(f"\nchange coarse->medium: {e21:+.5f} ({e21 / cd[1] * 100:+.2f}%)")
        print(f"change medium->fine  : {e32:+.5f} ({e32 / cd[2] * 100:+.2f}%)")
        if e21 * e32 > 0 and abs(e32) > 0 and abs(e21 / e32) > 1 and abs(r21 - r32) < 0.2:
            p = math.log(abs(e21 / e32)) / math.log((r21 + r32) / 2)
            cd_ext = cd[2] + e32 / (((r21 + r32) / 2) ** p - 1)
            print(f"observed order p = {p:.2f}, Richardson-extrapolated CD = {cd_ext:.5f}")
        else:
            print("Not monotonic or inconsistent ratios: report the changes, skip Richardson.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=None,
                    help="results CSV from sweep.py (default: 07_results/tables/results_medium.csv, then results.csv)")
    ap.add_argument("--cg", type=float, default=0.72)
    ap.add_argument("--lref", type=float, default=0.1)
    ap.add_argument("--aoa-max", type=float, default=6.0, help="largest angle (deg) used for the slope fit")
    ap.add_argument("--mesh-study", default=None)
    args = ap.parse_args()
    candidates = [Path(args.results)] if args.results else [TABLES / "results_medium.csv", TABLES / "results.csv"]
    found = [c for c in candidates if c.exists()]
    if found:
        plots_and_stability(found[0], args.cg, args.lref, args.aoa_max)
    else:
        print("No results file found yet; run sweep.py first.")
    if args.mesh_study:
        mesh_study(args.mesh_study)


if __name__ == "__main__":
    main()
