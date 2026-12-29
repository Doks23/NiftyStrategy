"""Rules of pipeline/industry_rank.py on a small made-up market.   python -m winners_study.tests.test_industry_rank"""
import numpy as np
from winners_study.pipeline.industry_rank import rank, K

N = 60; days = [f"d{i:03d}" for i in range(N)]
up = lambda g: 100 * (1 + g) ** np.arange(N)
syms, cols, ind = [], [], {}
def add(name, industry, series):
    syms.append(name); cols.append(series); ind[name] = industry
for i in range(5): add(f"S{i}", "Strong", up(.01))
for i in range(5): add(f"W{i}", "Weak", up(-.01))
for i in range(4): add(f"T{i}", "Tiny", up(.05))              # best return, but 4 members
for i in range(4): add(f"E{i}", "Edge", up(.02))              # 4 good members + 1 that fails a filter below
add("E4", "Edge", up(.02)); add("X", None, up(.09))           # X: no industry
C = np.array(cols).T; T = np.full_like(C, 5.0); M = np.full_like(C, 1000.0)


def go(C=C, T=T, M=M):
    names, R, V, cnt = rank(days, syms, C, T, M, ind)
    return {n: (R[:, j], V[:, j], cnt[:, j]) for j, n in enumerate(names)}


def case(what, ok):
    print(("PASS  " if ok else "FAIL  ") + what); return bool(ok)


e4 = syms.index("E4"); res = []
b = go()
res.append(case("order by equal-weight 1M return", (b["Edge"][0][-1], b["Strong"][0][-1], b["Weak"][0][-1]) == (1, 2, 3)))
res.append(case("1M = 21 sessions", abs(b["Strong"][1][-1] - (1.01 ** K - 1) * 100) < 1e-9))
res.append(case("fewer than 5 members: no rank", np.isnan(b["Tiny"][0]).all()))
t = T.copy(); t[:, e4] = 1.9
res.append(case("turnover under 2 cr leaves the group", np.isnan(go(T=t)["Edge"][0][-1])))
m = M.copy(); m[:50, e4] = 299
q = go(M=m)["Edge"][0]
res.append(case("market cap is tested on the day, not today", np.isnan(q[49]) and q[50] == 1))
c = C.copy(); c[40, e4] = np.nan
q = go(C=c)["Edge"][0]
res.append(case("a missed session restarts the 30-session run", q[39] == 1 and np.isnan(q[45]) and np.isnan(q[-1])))
c = C.copy(); c[50:, :5] *= 3
q0, q1 = b["Strong"], go(C=c)["Strong"]
res.append(case("a later jump never changes an earlier day", np.array_equal(q0[0][:50], q1[0][:50], equal_nan=True) and q1[0][50] == 1))
print(f"\n{sum(res)} passed, {len(res) - sum(res)} failed"); raise SystemExit(0 if all(res) else 1)
