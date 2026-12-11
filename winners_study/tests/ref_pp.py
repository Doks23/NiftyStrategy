"""Reference PP VOL (pocket pivot) dates and 10-session outcomes from the Pine rule (independent of the page)."""
import json, sys

c = json.load(open(sys.argv[1])); out = {}
for s in sys.argv[2:]:
    r = c[s]; pp = []
    for k in range(11, len(r)):
        o, cl, v = r[k][1], r[k][4], r[k][5]
        if not (cl > o and cl > r[k - 1][4]):
            continue
        down = [r[k - i][5] for i in range(1, 11) if not (r[k - i][4] > r[k - i][1] or r[k - i][4] > r[k - i - 1][4])]
        if all(v >= d for d in down):
            pp.append([r[k][0], None if k + 10 >= len(r) else ("G" if r[k + 10][4] > cl else "R")])
    out[s] = pp
print(json.dumps(out))
