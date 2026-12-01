#!/usr/bin/env bash
# One-command helpers for the whole project. Run from the repo root:
#   bash pipeline.sh <step>
# Steps: check handcalc meshes smoke mesh-study mach-sweep aoa-sweep analyse visualize fin-study validate all
# Settings (environment variables, all optional):
#   JOBS=8                    cases run at the same time (one core each)
#   MACHS="0.3 0.8 1.05 2.0"  Mach numbers for the sweeps
#   AOAS="0 4"                angles of attack for the sweeps
#   MS_MACH=2.0 MS_AOA=0      case used for the mesh study
#   ITER=300                  override the iteration count (quick tests)
#   SU2=/path/to/SU2_CFD      if SU2_CFD is not on your PATH
set -euo pipefail
cd "$(dirname "$0")"

JOBS=${JOBS:-8}
MACHS=${MACHS:-"0.3 0.8 1.05 2.0"}
AOAS=${AOAS:-"0 4"}
MS_MACH=${MS_MACH:-2.0}
MS_AOA=${MS_AOA:-0}
SU2=${SU2:-SU2_CFD}
ITER_ARG=()
if [ -n "${ITER:-}" ]; then ITER_ARG=(--iter "$ITER"); fi

mesh_file() { echo "../04_mesh/rocket_$1_sw${2:-30}.su2"; }

ensure_mesh() {  # level [sweep]
  local f; f="04_mesh/rocket_$1_sw${2:-30}.su2"
  if [ ! -f "$f" ]; then python3 03_geometry/make_mesh.py --level "$1" --sweep "${2:-30}"; fi
}

step_check()    { bash setup_check.sh; }
step_handcalc() { python3 02_handcalc/handcalc.py; }
step_meshes()   { for lv in coarse medium fine; do python3 03_geometry/make_mesh.py --level "$lv"; done; }

step_smoke() {   # first run: coarse mesh, one case, then a convergence check
  ensure_mesh coarse
  (cd 05_cases && python3 sweep.py --mesh "$(mesh_file coarse)" --tag coarse --mach 0.8 --aoa 0 \
      --iter "${ITER:-500}" --su2 "$SU2")
  python3 05_cases/check_run.py 05_cases/runs/M0.8_a0_coarse --plot
}

step_mesh_study() {  # same case on three meshes, the three runs at the same time
  for lv in coarse medium fine; do ensure_mesh "$lv"; done
  (cd 05_cases
   for lv in coarse medium fine; do
     python3 sweep.py --mesh "$(mesh_file $lv)" --tag "$lv" --mach "$MS_MACH" --aoa "$MS_AOA" \
         ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2" &
   done
   wait)
  python3 06_results/collect_mesh_study.py --mach "$MS_MACH" --aoa "$MS_AOA"
}

step_mach_sweep() {  # production mesh = medium, AoA 0
  ensure_mesh medium
  (cd 05_cases && python3 sweep.py --mesh "$(mesh_file medium)" --tag medium --mach $MACHS --aoa 0 \
      --jobs "$JOBS" ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2")
}

step_aoa_sweep() {   # adds the AoA cases; finished cases are skipped
  ensure_mesh medium
  (cd 05_cases && python3 sweep.py --mesh "$(mesh_file medium)" --tag medium --mach $MACHS --aoa $AOAS \
      --jobs "$JOBS" ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2")
}

step_analyse() {
  (cd 05_cases && python3 check_run.py runs/*_medium)
  (cd 06_results && python3 postprocess.py)
}

step_visualize() {
  for d in 05_cases/runs/*_medium; do
    if [ -f "$d/restart_flow.csv" ]; then
      (cd 06_results && python3 visualize.py "../$d")
    else
      echo "skip $d: no restart_flow.csv (the run is missing or did not finish)"
    fi
  done
}

step_fin_study() {
  for sw in 20 40; do
    ensure_mesh medium "$sw"
    (cd 05_cases && python3 sweep.py --mesh "$(mesh_file medium $sw)" --tag "medium_sw$sw" --mach 0.8 2.0 --aoa 0 4 \
        --jobs "$JOBS" ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2")
  done
  (cd 06_results && python3 fin_study.py)
}

step_validate() {
  (cd 02_handcalc && python3 validate.py --euler ../05_cases/results_medium.csv)
}

step_all() {
  step_handcalc; step_meshes; step_mesh_study; step_mach_sweep; step_aoa_sweep
  step_analyse; step_visualize; step_fin_study; step_validate
}

case "${1:-}" in
  check|handcalc|meshes|smoke|mesh-study|mach-sweep|aoa-sweep|analyse|visualize|fin-study|validate|all)
    "step_${1//-/_}" ;;
  *) sed -n 2,13p "$0"; exit 1 ;;
esac
