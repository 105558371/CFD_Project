#!/usr/bin/env python3
"""
Mach / AoA sweep driver for SU2 (works for Euler and RANS configs).

Run from 05_cases/ (meshes live in ../04_mesh/):
    python3 sweep.py --mesh ../04_mesh/rocket_medium_sw30.su2 --tag medium \
        --mach 0.3 0.8 1.05 2.0 --aoa 0 4 --jobs 8
    python3 sweep.py ... --dry-run          # only write the configs
    python3 sweep.py ... --iter 300         # override ITER (quick tests)
    python3 sweep.py ... --chain            # restart each case from the previous one

Each case runs in runs/M<mach>_a<aoa>_<tag>/ and one row per case is appended to
results_<tag>.csv (or results.csv without --tag). Cases already in that file are
skipped, so you can stop and restart safely.

Your SU2 build is single-core, so --jobs N runs N cases at the same time.
"""
import argparse
import csv
import re
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cfdtools import convergence, read_history

COLUMNS = ["mach", "aoa", "CD", "CL", "CMy", "CD_mean", "CL_mean", "CMy_mean",
           "res_drop", "cd_rel_spread", "verdict", "iters", "runtime_s"]


def set_option(text, key, value):
    """Replace 'KEY= old' with 'KEY= value' (first match, line-anchored)."""
    pattern = re.compile(rf"^{key}\s*=.*$", re.MULTILINE)
    if not pattern.search(text):
        raise KeyError(f"{key} not found in base config")
    return pattern.sub(f"{key}= {value}", text, count=1)


def reynolds_per_metre(mach, t=288.15, rho=1.225):
    """Sea-level ISA Reynolds number per metre (Sutherland viscosity); used for RANS configs."""
    mu = 1.716e-5 * (t / 273.15) ** 1.5 * (273.15 + 110.4) / (t + 110.4)
    return rho * mach * (1.4 * 287.058 * t) ** 0.5 / mu


def case_name(mach, aoa):
    return f"M{mach:g}_a{aoa:g}"


def done_cases(results):
    if not results.exists():
        return set()
    with open(results, newline="") as f:
        return {(float(r["mach"]), float(r["aoa"])) for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mach", type=float, nargs="+", required=True)
    ap.add_argument("--aoa", type=float, nargs="+", default=[0.0])
    ap.add_argument("--mesh", default="rocket.su2", help="mesh file (copied into each run as rocket.su2)")
    ap.add_argument("--cfg", default="rocket_euler.cfg", help="base config file")
    ap.add_argument("--tag", default="", help="suffix for run folders and results file, e.g. medium")
    ap.add_argument("--iter", type=int, default=None, help="override ITER in the config")
    ap.add_argument("--jobs", type=int, default=1, help="cases to run at the same time (one core each)")
    ap.add_argument("--threads", type=int, default=1, help="OpenMP threads per case (SU2_CFD -t N)")
    ap.add_argument("--np", type=int, default=1, help="MPI processes (needs an MPI build of SU2)")
    ap.add_argument("--mpi", default="mpirun", help="MPI launcher")
    ap.add_argument("--su2", default="SU2_CFD", help="path/name of SU2_CFD")
    ap.add_argument("--chain", action="store_true", help="restart each case from the previous one")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    results = Path(f"results_{args.tag}.csv" if args.tag else "results.csv")
    base = Path(args.cfg).read_text()
    if args.iter:
        base = set_option(base, "ITER", args.iter)
    mesh = Path(args.mesh)
    if not mesh.exists():
        raise SystemExit(f"mesh not found: {mesh}")
    if args.jobs > 1 and args.chain:
        print("note: --chain is ignored when --jobs > 1 (cases run at the same time)")
        args.chain = False

    lock = threading.Lock()
    prev = {"restart": None}
    finished = done_cases(results)

    def prepare(mach, aoa):
        d = Path("runs") / (case_name(mach, aoa) + (f"_{args.tag}" if args.tag else ""))
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(mesh, d / "rocket.su2")
        cfg = set_option(base, "MACH_NUMBER", mach)
        cfg = set_option(cfg, "AOA", aoa)
        if re.search(r"^REYNOLDS_NUMBER\s*=", cfg, re.MULTILINE):   # RANS configs only
            cfg = set_option(cfg, "REYNOLDS_NUMBER", f"{reynolds_per_metre(mach):.6g}")
        if args.chain and prev["restart"] and prev["restart"].exists():
            shutil.copy(prev["restart"], d / "solution_flow.dat")
            cfg = set_option(cfg, "RESTART_SOL", "YES")
        (d / "config.cfg").write_text(cfg)
        return d

    def run_one(mach, aoa, d):
        cmd = [args.su2] + (["-t", str(args.threads)] if args.threads > 1 else []) + ["config.cfg"]
        if args.np > 1:
            cmd = [args.mpi, "-n", str(args.np)] + cmd
        print(f"running {case_name(mach, aoa)}: {' '.join(cmd)}", flush=True)
        t0 = time.time()
        with open(d / "log.txt", "w") as log:
            rc = subprocess.run(cmd, cwd=d, stdout=log, stderr=subprocess.STDOUT).returncode
        runtime = time.time() - t0
        if rc != 0:
            print(f"  {case_name(mach, aoa)}: SU2 exited with code {rc}; see {d}/log.txt", flush=True)
            return
        try:
            rep = convergence(read_history(d / "history.csv"))
            row = {"mach": mach, "aoa": aoa, "CD": rep.get("CD_last"), "CL": rep.get("CL_last"),
                   "CMy": rep.get("CMy_last"), "CD_mean": rep.get("CD_mean"), "CL_mean": rep.get("CL_mean"),
                   "CMy_mean": rep.get("CMy_mean"), "res_drop": rep.get("res_drop"),
                   "cd_rel_spread": rep.get("cd_rel_spread"), "verdict": rep["verdict"],
                   "iters": rep["iters"], "runtime_s": round(runtime, 1)}
            with lock:
                new = not results.exists()
                with open(results, "a", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=COLUMNS)
                    if new:
                        w.writeheader()
                    w.writerow(row)
            print(f"  {case_name(mach, aoa)}: {rep['verdict']}  CD={rep.get('CD_mean')}  "
                  f"CL={rep.get('CL_mean')}  CMy={rep.get('CMy_mean')}  ({runtime / 60:.1f} min)", flush=True)
        except Exception as e:
            print(f"  {case_name(mach, aoa)}: could not read history.csv: {e}", flush=True)
        prev["restart"] = d / "restart_flow.dat"

    todo = []
    for aoa in args.aoa:
        for mach in sorted(args.mach):
            if (mach, aoa) in finished:
                print(f"skip {case_name(mach, aoa)} (already in {results})")
            else:
                todo.append((mach, aoa))

    if args.dry_run:
        for mach, aoa in todo:
            print(f"wrote {prepare(mach, aoa)}/config.cfg")
    elif args.jobs > 1:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(run_one, m, a, prepare(m, a)) for m, a in todo]
            for f in futures:
                f.result()
    else:
        for mach, aoa in todo:
            run_one(mach, aoa, prepare(mach, aoa))

    if results.exists():
        print(f"\nResults in {results}")


if __name__ == "__main__":
    main()
