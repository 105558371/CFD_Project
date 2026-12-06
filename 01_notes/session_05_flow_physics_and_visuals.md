# Session 5: flow physics and figures

**Goal:** explain why the coefficients change, with pictures.
**Time:** about 3 hours.
**Gantt / brief:** the flow-visualisation task; brief step 7 (flow physics).

## What you learn this session
How to read a Mach contour, a pressure coefficient plot and a shock; how the plots connect to the force curves.

## Steps

### 1. Make the pictures for every medium-mesh case
```
bash pipeline.sh visualize
```
Writes `mach_slice.png`, `cp_slice.png`, `cp_vs_x.png` to `07_results/figures/<run name>/` for each run and prints the maximum Cp and the maximum Mach number.
- **Why:** pictures show where the forces come from. The numbers alone give you CD; the pictures tell you why it is what it is.
- **Where in code:** `visualize.py` (matplotlib only; it computes pressure, Mach and Cp from the conserved variables in `restart_flow.csv`).

### 2. Read each picture (60 min, write as you go)
For each regime, write two or three sentences:
- **Subsonic (M = 0.3, 0.8):** is the flow nearly symmetric front to back? Where is the highest speed? Does a supersonic patch appear?
- **Transonic (M = 1.05):** where is the shock, and does it sit on the nose, the shoulder or the fins?
- **Supersonic (M = 2.0):** find the nose shock and the shock angle; compare it with the Mach angle asin(1/M) (30 degrees at M = 2).
- **Where in code:** the printed lines from `visualize.py`; `normal_shock()` in `handcalc.py` for jumps across a normal shock.
- **Predict first:** at M = 2, will the nose shock angle be larger or smaller than the Mach angle? (A blunter nose gives a larger angle.)

### 3. Connect pictures and curves
Write down which feature explains each part of your CD versus Mach curve (for example the drag rise at M = 1.05 and the shock location).

### 4. Optional: 3D views in ParaView
Open `flow.vtu` and `surface_flow.vtu` from `07_results/runs/<run name>/`; colour the surface by Pressure_Coefficient and slice the volume at y = 0 coloured by Mach. Use these for report figures if you want 3D images. Running `paraview` from Terminal opens it.

### 5. Figure list for the report
Save a clean copy of each, with consistent names, in `08_report/figures/`:
CD vs Mach; CL and Cm vs AoA; mesh study; static margin vs Mach; Mach slices at the three regimes; Cp along the body.

## Before you leave
- [ ] Figures copied to `08_report/figures/`
- [ ] A paragraph of flow-physics notes per regime in the logbook
- [ ] `git add -A && git commit -m "session 5" && git push`

## If something goes wrong
| Symptom | Try |
|---|---|
| `restart_flow.csv` not found | the run folder predates the `CSV` entry in `OUTPUT_FILES`; rerun it, or use ParaView on `flow.vtu` |
| Slice plot looks odd near the rocket | the picture hides triangles inside the body; adjust `--xlim` and `--zlim`, or use ParaView |
| ParaView will not start | right-click the app and choose Open the first time; or skip it and use the PNGs |
