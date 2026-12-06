# Aerodynamic analysis of a sounding rocket (SU2)

CFD of a sounding-rocket configuration from subsonic to supersonic flight: drag, lift, pitching moment and static stability, a mesh-independence study, one fin-sweep study and validation. Everything runs from the terminal; ParaView and OpenRocket are optional.

## Pipeline
```
handcalc.py  ->  make_mesh.py (Gmsh)  ->  sweep.py (SU2)  ->  check_run.py / postprocess.py / visualize.py
 reference       geometry + mesh          many cases           convergence, plots, stability, figures
 numbers         rocket_*.su2             results_*.csv        validate.py / fin_study.py
```

## Folders
Code and notes live in the numbered folders; **everything the scripts generate goes to `07_results/`**.
| Folder | Contents |
|---|---|
| `01_notes/` | one note per session (`session_01` to `session_07`), glossary, email drafts, `run_matrix.xlsx` |
| `02_handcalc/` | `handcalc.py` (freestream, shocks, Barrowman), `validate.py` (CFD vs simple methods) |
| `03_geometry/` | `make_mesh.py`: Gmsh half-model, mesh levels, STEP export |
| `05_cases/` | `rocket_euler.cfg`, `rocket_rans.cfg`, `sweep.py`, `check_run.py`, `cfdtools.py` |
| `06_analysis/` | `postprocess.py`, `collect_mesh_study.py`, `fin_study.py`, `visualize.py` |
| `08_report/` | the report (copy final figures here) |
| `07_results/meshes/` | generated `.su2` meshes, `.msh` copies and STEP files (git-ignored, back up) |
| `07_results/runs/` | one folder per SU2 case, e.g. `M2_a4_medium/` (config, log, history, flow files; git-ignored) |
| `07_results/tables/` | `results_<tag>.csv`, `mesh_study.csv`, `stability.csv`, `fin_study.csv`, `handcalc_freestream.csv` (tracked) |
| `07_results/figures/` | plots; per-run pictures in `07_results/figures/<run name>/` (tracked) |
| root | `pipeline.sh`, `setup_check.sh`, `migrate_to_new_layout.sh` (one-time), `requirements.txt`, `logbook.md` |

All scripts can be run from the repo root; they find their files from their own location.

## Setup (once per machine)
```
python3 -m venv .venv
source .venv/bin/activate              # run this in every new terminal window
pip install -r requirements.txt
export PATH=$PATH:/Applications/SU2/bin   # if `which SU2_CFD` finds nothing
bash setup_check.sh                    # prints machine info and checks the tools
```
Needed: Python 3.9 or newer, SU2 (tested with v8.4.0; v8.5.0 on the school Mac), Git. Optional: ParaView (3D views), OpenRocket (an independent CP check).

## Run it
Each step has a session note in `01_notes/` with the theory, the expected output and troubleshooting. From the repo root:
```
bash pipeline.sh handcalc      # reference numbers
bash pipeline.sh smoke         # coarse mesh + one run + convergence check (session 1)
bash pipeline.sh mesh-study    # coarse / medium / fine at the same time (session 2)
bash pipeline.sh mach-sweep    # CD vs Mach on the medium mesh (session 3)
bash pipeline.sh aoa-sweep     # AoA runs for lift, moment, stability (session 4)
bash pipeline.sh analyse       # convergence verdicts + plots + 07_results/tables/stability.csv
bash pipeline.sh visualize     # Mach / Cp pictures for every run (session 5)
bash pipeline.sh fin-study     # 20 and 40 degree sweep meshes and runs (session 6)
bash pipeline.sh matrix        # the whole Mach x AoA x fin-sweep matrix in one go (48 cases)
bash pipeline.sh validate      # Euler + friction drag estimate, Barrowman comparison
bash pipeline.sh all           # everything, in order (long)
```
Settings are environment variables, for example `JOBS=8 MACHS="0.3 0.8 1.05 2.0" AOAS="0 4" bash pipeline.sh mach-sweep`; `ITER=100` gives a quick plumbing test; `SU2=/full/path/SU2_CFD` if it is not on your PATH.

### The 48-case matrix in one go
```
JOBS=8 bash pipeline.sh matrix
```
Runs Mach 0.3, 0.8, 1.05, 2.0 x AoA 0, 2, 4, 6 x fin sweep 20, 30, 40 degrees on the medium mesh (4 x 4 x 3 = 48 cases), with `JOBS` cases running at the same time from one queue. It builds the 20 and 40 degree meshes if they are missing, then prints a summary (how many cases converged, partly converged, did not converge, or have no result), writes the per-case list to `07_results/tables/matrix_convergence.txt`, and runs `postprocess.py` and `fin_study.py`.
- Finished cases are skipped, so after an interruption or a crash just run the same command again.
- The 30 degree baseline writes `results_medium.csv`; the others write `results_medium_sw20.csv` and `results_medium_sw40.csv`.
- Check first: `MATRIX_LEVEL=coarse DRY_RUN=1 bash pipeline.sh matrix` only writes the 48 configs; `MATRIX_LEVEL=coarse ITER=20 bash pipeline.sh matrix` runs the whole chain on the coarse mesh in minutes.
- Change the matrix with `MATRIX_MACHS`, `MATRIX_AOAS`, `MATRIX_SWEEPS`.
- Lift and moment slopes come from a straight-line fit through all angles up to `--aoa-max` (default 6 degrees); `stability.csv` and `fin_study.csv` list how many angles were used and how nonlinear CL(alpha) was.
- Time: measure one case first (`ITER=3000`, M = 2, AoA = 0, medium mesh) and budget cases x time / JOBS x about 1.3. The M = 1.05 cases converge slowest and may end as `partly` or `no`.

Without the helper, the same steps by hand (from the repo root):
```
python3 03_geometry/make_mesh.py --level medium
python3 05_cases/sweep.py --mesh 07_results/meshes/rocket_medium_sw30.su2 --tag medium --mach 0.3 0.8 1.05 2.0 --aoa 0 4 --jobs 8
python3 05_cases/check_run.py 07_results/runs/*_medium --plot
python3 06_analysis/postprocess.py
```

## Model summary (my choices, not requirements; change them in the files named)
| Item | Value | Where |
|---|---|---|
| Diameter, length | D = 0.1 m, L = 1.2 m | `make_mesh.py`, `handcalc.py` |
| Nose | von Karman, 0.3 m | same |
| Fins | 4, root 0.15, tip 0.05, semi-span 0.1, thickness 3 mm, 30 deg sweep, X layout | same |
| Atmosphere | sea-level ISA | the config |
| Reference area, length | A_ref = pi D^2 / 4 (half of it in the half-model config: 0.00392699), L_ref = D | `rocket_euler.cfg` |
| CG | 0.72 m from the nose (placeholder) | `REF_ORIGIN_MOMENT_X`, `--cg` |
Changing a value means editing it in all of these files so they stay consistent.

## Findings from testing with the real solver (read these first)
- `history.csv` has no CD, CL or CMy unless the config says `HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF )` (it does now).
- Euler drag at subsonic speed is about zero (d'Alembert's paradox); only shocks produce drag. Absolute drag needs friction: `validate.py` adds a flat-plate estimate, or use RANS on a prism-layer mesh (`rocket_rans.cfg`, syntax-checked only).
- At AoA = 0 the lift and moment are small but not zero (coarse mesh, flat-base wake). Slopes use AoA = 4 minus AoA = 0.
- The central JST scheme gave a large spurious drag at M = 0.3; the config uses Roe + MUSCL + Venkatakrishnan, which converges more slowly: the residual can stall around -3 to -4 while the forces are already steady (`check_run.py` judges both). Freezing the limiter early (`LIMITER_ITER`) made a test case diverge.
- In a short coarse-mesh test the CFD centre of pressure at M = 0.8 matched the Barrowman value (0.924 m, margin about 2.0 calibers); at M = 2.0 it moved forward (margin about 1.4 calibers). These runs were not fully converged, so check them on the medium mesh.
- Your SU2 build is single-core: use `--jobs` to run several cases at once.

## What is tested and what is not
Tested in a sandbox: mesh generation (all three levels and `--step`), `handcalc.py`, `sweep.py`, `check_run.py`, `postprocess.py`, `visualize.py` and an SU2 v8.4.0 run on the coarse mesh. Not tested: long converged runs on the medium and fine meshes, the transonic cases, the fin study end to end, and any RANS run. Expect to adjust things on your machine.

## Git
`07_results/meshes/` and `07_results/runs/` are git-ignored (large). `07_results/tables/` and `07_results/figures/` are tracked. Back up `07_results/meshes/` and `07_results/runs/` separately (cloud or USB).

## If you used the earlier layout
Upgrading from an earlier layout (`04_mesh/`, `05_cases/runs/`, `05_cases/results*.csv`, `06_results/`, or the intermediate `results/` and `07_report/` folders)? Unzip this package over your repo, then run `bash migrate_to_new_layout.sh` once from the repo root (`--dry-run` first lists what would move). It moves every existing mesh, run, table and figure into `07_results/`, `07_report/` into `08_report/`, and your `run_matrix.xlsx` into `01_notes/`; it never overwrites anything and keeps your `logbook.md`. Then commit with `git add -A && git commit`.
