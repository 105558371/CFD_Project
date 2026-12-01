#!/usr/bin/env bash
# Prints what you need for the logbook "machine info" section and checks the tool chain.
# Run from the repo root:  bash setup_check.sh
echo "== machine =="
uname -sm
echo "user: $(whoami)   host: $(hostname)"
if [ "$(uname)" = "Darwin" ]; then
  echo "cores: $(sysctl -n hw.ncpu)   RAM (GB): $(( $(sysctl -n hw.memsize) / 1073741824 ))"
else
  echo "cores: $(nproc)   RAM (GB): $(free -g | awk '/Mem:/ {print $2}')"
fi
echo "free disk here:"; df -h . | tail -1
echo
echo "== tools =="
check() { if command -v "$1" >/dev/null 2>&1; then echo "OK   $1 -> $(command -v "$1")"; else echo "MISSING $1  $2"; fi; }
check python3 "(install Python 3)"
check git "(install git)"
check SU2_CFD "(add /Applications/SU2/bin to PATH or use --su2 /full/path)"
check gmsh "(optional: only needed to open meshes in the GUI)"
check paraview "(optional: brew install --cask paraview)"
echo
echo "== python packages =="
python3 - <<'PY'
import importlib
for m in ("numpy", "pandas", "matplotlib", "gmsh", "meshio", "openpyxl"):
    try:
        mod = importlib.import_module(m)
        print("OK  ", m, getattr(mod, "__version__", ""))
    except Exception as e:
        print("MISSING", m, "-> pip install", m)
PY
echo
echo "== SU2 =="
if command -v SU2_CFD >/dev/null 2>&1; then SU2_CFD --help 2>&1 | head -1; fi
