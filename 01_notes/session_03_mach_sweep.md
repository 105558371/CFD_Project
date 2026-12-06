# Session 3: the Mach sweep at zero angle of attack (drag)

**Goal:** CD versus Mach number, including the transonic region, with an honest account of what Euler can and cannot give.
**Time:** about 3 hours of your attention; the runs run in parallel.
**Gantt / brief:** the Mach-sweep and drag tasks; brief step 5 (drag coefficient) and the start of step 7 (flow physics).

## What you learn this session
Subsonic, transonic and supersonic flow; wave drag; why inviscid drag differs from real drag.

## Before you start
- [ ] Production mesh chosen in Session 2 (this file assumes medium)
- [ ] `git pull`, venv active

## Steps

### 1. Predict the shape of the curve (10 min, on paper)
Sketch CD versus Mach for M = 0.3, 0.8, 1.05, 2.0 before running anything.
- **Why:** drag stays low in the subsonic range, rises steeply near M = 1 (shocks form, wave drag), and falls a little at higher supersonic Mach. Seeing where your sketch is wrong teaches more than the plot.

### 2. Run the sweep
```
bash pipeline.sh mach-sweep
```
Default: M = 0.3, 0.8, 1.05, 2.0 at AoA = 0 on the medium mesh, eight cases at the same time. Change the list with `MACHS="0.3 0.8 0.95 1.05 1.5 2.0" bash pipeline.sh mach-sweep`.
- **Where in code:** `step_mach_sweep` in `pipeline.sh`, then `sweep.py`.
- **Transonic cases (M = 0.95 to 1.05)** converge slowly. If a case ends with verdict `no`, restart it from a converged neighbour: `python3 05_cases/sweep.py ... --mach 1.05 --chain --iter 3000` runs cases one after another, each starting from the previous solution.

### 3. Check every run (15 min)
```
python3 05_cases/check_run.py 07_results/runs/*_medium --plot
```
- **Why:** a run only counts when the residual has fallen and CD has flattened. Near M = 1 CD may oscillate steadily; report its mean and spread, not one iteration.
- **Where in code:** `convergence()` in `cfdtools.py` (verdicts: `converged`, `partly`, `no`; the thresholds are written in its docstring).

### 4. Plot CD versus Mach
```
python3 06_analysis/postprocess.py
```
Writes `07_results/figures/cd_vs_mach.png`. Include the mean over the last window, which `sweep.py` already stores as `CD_mean`.

### 5. Add the missing friction
```
bash pipeline.sh validate
```
This prints Euler CD, a flat-plate skin-friction estimate and their sum.
- **Why:** an Euler flow has no friction and no separation, so at subsonic speed its CD is about zero (d'Alembert's paradox). Only shocks create drag in Euler. The sum is an engineering estimate, not a CFD result; it still misses realistic base drag and fin-body interference. Say exactly that in the report.
- **Where in code:** `part_drag()`, `cf_turbulent()`, `wetted_area()` in `02_handcalc/validate.py`.
- If you have a prism-layer mesh, `05_cases/rocket_rans.cfg` is the starting point for a viscous (RANS) run; see the note at its top. It was only checked for syntax with SU2 v8.4.0, not run to convergence.

### 6. Look at three cases (30 min)
```
python3 06_analysis/visualize.py 07_results/runs/M0.8_a0_medium
python3 06_analysis/visualize.py 07_results/runs/M1.05_a0_medium
python3 06_analysis/visualize.py 07_results/runs/M2_a0_medium
```
Compare the Mach slices. At M = 0.8 look for a small supersonic patch near the nose-body shoulder; at 2.0 look for the nose shock.
- **Predict first:** which of the three will show the largest maximum local Mach number relative to the freestream?

## What I saw when I tested these files
Coarse mesh, SU2 v8.4.0, 400 iterations (not converged, so treat as indicative only): M = 0.8 gave CD about 0.05 and M = 2.0 gave CD about 0.10 with the Roe scheme. Both runs were labelled `no` by the convergence check (residual fell about 2 orders). Plan more iterations.

## Before you leave
- [ ] `07_results/figures/cd_vs_mach.png` saved; verdict of every case written in the logbook
- [ ] `01_notes/run_matrix.xlsx` statuses updated
- [ ] `git add -A && git commit -m "session 3" && git push`; back up `07_results/tables/` and `07_results/figures/`

## If something goes wrong
| Symptom | Try |
|---|---|
| M = 1.05 does not converge | use `--chain` from M = 0.95 or 1.5; lower `CFL_NUMBER`; or report it as `partly converged` with mean and spread |
| Solution has NaN | lower CFL, check the mesh near the fins, restart from a converged lower-Mach solution |
| CD is negative | at subsonic Mach this is numerical error of the inviscid solver; report it as about zero and say why |
| One case far slower than the rest | each case is single-core; wait, or run it separately with a larger `--iter` |

## Logbook prompts
Your sketch versus the real curve; which cases converged; the max Mach numbers; the drag-rise Mach number you read from the plot; the friction estimate and what it leaves out.
