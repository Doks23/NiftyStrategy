"""Reference PP VOL engine, written from the Pine source independently of the page.

Pine (VCP-Tightness): greenday = close > open and close > close[1]; for i = 1..ppLength(10):
volchk[i] = 0 if (close[i] > open[i] or close[i] > close[i+1]) else volume[i]; PP when greenday
and volume >= volchk[i] for every i.  Trade: entry = PP close, SL = PP low; RED if a later low is
below the SL within 10 sessions (exit at min(open, SL)); else GREEN if close[k+10] > entry.

    python ref_pp.py charts.json SYM [SYM ...]      -> {SYM: [[date, "G"|"R"|None], ...]}
    python ref_pp.py --full charts.json [cut]       -> every stock, full trade details; `cut` = data
                                                      truncated at that many bars from the end (replay)
"""
import json, sys

N = 10


def pps(r):
    out = []
    for k in range(N + 1, len(r)):
        o, c, v = r[k][1], r[k][4], r[k][5]
        if not (c > o and c > r[k - 1][4]):
            continue
        ok = True
        for i in range(1, N + 1):
            ci, oi, ci1, vi = r[k - i][4], r[k - i][1], r[k - i - 1][4], r[k - i][5]
            chk = 0 if (ci > oi or ci > ci1) else vi
            if v < chk:
                ok = False
        if ok:
            out.append(k)
    return out


def trade(r, k, last):
    e, sl = r[k][4], r[k][3]
    for j in range(k + 1, min(k + N, last) + 1):
        if r[j][3] < sl:
            x = min(r[j][1], sl)
            return {"r": round((x / e - 1) * 100, 6), "win": False, "sl": True, "exit": r[j][0], "days": j - k}
    if k + N > last:
        return None
    x = r[k + N][4]
    return {"r": round((x / e - 1) * 100, 6), "win": x > e, "sl": False, "exit": r[k + N][0], "days": N}


if sys.argv[1] == "--full":
    c = json.load(open(sys.argv[2])); cut = int(sys.argv[3]) if len(sys.argv) > 3 else 0; out = {}
    for s, r in c.items():
        r = r[:len(r) - cut] if cut else r
        out[s] = [[r[k][0], trade(r, k, len(r) - 1)] for k in pps(r)]
    print(json.dumps(out))
else:
    c = json.load(open(sys.argv[1])); out = {}
    for s in sys.argv[2:]:
        r = c[s]
        out[s] = [[r[k][0], (lambda t: None if t is None else ("G" if t["win"] else "R"))(trade(r, k, len(r) - 1))] for k in pps(r)]
    print(json.dumps(out))
