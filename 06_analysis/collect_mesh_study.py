#!/usr/bin/env python3
"""
Build the mesh-study table from the coarse / medium / fine sweep results and analyse it.

Prerequisite (from the repo root): run the same case on each mesh with matching tags, e.g.
    python3 05_cases/sweep.py --mesh 07_results/meshes/rocket_coarse_sw30.su2 --tag coarse --mach 2.0 --aoa 0
    python3 05_cases/sweep.py --mesh 07_results/meshes/rocket_medium_sw30.su2 --tag medium --mach 2.0 --aoa 0
    python3 05_cases/sweep.py --mesh 07_results/meshes/rocket_fine_sw30.su2   --tag fine   --mach 2.0 --aoa 0
Then:
    python3 06_analysis/collect_mesh_study.py --mach 2.0 --aoa 0
Output: 07_results/tables/mesh_study.csv (level, cells, CD) and the change / Richardson analysis.
"""
import argparse
import csv
import re
from pathlib import Path

from postprocess import mesh_study

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "07_results" / "tables"
MESHES = ROOT / "07_results" / "meshes"


def count_cells(mesh_path):
    with open(mesh_path) as f:
        for line in f:
            m = re.match(r"\s*NELEM\s*=\s*(\d+)", line)
            if m:
                return int(m.group(1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mach", type=float, default=2.0)
    ap.add_argument("--aoa", type=float, default=0.0)
    ap.add_argument("--sweep", type=float, default=30.0)
    args = ap.parse_args()

    rows = []
    for level in ("coarse", "medium", "fine"):
        res = TABLES / f"results_{level}.csv"
        mesh = MESHES / f"rocket_{level}_sw{args.sweep:g}.su2"
        if not res.exists():
            print(f"missing {res.name}: run the {level} case first")
            continue
        with open(res, newline="") as f:
            match = [r for r in csv.DictReader(f)
                     if abs(float(r["mach"]) - args.mach) < 1e-9 and abs(float(r["aoa"]) - args.aoa) < 1e-9]
        if not match:
            print(f"{res.name}: no case at M={args.mach:g}, AoA={args.aoa:g}")
            continue
        r = match[0]
        cd = float(r.get("CD_mean") or r["CD"])
        rows.append((level, count_cells(mesh), cd, r.get("verdict", "")))
        if r.get("verdict") == "no":
            print(f"WARNING: {level} run did not converge; its CD is not reliable")

    if len(rows) < 2:
        raise SystemExit("need at least two levels to compare")
    TABLES.mkdir(parents=True, exist_ok=True)
    out = TABLES / "mesh_study.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["level", "cells", "CD"])
        for level, cells, cd, _ in rows:
            w.writerow([level, cells, cd])
    print(f"wrote {out}\n")
    mesh_study(out)


if __name__ == "__main__":
    main()
