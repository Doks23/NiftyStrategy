"""Independent outcome reference for the PP VOL trades shown on the page.

    python ref_ppvol.py charts.json ppvol_2025.json  >  {chart: [[date, "G"|"R"|null, return %, sl touched], ...]}

Rule (owner): RED if the entry day's close, or any close in the next 10 sessions, is below the entry;
GREEN if there are 10 later sessions and none closed below; otherwise pending (null). "SL touched" =
the 1-min low after the fill went under the stop on the entry day, or a daily low under it in the next 10.
Written without reference to the page's JavaScript.
"""
import json, sys

N = 10
charts = json.load(open(sys.argv[1]))
trades = json.load(open(sys.argv[2]))["trades"]
out, unplaced = {}, []
for sym, rows in charts.items():
    base = sym.removesuffix(" (live)")
    by = {t["d"]: t for t in trades.get(base, [])}
    dates = [r[0] for r in rows]
    res, last = [], len(rows) - 1
    for k, r in enumerate(rows):
        t = by.get(r[0])
        if not t:
            continue
        e, sl = t["entry"], t["sl"]
        end = min(k + N, last)
        touched = t["sl_day"] or any(rows[j][3] < sl for j in range(k + 1, end + 1))
        hit = next((j for j in range(k, end + 1) if rows[j][4] < e), None)
        if hit is not None:
            res.append([r[0], "R", round((rows[hit][4] / e - 1) * 100, 2), touched])
        elif k + N <= last:
            res.append([r[0], "G", round((rows[k + N][4] / e - 1) * 100, 2), touched])
        else:
            res.append([r[0], None, None, None])
    out[sym] = res
for base, ts in trades.items():
    seen = {r[0] for s, rows in charts.items() if s.removesuffix(" (live)") == base for r in rows}
    unplaced += [(base, t["d"]) for t in ts if t["d"] not in seen]
out["__unplaced__"] = unplaced
print(json.dumps(out))
