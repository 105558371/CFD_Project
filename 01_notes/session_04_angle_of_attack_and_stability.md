# Session 4: angle of attack, lift, moment and static stability

**Goal:** lift and pitching-moment slopes, the centre of pressure and the static margin versus Mach number, compared with Barrowman.
**Time:** about 3 hours of your attention.
**Gantt / brief:** the AoA and stability tasks; brief steps 5 (lift, moment) and 6 (stability).

## What you learn this session
Lift and moment coefficients, linear range, centre of pressure, static margin, why stability can change with Mach number.

## Before you start
- [ ] Session 3 finished (AoA = 0 runs converged)
- [ ] `git pull`, venv active

## Steps

### 1. Predict (10 min)
Will the static margin at M = 2.0 be larger or smaller than at M = 0.3? Write your guess and a reason.
- **Why:** the centre of pressure can move as the Mach number changes, because the nose, body and fins carry load differently as compressibility grows and the fins' lift slope changes. A CP that moves forward shrinks the margin; one that moves aft grows it. Barrowman gives one number for all Mach numbers, so any shift in the CFD is something the quick method cannot show. (In my short, unconverged coarse-mesh test the supersonic margin came out smaller than the subsonic one; check that on your converged medium-mesh runs.)

### 2. Run the AoA cases
```
bash pipeline.sh aoa-sweep
```
Runs AoA = 0 and 4 degrees for every Mach in `MACHS` (finished cases are skipped). Add more angles with `AOAS="0 2 4 6" bash pipeline.sh aoa-sweep`.
- **Why:** lift and moment grow about linearly with a small angle of attack, so the slope CLalpha = dCL/dalpha and Cmalpha = dCm/dalpha describe the rocket. More than one angle lets you check linearity.
- **Where in code:** `step_aoa_sweep` in `pipeline.sh`; the angle goes to `AOA` in the config (`sweep.py`, `set_option`). SU2 tilts the freestream in the x-z plane, which is why the symmetry plane is y = 0.

### 3. Check convergence
```
python3 05_cases/check_run.py 07_results/runs/*_medium
```

### 4. Compute the slopes and the stability numbers
```
python3 06_analysis/postprocess.py --cg 0.72 --lref 0.1
```
Writes `07_results/figures/cl_cm_vs_aoa.png` and `07_results/tables/stability.csv` (CLalpha, Cmalpha, x_CP, static margin per Mach).
- **Why:** x_CP = x_CG - (Cmalpha / CNalpha) x L_ref, with CNalpha approximated by CLalpha at small angles. The slopes are a straight-line fit through every angle from 0 up to `--aoa-max` (default 6 degrees); the fit has a free intercept, so the small non-zero CL and CMy at AoA = 0 from Session 2 do not bias them. With only AoA = 0 and 4 this reduces to the two-point slope. `cl_nonlinearity` in `stability.csv` shows how far CL(alpha) departs from a straight line.
- **Where in code:** `plots_and_stability()` in `postprocess.py`.
- **Sign check (do this once):** for a stable rocket, Cmalpha must be negative and x_CP must lie behind x_CG. If `07_results/tables/stability.csv` shows the CP ahead of the CG, either the rocket is unstable at that Mach or the moment sign convention in `postprocess.py` needs flipping. Compare with the Barrowman value first; they should agree in sign.

### 5. Compare with Barrowman (and OpenRocket)
```
python3 02_handcalc/validate.py --cg 0.72 --sweep 30 --openrocket-margin <your OpenRocket value>
```
- **Why:** the Barrowman method assumes small angles, subsonic flow and no body lift. Differences from CFD at high Mach are expected and are part of your discussion.
- **Where in code:** `part_stability()` in `validate.py`; `barrowman()` in `handcalc.py`.

### 6. Check linearity (optional, 20 min)
Run AoA = 2 and 6 at one Mach and see whether CL(alpha) is a straight line.

## Before you leave
- [ ] `07_results/tables/stability.csv` and `07_results/figures/cl_cm_vs_aoa.png` saved; margin versus Mach written in the logbook
- [ ] Prediction from step 1 checked and explained
- [ ] `git add -A && git commit -m "session 4" && git push`; back up the CSV files

## If something goes wrong
| Symptom | Try |
|---|---|
| CP ahead of the CG | check the sign convention and the CG value in the config (`REF_ORIGIN_MOMENT_X`) and in `--cg` |
| CLalpha much smaller than Barrowman | check the half-model `REF_AREA` (half the body area) and that the AoA run really used the new angle (look at `runs/*/config.cfg`) |
| Noisy slopes | the symmetry noise from Session 2 may be comparable to the signal at low Mach; use a larger angle (6 to 8 degrees) there |
| Transonic AoA case does not converge | restart from the converged AoA = 0 solution with `--chain` |

## Logbook prompts
CLalpha, Cmalpha, x_CP and margin per Mach; Barrowman and OpenRocket values; your prediction versus the result; any case you do not trust and why.
