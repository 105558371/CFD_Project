# Aerodynamic analysis of a sounding rocket (SU2)

CFD of a sounding-rocket configuration from subsonic to supersonic flight: drag, lift, pitching moment and static stability, a mesh-independence study, one fin-sweep study and validation. Everything runs from the terminal; ParaView and OpenRocket are optional.

## Pipeline
```
handcalc.py  ->  make_mesh.py (Gmsh)  ->  sweep.py (SU2)  ->  check_run.py / postprocess.py / visualize.py
 reference       geometry + mesh          many cases           convergence, plots, stability, figures
 numbers         rocket_*.su2             results_*.csv        validate.py / fin_study.py
```

## Folders
| Folder | Contents |
|---|---|
| `01_notes/` | one note per session (`session_01` to `session_07`), glossary, email drafts |
| `02_handcalc/` | `handcalc.py` (freestream, shocks, Barrowman), `validate.py` (CFD vs simple methods) |
| `03_geometry/` | `make_mesh.py`: Gmsh half-model, mesh levels, STEP export |
| `04_mesh/` | generated `.su2` meshes (git-ignored) |
| `05_cases/` | `rocket_euler.cfg`, `rocket_rans.cfg`, `sweep.py`, `check_run.py`, `cfdtools.py`, `runs/` (git-ignored) |
| `06_results/` | `postprocess.py`, `collect_mesh_study.py`, `fin_study.py`, `visualize.py`, `run_matrix.xlsx`, figures |
| `07_report/` | report and figures |
| root | `pipeline.sh`, `setup_check.sh`, `requirements.txt`, `logbook.md` |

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
bash pipeline.sh analyse       # convergence verdicts + plots + stability.csv
bash pipeline.sh visualize     # Mach / Cp pictures for every run (session 5)
bash pipeline.sh fin-study     # 20 and 40 degree sweep meshes and runs (session 6)
bash pipeline.sh validate      # Euler + friction drag estimate, Barrowman comparison
bash pipeline.sh all           # everything, in order (long)
```
Settings are environment variables, for example `JOBS=8 MACHS="0.3 0.8 1.05 2.0" AOAS="0 4" bash pipeline.sh mach-sweep`; `ITER=100` gives a quick plumbing test; `SU2=/full/path/SU2_CFD` if it is not on your PATH.

Without the helper, the same steps by hand (from `05_cases/`):
```
python3 ../03_geometry/make_mesh.py --level medium
python3 sweep.py --mesh ../04_mesh/rocket_medium_sw30.su2 --tag medium --mach 0.3 0.8 1.05 2.0 --aoa 0 4 --jobs 8
python3 check_run.py runs/*_medium --plot
python3 ../06_results/postprocess.py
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
Meshes, `runs/` and large result files are git-ignored. Back up `04_mesh/` and `05_cases/results*.csv` separately (cloud or USB).
