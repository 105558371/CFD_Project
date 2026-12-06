# Session 6: fin-sweep study and validation

**Goal:** one clean engineering study (fin sweep) and a validation section with honest limits.
**Time:** about 4 hours; the runs take most of it.
**Gantt / brief:** the parametric-study and validation tasks; brief steps 8 and 9.

## What you learn this session
How to change one design parameter and read its effect; how to validate CFD against simpler methods.

## Steps

### 1. Predict (10 min)
Will more sweep reduce drag at M = 2.0? Will it make the static margin larger or smaller? (Compare the Barrowman numbers from Session 1: 1.96, 2.04, 2.10, 2.15 calibers at 20, 30, 40, 50 degrees.)

### 2. Run the fin study
```
bash pipeline.sh fin-study
```
Builds the 20 and 40 degree meshes, runs M = 0.8 and 2.0 at AoA = 0 and 4 for each (the 30 degree baseline comes from `07_results/tables/results_medium.csv`), then calls `fin_study.py`.
- **Why:** changing one parameter and keeping everything else fixed isolates its effect. The fin root chord, tip chord and span stay the same; only the tip moves aft.
- **Where in code:** `--sweep` in `make_mesh.py`; `fin_study.py`.
- **Note on 50 degrees:** with a fixed tip chord the tip trailing edge extends behind the base; the mesh script warns you. Add it only if you accept that geometry.

### 3. Read the study
`fin_study.py` prints a table and writes `07_results/figures/fin_cd_vs_sweep.png`, `07_results/figures/fin_margin_vs_sweep.png` and `07_results/tables/fin_study.csv`. Write one paragraph on the effect on CD, CLalpha, x_CP and the margin, and whether the differences are larger than your noise floor from Session 2.

### 4. Validation
```
python3 02_handcalc/validate.py --cg 0.72 --sweep 30 --openrocket-margin <value>
```
Collect in the report: CFD against Barrowman and OpenRocket (CP and margin), and the Euler-plus-friction drag estimate against any published or handbook drag data you can cite. State the limits of each method.
- **Where in code:** `validate.py`.

### 5. Optional: RANS
`05_cases/rocket_rans.cfg` is a Spalart-Allmaras configuration. It needs a prism-layer mesh (y+ about 1) that `make_mesh.py` does not make. SU2 accepted its option names in a short test with SU2 v8.4.0, but no converged RANS run was done. Treat this as an advanced extension, only after the main results are complete.

## Before you leave
- [ ] Fin-study table and two figures saved; validation paragraph drafted
- [ ] `git add -A && git commit -m "session 6" && git push`; back up all CSV files

## If something goes wrong
| Symptom | Try |
|---|---|
| Boolean error building a sweep mesh | send the printed error and your `--sweep` value |
| Differences between sweeps smaller than the noise floor | say so; do not claim a trend you cannot resolve |
| Validation disagrees strongly | list the assumptions of each method; check units, reference area and CG first |

## Logbook prompts
Table of CD, CLalpha, x_CP and margin versus sweep; your prediction versus the result; the validation numbers and your explanation of the differences.
