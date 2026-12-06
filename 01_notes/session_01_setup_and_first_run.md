# Session 1: set up the machine and get the first CFD run

**Goal:** one coarse Euler run finished, its log understood, and one picture of the flow.
**Time:** about 3 hours (setup 1 h, tools 30 min, first run and checks 1.5 h).
**Gantt / brief:** tasks 2 to 5 (geometry, flight conditions, domain, mesh) and the start of task 8 (verification); brief step 3 (CFD model).

## What you learn this session
Mach number, dynamic pressure, what a mesh is, what the Euler equations leave out, what "converged" means.

## Before you start
- [ ] Repo cloned to `~/rocket-cfd` (no spaces in the path), Python venv active: `source .venv/bin/activate`
- [ ] `pip install -r requirements.txt`
- [ ] `export PATH=$PATH:/Applications/SU2/bin` if `which SU2_CFD` finds nothing (add it to `~/.zprofile` to keep it)

## Steps

### 1. Check the machine (10 min)
```
bash setup_check.sh
```
- **Why:** run time and memory depend on cores and RAM. Your SU2 build is single-core, so one case uses one core; more cores means more cases at once.
- **Where in code:** `setup_check.sh`; `--jobs` in `05_cases/sweep.py`.
- Copy the output into the "Machine info" part of `logbook.md`.

### 2. Hand calculations (10 min)
```
python3 02_handcalc/handcalc.py
```
- **Why:** you need numbers to judge the CFD against. Speed of sound a = sqrt(gamma R T), V = M a, dynamic pressure q = 0.5 rho V^2. Force = coefficient x q x A_ref.
- **Where in code:** `freestream()`, `normal_shock()`, `barrowman()` in `handcalc.py`.
- **Check:** at M = 2: M2 = 0.577, p2/p1 = 4.5, p02/p01 = 0.721 (textbook values). At M = 0.8, p0/p = 1.524, so the nose stagnation Cp is (1.524 - 1) / (0.5 x 1.4 x 0.64) = 1.17.
- **Predict first:** if CD were 0.3 at M = 0.8, what drag is that in newtons? (`q*Aref N` column.)

### 3. Barrowman cross-check in OpenRocket (20 min, optional but recommended)
Enter: von Karman nose 300 mm, body tube 900 mm, D = 100 mm; 4 trapezoidal fins, root 150, tip 50, height 100, sweep 57.7 mm (30 deg), thickness 3 mm, fin rotation 45 deg; override CG to 720 mm.
- **Why:** an independent estimate of the centre of pressure (CP). Stable means CP behind CG; margin = (x_CP - x_CG) / D in calibers.
- **Where in code:** `barrowman()` in `handcalc.py` (about 2.0 calibers at 30 deg).
- Record the OpenRocket margin in the logbook. A difference is normal; note it.

### 4. Build the coarse mesh (5 min)
```
python3 03_geometry/make_mesh.py --level coarse --no-mesh     # geometry + group check
python3 03_geometry/make_mesh.py --level coarse --msh         # mesh (.su2 for SU2, .msh to look at)
```
Expected: `surfaces: rocket=17 symmetry=2 farfield=3`, about 137,000 tetrahedra.
- **Why:** SU2 solves the equations cell by cell. Smaller cells resolve noses, fins and shocks better but cost more: halving the element size gives about 8 times the cells in 3D.
- **Where in code:** `LEVELS` and the size fields in `make_mesh.py`; the marker names `rocket`, `symmetry`, `farfield` must match `rocket_euler.cfg`.
- Look at it: `gmsh 07_results/meshes/rocket_coarse_sw30.msh` (Gmsh cannot open `.su2` files).
- **Predict first:** the three levels use element sizes 12, 8 and 5 mm. How many times more cells does medium have than coarse? (Compare with (12/8)^3 = 3.4.)

### 5. First SU2 run (about 10 to 60 min depending on the machine)
```
bash pipeline.sh smoke
```
This builds the coarse mesh if needed, runs M = 0.8, AoA = 0, then prints a convergence verdict and saves `history.png` in `07_results/figures/M0.8_a0_coarse/`. To do it by hand:
```
python3 05_cases/sweep.py --mesh 07_results/meshes/rocket_coarse_sw30.su2 --tag coarse --mach 0.8 --aoa 0 --iter 500
python3 05_cases/check_run.py 07_results/runs/M0.8_a0_coarse --plot
```
- **Why, config block by block** (`05_cases/rocket_euler.cfg`):
  - `SOLVER= EULER`: no friction, no boundary layer.
  - `MARKER_EULER`: a slip wall. Air cannot pass through the rocket but slides along it.
  - `MARKER_SYM`: mirrors the flow across y = 0, which is why `REF_AREA` is halved.
  - `MARKER_FAR`: undisturbed freestream far away (`MACH_NUMBER`, `FREESTREAM_*`).
  - `ROE` + `MUSCL` + `VENKATAKRISHNAN`: a second-order scheme that captures shocks.
  - `CFL_NUMBER`: pseudo-time step size; larger converges faster but can blow up.
  - `HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF )`: **without this line SU2 writes only residuals to `history.csv`, no CD, CL, CMy.**
- **Predict first:** with no viscosity, will the CD of an Euler run at M = 0.3 be above or below a real rocket's? (Hint: think about what is missing.)

### 6. Look at the flow (15 min)
```
python3 06_analysis/visualize.py 07_results/runs/M0.8_a0_coarse
```
It writes `mach_slice.png`, `cp_slice.png`, `cp_vs_x.png` to `07_results/figures/M0.8_a0_coarse/` and prints the nose Cp and the maximum Mach number.
- **Why:** Cp = (p - p_inf) / q_inf. At a stagnation point the flow stops, so Cp approaches about 1.17 at M = 0.8. On the coarse mesh the single nose-tip node is under-resolved (I saw about 0.3 there), but the fin leading edge, where the flow also stops, reached a Cp of about 1.13: compare the printed maximum Cp with 1.17 and see how it changes on finer meshes. Local Mach number peaks where the flow speeds up over the nose-body shoulder; if it exceeds 1 a small shock can form (the start of transonic drag rise).
- **Where in code:** `flow_vars()` and `main()` in `visualize.py`.
- Optional: open `flow.vtu` and `surface_flow.vtu` from `07_results/runs/M0.8_a0_coarse/` in ParaView for 3D views.

## What I saw when I tested these files (read before you run)
Tested with SU2 v8.4.0 on Linux, the coarse mesh, one core. Your Mac will differ in speed and probably in the last digits.
- About 0.5 s per iteration on one core for the coarse mesh.
- **Euler drag at subsonic speed is about zero** (d'Alembert's paradox: an inviscid, shock-free flow has no drag). A CD near zero or slightly negative at M = 0.3 or 0.8 is expected; it is not a bug. Absolute drag needs friction, which Euler lacks (see Session 3).
- **At AoA = 0 the lift and moment are not exactly zero** (CL of a few percent, bigger at low Mach). The coarse mesh and the flat-base wake break the top/bottom symmetry a little. Always use the difference between AoA = 4 and AoA = 0 for lift and moment slopes (`postprocess.py` does).
- At M = 0.3 a central scheme (JST) gave a large spurious CD of about -0.12; Roe + MUSCL reduced it to about -0.015. Low Mach on a coarse mesh is the hardest case for this solver; treat M = 0.3 results with caution.
- The Roe + limiter scheme converges more slowly than JST: after 400 iterations the density residual had fallen only about 2 orders. Use `ITER` of a few thousand for real runs.

## Before you leave
- [ ] Logbook entry written, with your predictions and what actually happened
- [ ] `git add -A && git commit -m "session 1" && git push`
- [ ] Copy `07_results/` (at least `07_results/tables/`, `07_results/figures/` and the meshes) to cloud storage or USB; `07_results/meshes/` and `07_results/runs/` are git-ignored

## If something goes wrong
| Symptom | Try |
|---|---|
| `SU2_CFD: command not found` | `export PATH=$PATH:/Applications/SU2/bin`, or pass `--su2 /Applications/SU2/bin/SU2_CFD` |
| `Marker not found` | marker names in the config must match the mesh: rocket, symmetry, farfield |
| `history.csv` has no CD column | the config lacks `HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF )` |
| `gmsh` GUI error "syntax error (NELEM)" | you opened a `.su2` file; open the `.msh` instead (`make_mesh.py --msh`) |
| Residuals blow up or NaN | lower `CFL_NUMBER` (try 1) and the CFL_ADAPT maximum (try 20); inspect the mesh |
| Python / pip permission error | use the venv: `python3 -m venv .venv && source .venv/bin/activate` |

## Logbook prompts
Machine info; handcalc numbers (q at M = 0.8, p0/p, static margin); OpenRocket margin; cell counts; time per iteration; CD, CL, CMy of the first run and the verdict from `check_run.py`; maximum Cp vs 1.17 (and the nose-tip value); your three predictions and whether they were right.
