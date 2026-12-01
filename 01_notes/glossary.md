# Glossary (plain words)

## Needed from session 1
| Term | In plain words | Where you see it |
|---|---|---|
| Mach number | speed as a fraction of the speed of sound | `MACH_NUMBER` in the config |
| Subsonic / transonic / supersonic | below / around / above the speed of sound | the Mach list |
| Shock wave | a very thin zone where air is suddenly compressed; it costs drag | `normal_shock()` in `handcalc.py` |
| Drag, lift | force along / across the airflow | `CD`, `CL` in `history.csv` |
| Coefficient | a force divided by (dynamic pressure x reference area), so sizes compare fairly | `REF_AREA` |
| Dynamic pressure q | 0.5 x density x speed squared; the "push" the moving air carries | `freestream()` |
| Mesh | the air chopped into small cells; the solver finds pressure and speed in each | `make_mesh.py` |
| Boundary condition | the rule at an edge: wall, far field, mirror plane | `MARKER_*` |
| Euler equations | the flow equations with no friction | `SOLVER= EULER` |
| Residual, convergence | the leftover error of the equations; it should fall and the forces should flatten | `rms[Rho]` in `history.csv` |

## Stability
| Term | In plain words |
|---|---|
| Centre of gravity (CG) | the balance point of the mass |
| Centre of pressure (CP) | the point where the air forces act, as if concentrated there |
| Static margin | how far CP is behind CG, in rocket diameters (calibers); positive means stable |
| Angle of attack | angle between the rocket axis and the oncoming wind |
| Pitching moment | the force that tips the nose up or down |
| Barrowman | a quick paper formula for CP; your independent check |

## Later
| Term | In plain words |
|---|---|
| Boundary layer | the thin slow layer of air stuck to the surface; it causes friction drag (Euler has none) |
| RANS | flow equations with friction and turbulence modelled; needs a finer mesh near the wall |
| Wave drag | drag from shock waves |
| d'Alembert's paradox | a frictionless, shock-free flow has no drag, so subsonic Euler CD is about zero |
| Cp (pressure coefficient) | local pressure compared with the wind's pressure; about 1.17 at the nose at M = 0.8 |
| Mesh independence | the answer stops changing when the mesh is refined |
| Richardson extrapolation | an estimate of the answer on an infinitely fine mesh |
| CFL number | a time-step knob in the solver; smaller is safer and slower |
| y+ | wall-distance of the first cell, measured in viscous units; matters for RANS |
| Half-model | modelling half the rocket and mirroring across a plane to save cells |
