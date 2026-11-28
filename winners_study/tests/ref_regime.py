"""Reference market-regime change dates (independent of the page's JavaScript)."""
import json, sys
import pandas as pd


def ema(v, n):
    k, o, e, s = 2 / (n + 1), [], None, 0
    for i, x in enumerate(v):
        if e is None:
            s += x
            if i == n - 1: e = s / n
            o.append(e)
        else:
            e = x * k + e * (1 - k); o.append(e)
    return o


ix = pd.concat([pd.read_csv(f) for f in sys.argv[1:]]).assign(date=lambda x: x.date.str[:10]).drop_duplicates("date", keep="last").sort_values("date")
c, d = ix.close.round(2).tolist(), ix.date.str[:10].tolist()
e10, e20 = ema(c, 10), ema(c, 20)
raw = [None if a is None or b is None else ("G" if x > a and x > b else "R" if x < a and x < b else "A") for x, a, b in zip(c, e10, e20)]
s, ch = None, []
for i, r in enumerate(raw):
    if r and i > 0 and r == raw[i - 1] and r != s:
        if s is not None: ch.append([d[i], r])
        s = r
print(json.dumps(ch))
