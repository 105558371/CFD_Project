# Session 2: verify the baseline model and run the mesh study

**Goal:** show that your result does not depend on the mesh, and choose the mesh for all later runs.
**Time:** about 3 hours of your attention; the runs themselves can go overnight.
**Gantt / brief:** tasks 7 and 8; brief step 4 (mesh-independence study).

## What you learn this session
Verification versus validation, discretisation error, why "the solver converged" is not enough.

## Before you start
- [ ] Session 1 finished: the coarse run gives a verdict and a CD, CL, CMy
- [ ] `git pull`, venv active, `export PATH=$PATH:/Applications/SU2/bin` if needed

## Steps

### 1. Decide which case to use for the study (10 min)
Use a case where the drag is not near zero. Euler subsonic drag is about zero, so a mesh study at M = 0.8 or 0.3 would only compare numerical noise. The default is **M = 2.0, AoA = 0** (supersonic wave drag, steady, robust).
- **Why:** mesh independence is judged on a quantity that is physically meaningful. Wave drag from the nose and fins depends strongly on how well the shocks are resolved.
- **Where in code:** `MS_MACH` and `MS_AOA` in `pipeline.sh`.
- **Predict first:** coarse, medium and fine will give three CDs. Will the change from medium to fine be smaller than from coarse to medium? Roughly how much smaller?

### 2. Build the medium and fine meshes (5 min)
```
python3 03_geometry/make_mesh.py --level medium
python3 03_geometry/make_mesh.py --level fine
```
Expected cell counts: about 137k, 425k and 1.67M (half-model).
- **Why:** each level shrinks the surface element size (12, 8, 5 mm) so the cell count grows by about 3 to 4 times per level.
- **Check memory:** run `top -o mem` during the fine run and write the peak into the logbook.

### 3. Run the three meshes (the three runs go at the same time)
```
bash pipeline.sh mesh-study
```
This runs M = 2.0, AoA = 0 on each mesh, then calls `collect_mesh_study.py`. For a quick plumbing test first: `ITER=100 bash pipeline.sh mesh-study`.
- **Why:** you need exactly the same physics and numerics on three grids; only the mesh changes.
- **Where in code:** `step_mesh_study` in `pipeline.sh`; `05_cases/sweep.py --tag coarse|medium|fine`.
- Look at the verdicts in `07_results/tables/results_<level>.csv`. A run labelled `no` has not converged; run it longer (`--iter`) before comparing.

### 4. Read the study
`collect_mesh_study.py` writes `07_results/tables/mesh_study.csv` and prints:
- the change in CD from coarse to medium and medium to fine,
- the observed order of convergence and a Richardson-extrapolated CD (only when the three values behave monotonically).
- **Why:** if CD stops changing as the mesh is refined, the discretisation error is small. Richardson extrapolation estimates the CD you would get on an infinitely fine mesh.
- **Rule of thumb for the report:** use the medium mesh if the medium-to-fine change is small (for example under 2 to 3 percent) and say what you used as the threshold.

### 5. Check the symmetry of the baseline at AoA = 0 (10 min)
From the results file, read CL and CMy at AoA = 0. They should be small but are not exactly zero.
- **Why:** a symmetric rocket at zero angle of attack should give zero lift and zero moment. The leftover is numerical error from the mesh and the wake. It tells you the noise floor for the stability analysis in Session 4.
- Write the values in the logbook as your "noise floor".

## Before you leave
- [ ] `07_results/tables/mesh_study.csv` and the printed analysis saved in your notes
- [ ] Production mesh chosen and written in the logbook, with the reason
- [ ] `git add -A && git commit -m "session 2" && git push`; back up `results_*.csv`

## If something goes wrong
| Symptom | Try |
|---|---|
| `collect_mesh_study.py` says "missing results_fine.csv" | the fine run has not finished or failed; check `07_results/runs/M2_a0_fine/log.txt` |
| Not monotonic (CD goes up then down) | report the three values and the changes; skip Richardson; consider a finer level or a different case |
| The runs are too slow | run overnight with `nohup caffeinate -i bash pipeline.sh mesh-study > study.log 2>&1 &` |
| Out of memory on the fine mesh | run it alone, or stop at coarse and medium and say so in the report |
| Verdict `no` after many iterations | the limiter may be chattering: lower `CFL_NUMBER`, run more iterations, or compare with `CONV_NUM_METHOD_FLOW= JST` (do not freeze the limiter early: it made a test case diverge) |

## Logbook prompts
Cell counts and run times per level; CD per level and the changes; observed order; which mesh you chose and why; the symmetry noise floor (CL, CMy at AoA = 0).
