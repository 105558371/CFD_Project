#!/usr/bin/env python3
"""
Make the flow-field pictures from a finished SU2 run, with Python only (no ParaView needed).

Reads (from the run folder): config.cfg, restart_flow.csv (all nodes), surface_flow.csv (rocket surface).
Writes into 07_results/figures/<run name>/ :
    mach_slice.png   Mach number on the symmetry plane (y = 0), zoomed on the rocket
    cp_slice.png     pressure coefficient on the same plane
    cp_vs_x.png      Cp along the top and bottom lines of the body
and prints the maximum Cp, the maximum Mach number, and a shock hint.

Usage (from the repo root):
    python3 06_analysis/visualize.py 07_results/runs/M0.8_a0_coarse
    python3 06_analysis/visualize.py <run folder> --xlim -0.3 2.0 --zlim -0.5 0.5
The pictures are for checking and for the report; ParaView gives nicer 3D views
(open flow.vtu and surface_flow.vtu from the run folder).
"""
import argparse
import math
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np

GAMMA = 1.4
ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "07_results" / "figures"
D, L, L_NOSE = 0.10, 1.20, 0.30


def read_cfg(path):
    cfg = {}
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\s*([A-Z_]+)\s*=\s*(.+?)\s*$", line)
        if m and not line.strip().startswith("%"):
            cfg[m.group(1)] = m.group(2)
    return cfg


def load_csv(path):
    """Read an SU2 csv with a quoted header into {name: np.array}."""
    with open(path) as f:
        header = [h.strip().strip('"') for h in f.readline().strip().split(",")]
    data = np.genfromtxt(path, delimiter=",", skip_header=1)
    return {h: data[:, i] for i, h in enumerate(header)}


def flow_vars(d, p_inf, q_inf):
    rho = d["Density"]
    mx, my, mz = d["Momentum_x"], d["Momentum_y"], d["Momentum_z"]
    e = d["Energy"]
    ke = 0.5 * (mx**2 + my**2 + mz**2) / rho
    p = (GAMMA - 1.0) * (e - ke)
    speed = np.sqrt(mx**2 + my**2 + mz**2) / rho
    a = np.sqrt(np.maximum(GAMMA * p / rho, 1e-12))
    return dict(p=p, mach=speed / a, cp=(p - p_inf) / q_inf)


def body_radius(x):
    x = np.asarray(x, float)
    r = np.where(x <= L_NOSE, 0.0, D / 2)
    nose = (x > 0) & (x <= L_NOSE)
    th = np.arccos(np.clip(1 - 2 * x[nose] / L_NOSE, -1, 1))
    r[nose] = (D / 2) / math.sqrt(math.pi) * np.sqrt(np.maximum(th - np.sin(2 * th) / 2, 0))
    r[(x < 0) | (x > L)] = 0.0
    return r


def plane_plot(x, z, field, name, label, out, xlim, zlim, levels):
    tri = mtri.Triangulation(x, z)
    cx = x[tri.triangles].mean(axis=1)
    cz = z[tri.triangles].mean(axis=1)
    tri.set_mask(np.abs(cz) < body_radius(cx) * 0.999)       # hide triangles inside the rocket
    fig, ax = plt.subplots(figsize=(10, 4.2))
    cs = ax.tricontourf(tri, field, levels=levels, cmap="viridis", extend="both")
    ax.fill_between([L_NOSE, L], -D / 2, D / 2, color="0.35")  # body (fins are off this plane)
    xs = np.linspace(0, L_NOSE, 100)
    ax.fill_between(xs, -body_radius(xs), body_radius(xs), color="0.35")
    ax.set_xlim(*xlim); ax.set_ylim(*zlim); ax.set_aspect("equal")
    ax.set_xlabel("x (m)"); ax.set_ylabel("z (m)"); ax.set_title(f"{name} on the symmetry plane")
    fig.colorbar(cs, ax=ax, label=label, shrink=0.8)
    fig.tight_layout(); fig.savefig(out, dpi=180); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", help="SU2 run folder")
    ap.add_argument("--xlim", type=float, nargs=2, default=[-0.4, 2.0])
    ap.add_argument("--zlim", type=float, nargs=2, default=[-0.5, 0.5])
    args = ap.parse_args()
    run = Path(args.run)
    out_dir = FIGS / run.name
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = read_cfg(run / "config.cfg")
    mach = float(cfg["MACH_NUMBER"]); aoa = float(cfg.get("AOA", 0))
    t_inf = float(cfg["FREESTREAM_TEMPERATURE"])
    if "FREESTREAM_PRESSURE" in cfg:
        p_inf = float(cfg["FREESTREAM_PRESSURE"])
    else:   # RANS config: sea-level ISA density, so p = rho R T
        p_inf = 1.225 * 287.058 * t_inf
    a_inf = math.sqrt(GAMMA * 287.058 * t_inf)
    q_inf = 0.5 * GAMMA * p_inf * mach**2          # = 0.5 rho V^2
    print(f"{run.name}: M={mach:g}, AoA={aoa:g} deg")

    vol = load_csv(run / "restart_flow.csv")
    fv = flow_vars(vol, p_inf, q_inf)
    on_plane = np.abs(vol["y"]) < 1e-9
    x, z = vol["x"][on_plane], vol["z"][on_plane]
    print(f"  {on_plane.sum()} nodes on the y = 0 plane; max Mach in the domain = {fv['mach'].max():.3f}")

    mach_levels = np.linspace(0, max(1.2, math.ceil(fv["mach"].max() * 10) / 10), 25)
    plane_plot(x, z, fv["mach"][on_plane], "Mach number", "Mach", out_dir / "mach_slice.png",
               args.xlim, args.zlim, mach_levels)
    cp_lim = (-1.0, 1.2)
    plane_plot(x, z, np.clip(fv["cp"][on_plane], *cp_lim), "Pressure coefficient", "Cp",
               out_dir / "cp_slice.png", args.xlim, args.zlim, np.linspace(*cp_lim, 25))

    surf = load_csv(run / "surface_flow.csv")
    sv = flow_vars(surf, p_inf, q_inf)
    line = np.abs(surf["y"]) < 1e-9
    fig, ax = plt.subplots(figsize=(7, 4))
    for sign, lab in ((+1, "z > 0 (top)"), (-1, "z < 0 (bottom)")):
        sel = line & (np.sign(surf["z"]) == sign)
        o = np.argsort(surf["x"][sel])
        ax.plot(surf["x"][sel][o], sv["cp"][sel][o], ".-", ms=3, label=lab)
    ax.invert_yaxis(); ax.grid(alpha=0.3); ax.legend()
    ax.set_xlabel("x (m)"); ax.set_ylabel("Cp"); ax.set_title("Surface pressure coefficient (pitch plane)")
    fig.tight_layout(); fig.savefig(out_dir / "cp_vs_x.png", dpi=180); plt.close(fig)

    nose = np.argmin(surf["x"] + 1e3 * (~line))
    f = 1 + 0.5 * (GAMMA - 1) * mach**2
    cp0 = (f ** (GAMMA / (GAMMA - 1)) - 1) / (0.5 * GAMMA * mach**2) if mach < 1 else float("nan")
    imax = int(np.argmax(sv["cp"]))
    if mach < 1:
        print(f"  isentropic stagnation Cp = {cp0:.3f}")
    else:
        print("  supersonic: a bow shock changes the stagnation value")
    print(f"  Cp at the nose-tip node = {sv['cp'][nose]:.3f} (one node at a sharp tip: under-resolved on coarse meshes)")
    print(f"  maximum Cp on the surface = {sv['cp'][imax]:.3f} at x = {surf['x'][imax]:.3f} m "
          f"(a leading edge or the nose; it should approach the stagnation value as the mesh is refined)")
    mmax = sv["mach"].max()
    if mmax < 1.0:
        print(f"  max Mach on the rocket surface = {mmax:.3f}: below 1, so no shock; an Euler run then gives CD close to zero")
    else:
        print(f"  max Mach on the rocket surface = {mmax:.3f}: supersonic flow on the body, look for a shock in mach_slice.png")
    print(f"  wrote mach_slice.png, cp_slice.png, cp_vs_x.png in {out_dir}")


if __name__ == "__main__":
    main()
