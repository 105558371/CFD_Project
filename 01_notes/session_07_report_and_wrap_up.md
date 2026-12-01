# Session 7: report and wrap-up

**Goal:** a report that follows the brief, a reproducible repository, and a list of limitations you can defend.
**Time:** a few days of writing, in short sessions.

## Report outline (matches the brief's ten steps)
1. Introduction and objectives (the research question: effect of fin sweep on drag and stability).
2. Geometry and flight conditions: the baseline table from `README.md`, why each value was chosen, the Mach and AoA matrix.
3. Method: governing equations (Euler), the solver, boundary conditions, the numerical scheme, the mesh, convergence criteria (`cfdtools.py`), the half-model and how `REF_AREA` was handled.
4. Mesh-independence study (Session 2).
5. Results: CD vs Mach, CL and Cm vs AoA, static margin vs Mach (Sessions 3 and 4).
6. Flow physics: the contour and Cp figures (Session 5).
7. Fin-sweep study (Session 6).
8. Validation (Session 6).
9. Limitations and discussion: Euler has no friction (subsonic CD is not a drag prediction); the coarse mesh and base wake limit symmetry; the transonic runs; single angle of attack for slopes; the friction estimate; RANS not done (or done on a prism mesh).
10. Conclusions and recommendation for the aerodynamic configuration.

## Checklist
- [ ] Every figure comes from a script and has a file name in `07_report/figures/`
- [ ] Every number in the text can be traced to a row in a results CSV
- [ ] Every run used in the report has verdict `converged` or `partly`; list the exceptions
- [ ] The README run instructions work from a fresh clone
- [ ] `git tag report-v1` on the commit that produced the final numbers
- [ ] Back up the final meshes and `results*.csv` to cloud storage or USB

## Reproducibility
```
git clone <repo> && cd rocket-cfd
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
bash pipeline.sh all           # long: mesh study, sweeps, fin study; set JOBS to your core count
```

## Writing tips
- State what you did and what you did not do. A clearly stated limitation reads better than a hidden one.
- Explain every difference between CFD and the simple methods; the brief asks for explanation, not agreement.
- Write a section as soon as its session ends, from your logbook.
