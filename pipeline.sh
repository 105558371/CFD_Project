#!/usr/bin/env bash
# One-command helpers for the whole project. Run from the repo root:
#   bash pipeline.sh <step>
# Steps: check handcalc meshes smoke mesh-study mach-sweep aoa-sweep analyse visualize fin-study matrix validate all
# Everything generated goes to 07_results/ (meshes, runs, tables, figures).
# Settings (environment variables, all optional):
#   JOBS=8                    cases run at the same time (one core each)
#   MACHS="0.3 0.8 1.05 2.0"  Mach numbers for the sweeps
#   AOAS="0 4"                angles of attack for the sweeps
#   MS_MACH=2.0 MS_AOA=0      case used for the mesh study
#   ITER=300                  override the iteration count (quick tests)
#   SU2=/path/to/SU2_CFD      if SU2_CFD is not on your PATH
# Settings for the matrix step (Mach x AoA x fin sweep in one go; defaults give 4 x 4 x 3 = 48 cases):
#   MATRIX_MACHS="0.3 0.8 1.05 2.0"  MATRIX_AOAS="0 2 4 6"  MATRIX_SWEEPS="20 30 40"
#   MATRIX_LEVEL=medium       mesh level (use coarse for a quick test of the whole matrix)
#   DRY_RUN=1                 only write the 48 configs, run nothing
set -euo pipefail
cd "$(dirname "$0")"

JOBS=${JOBS:-8}
MACHS=${MACHS:-"0.3 0.8 1.05 2.0"}
AOAS=${AOAS:-"0 4"}
MS_MACH=${MS_MACH:-2.0}
MS_AOA=${MS_AOA:-0}
MATRIX_LEVEL=${MATRIX_LEVEL:-medium}
MATRIX_MACHS=${MATRIX_MACHS:-"0.3 0.8 1.05 2.0"}
MATRIX_AOAS=${MATRIX_AOAS:-"0 2 4 6"}
MATRIX_SWEEPS=${MATRIX_SWEEPS:-"20 30 40"}
DRY_RUN=${DRY_RUN:-}
SU2=${SU2:-SU2_CFD}
ITER_ARG=()
if [ -n "${ITER:-}" ]; then ITER_ARG=(--iter "$ITER"); fi

mesh_file() { echo "07_results/meshes/rocket_$1_sw${2:-30}.su2"; }

ensure_mesh() {  # level [sweep]
  if [ ! -f "$(mesh_file "$1" "${2:-30}")" ]; then
    python3 03_geometry/make_mesh.py --level "$1" --sweep "${2:-30}"
  fi
}

step_check()    { bash setup_check.sh; }
step_handcalc() { python3 02_handcalc/handcalc.py; }
step_meshes()   { for lv in coarse medium fine; do python3 03_geometry/make_mesh.py --level "$lv"; done; }

step_smoke() {   # first run: coarse mesh, one case, then a convergence check
  ensure_mesh coarse
  python3 05_cases/sweep.py --mesh "$(mesh_file coarse)" --tag coarse --mach 0.8 --aoa 0 \
      --iter "${ITER:-500}" --su2 "$SU2"
  python3 05_cases/check_run.py 07_results/runs/M0.8_a0_coarse --plot
}

step_mesh_study() {  # same case on three meshes, the three runs at the same time
  for lv in coarse medium fine; do ensure_mesh "$lv"; done
  for lv in coarse medium fine; do
    python3 05_cases/sweep.py --mesh "$(mesh_file $lv)" --tag "$lv" --mach "$MS_MACH" --aoa "$MS_AOA" \
        ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2" &
  done
  wait
  python3 06_analysis/collect_mesh_study.py --mach "$MS_MACH" --aoa "$MS_AOA"
}

step_mach_sweep() {  # production mesh = medium, AoA 0
  ensure_mesh medium
  python3 05_cases/sweep.py --mesh "$(mesh_file medium)" --tag medium --mach $MACHS --aoa 0 \
      --jobs "$JOBS" ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2"
}

step_aoa_sweep() {   # adds the AoA cases; finished cases are skipped
  ensure_mesh medium
  python3 05_cases/sweep.py --mesh "$(mesh_file medium)" --tag medium --mach $MACHS --aoa $AOAS \
      --jobs "$JOBS" ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2"
}

step_analyse() {
  python3 05_cases/check_run.py 07_results/runs/*_medium --plot
  python3 06_analysis/postprocess.py
}

step_visualize() {
  for d in 07_results/runs/*_medium; do
    if [ -f "$d/restart_flow.csv" ]; then
      python3 06_analysis/visualize.py "$d"
    else
      echo "skip $d: no restart_flow.csv (the run is missing or did not finish)"
    fi
  done
}

step_fin_study() {
  for sw in 20 40; do
    ensure_mesh medium "$sw"
    python3 05_cases/sweep.py --mesh "$(mesh_file medium $sw)" --tag "medium_sw$sw" --mach 0.8 2.0 --aoa 0 4 \
        --jobs "$JOBS" ${ITER_ARG[@]+"${ITER_ARG[@]}"} --su2 "$SU2"
  done
  python3 06_analysis/fin_study.py
}

step_matrix() {   # every Mach x AoA x fin sweep in one go; JOBS cases run at the same time
  local sw m a tag total=0
  for sw in $MATRIX_SWEEPS; do ensure_mesh "$MATRIX_LEVEL" "$sw"; done
  for sw in $MATRIX_SWEEPS; do for m in $MATRIX_MACHS; do for a in $MATRIX_AOAS; do total=$((total+1)); done; done; done
  echo "matrix: $total cases on the $MATRIX_LEVEL mesh, $JOBS at the same time (finished cases are skipped)"
  export MATRIX_LEVEL SU2 ITER DRY_RUN
  # one line per case ("sweep tag mach aoa"); xargs keeps JOBS of them running at once.
  # The 30 degree baseline keeps the plain tag (results_<level>.csv) so postprocess.py finds it.
  {
    for sw in $MATRIX_SWEEPS; do
      if [ "$sw" = "30" ]; then tag="$MATRIX_LEVEL"; else tag="${MATRIX_LEVEL}_sw$sw"; fi
      for m in $MATRIX_MACHS; do for a in $MATRIX_AOAS; do echo "$sw $tag $m $a"; done; done
    done
  } | xargs -P "$JOBS" -L 1 bash -c '
        python3 05_cases/sweep.py --mesh "07_results/meshes/rocket_${MATRIX_LEVEL}_sw$1.su2" \
            --tag "$2" --mach "$3" --aoa "$4" --su2 "$SU2" ${ITER:+--iter "$ITER"} ${DRY_RUN:+--dry-run}
      ' _ || echo "NOTE: some cases ended with an error; see the summary below"
  if [ -n "$DRY_RUN" ]; then echo "dry run: configs written to 07_results/runs/"; return 0; fi

  python3 - "$MATRIX_LEVEL" "$MATRIX_MACHS" "$MATRIX_AOAS" "$MATRIX_SWEEPS" <<'PY'
import csv, sys
from pathlib import Path
level, machs, aoas, sweeps = sys.argv[1], sys.argv[2].split(), sys.argv[3].split(), sys.argv[4].split()
tables = Path("07_results/tables")
counts, missing = {}, []
for sw in sweeps:
    f = tables / (f"results_{level}.csv" if sw == "30" else f"results_{level}_sw{sw}.csv")
    rows = {}
    if f.exists():
        with open(f, newline="") as fh:
            for r in csv.DictReader(fh):
                rows[(float(r["mach"]), float(r["aoa"]))] = r.get("verdict", "?")
    for m in machs:
        for a in aoas:
            v = rows.get((float(m), float(a)))
            if v is None:
                missing.append(f"M{m} AoA{a} sweep{sw}")
            else:
                counts[v] = counts.get(v, 0) + 1
total = len(sweeps) * len(machs) * len(aoas)
print(f"\nmatrix summary: {total} cases")
for k in ("converged", "partly", "no"):
    print(f"  {k:10s} {counts.get(k, 0)}")
print(f"  no result  {len(missing)}")
if missing:
    print("  SU2 failed or was interrupted for: " + "; ".join(missing))
    print("  run `bash pipeline.sh matrix` again to retry them (finished cases are skipped)")
PY
  python3 05_cases/check_run.py 07_results/runs/*_"${MATRIX_LEVEL}"* --plot > 07_results/tables/matrix_convergence.txt || true
  echo "per-case convergence list: 07_results/tables/matrix_convergence.txt"
  python3 06_analysis/postprocess.py
  if [ "$MATRIX_LEVEL" = "medium" ]; then python3 06_analysis/fin_study.py
  else echo "(fin_study.py reads the medium-mesh tables only; skipped for level $MATRIX_LEVEL)"; fi
}

step_validate() {
  python3 02_handcalc/validate.py
}

step_all() {
  step_handcalc; step_meshes; step_mesh_study; step_mach_sweep; step_aoa_sweep
  step_analyse; step_visualize; step_fin_study; step_validate
}

case "${1:-}" in
  check|handcalc|meshes|smoke|mesh-study|mach-sweep|aoa-sweep|analyse|visualize|fin-study|matrix|validate|all)
    "step_${1//-/_}" ;;
  *) awk 'NR>1 && /^#/ {print} /^set -/ {exit}' "$0"; exit 1 ;;
esac
