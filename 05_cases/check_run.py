#!/usr/bin/env python3
"""
Check one SU2 run (or many) for convergence, and optionally plot the history.

Usage (from 05_cases/):
    python3 check_run.py runs/M0.8_a0_sw30_coarse           # a run folder
    python3 check_run.py runs/*                               # all runs
    python3 check_run.py runs/M0.8_a0_sw30_coarse --plot     # also writes history.png

What it prints: iterations, how many orders of magnitude the density residual
fell, mean / spread of CD, CL, CMy over the last window, and a verdict.
Rule of thumb: the residual alone is not enough; CD must also flatten.
"""
import argparse
from pathlib import Path

from cfdtools import convergence, read_history


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="run folders (or history.csv files)")
    ap.add_argument("--plot", action="store_true", help="save history.png in each run folder")
    ap.add_argument("--window", type=int, default=None, help="iterations used for the averages")
    args = ap.parse_args()

    for r in args.runs:
        p = Path(r)
        hist_path = p if p.suffix == ".csv" else p / "history.csv"
        if not hist_path.exists():
            print(f"{r}: no history.csv")
            continue
        h = read_history(hist_path)
        rep = convergence(h, args.window)
        line = f"{p.name:34s} iters={rep['iters']:5d}  verdict={rep['verdict']:9s}"
        if "res_drop" in rep:
            line += f" res_drop={rep['res_drop']:.2f}"
        if "CD_mean" in rep:
            line += (f"  CD={rep['CD_mean']:.5f} (spread {rep['CD_spread']:.1e})"
                     f"  CL={rep.get('CL_mean', float('nan')):+.5f}  CMy={rep.get('CMy_mean', float('nan')):+.5f}")
        if "note" in rep:
            line += f"  [{rep['note']}]"
        print(line)

        if args.plot:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
            it = h.get("Inner_Iter", list(range(rep["iters"])))
            ax[0].plot(it, h["rms[Rho]"]); ax[0].set_title("density residual (log10)")
            for name in ("CD", "CL"):
                if name in h:
                    ax[1].plot(it, h[name], label=name)
            ax[1].set_title("CD, CL"); ax[1].legend()
            if "CMy" in h:
                ax[2].plot(it, h["CMy"]); ax[2].set_title("CMy")
            for a in ax:
                a.set_xlabel("iteration"); a.grid(alpha=0.3)
            plt.tight_layout()
            out = (hist_path.parent / "history.png")
            plt.savefig(out, dpi=150); plt.close()
            print(f"   wrote {out}")


if __name__ == "__main__":
    main()
