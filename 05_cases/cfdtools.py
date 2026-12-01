"""Small helpers shared by sweep.py and check_run.py (no third-party packages)."""
import csv
from pathlib import Path


def read_history(path):
    """Read SU2 history.csv into {clean column name: [floats]}.
    SU2 pads and quotes the header (e.g. '"CD"   '), so names are stripped."""
    path = Path(path)
    with open(path, newline="") as f:
        reader = csv.reader(f)
        header = [h.strip().strip('"').strip() for h in next(reader)]
        cols = {h: [] for h in header}
        for row in reader:
            if len(row) < len(header):
                continue
            try:
                vals = [float(x) for x in row[:len(header)]]
            except ValueError:
                continue
            for h, v in zip(header, vals):
                cols[h].append(v)
    return cols


def convergence(hist, window=None):
    """Judge a finished run from its history.
    Returns a dict with residual drop, window statistics of CD/CL/CMy, and a verdict.
    Rule of thumb used here (adjust if you disagree, and say so in the report):
      converged: density residual fell >= 3 orders AND CD varied < 1 % over the window
      partly   : CD varied < 1 % over the window (forces flat, residual stalled), OR
                 residual fell >= 2 orders AND CD varied < 5 %
      no       : anything else
    With the limited second-order scheme the residual often stalls around -3 to -4 while
    the forces are already steady, which is why a flat force history also counts as "partly".
    """
    res = hist.get("rms[Rho]", [])
    n = len(res)
    out = {"iters": n}
    if n < 5:
        out.update(verdict="no", note="too few iterations")
        return out
    if window is None:
        window = max(20, min(500, n // 4))
    window = min(window, n)
    out["window"] = window
    out["res_drop"] = res[0] - res[-1]
    for name in ("CD", "CL", "CMy"):
        vals = hist.get(name)
        if not vals:
            continue
        w = vals[-window:]
        mean = sum(w) / len(w)
        out[f"{name}_mean"] = mean
        out[f"{name}_spread"] = max(w) - min(w)
        out[f"{name}_last"] = vals[-1]
    cd_mean = out.get("CD_mean")
    if cd_mean is None:
        out.update(verdict="no", note="no CD column: add HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF ) to the config")
        return out
    rel = out["CD_spread"] / max(abs(cd_mean), 0.01)
    out["cd_rel_spread"] = rel
    if out["res_drop"] >= 3 and rel < 0.01:
        out["verdict"] = "converged"
    elif rel < 0.01 or (out["res_drop"] >= 2 and rel < 0.05):
        out["verdict"] = "partly"
    else:
        out["verdict"] = "no"
    return out
