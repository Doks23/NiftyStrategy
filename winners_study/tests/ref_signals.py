"""Reference momentum-burst / NR7+inside-bar dates from the Pine rules (independent of the page)."""
import json, sys
import pandas as pd

c = json.load(open(sys.argv[1])); out = {}
for s in sys.argv[2:]:
    d = pd.DataFrame([r[:6] for r in c[s]], columns="t o h l c v".split())
    pc = d.c.shift(1)
    tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1); tr.iloc[0] = d.h.iloc[0] - d.l.iloc[0]
    avg = d.v.rolling(21).mean(); chg = (d.c / pc - 1) * 100; cc = ((d.c - d.o) / (d.h - d.o) * 100).where(d.h > d.o, -1)
    mb = (d.v > avg * 1.4) & (chg > 4) & (cc > 70)
    nr7 = pd.Series([i >= 6 and all(tr[i] <= tr[i - j] for j in range(1, 7)) for i in range(len(d))])
    ib = (d.h <= d.h.shift(1)) & (d.l >= d.l.shift(1))
    out[s] = {"mb": d.t[mb].tolist(), "nr": d.t[nr7 & ib].tolist()}
print(json.dumps(out))
