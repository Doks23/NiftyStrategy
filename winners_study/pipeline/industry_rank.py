"""1-month industry rank for every stock on the page, by the rules of the owner's Lens (DhanHq other_analysis/sector_rotation).

    python -m winners_study.pipeline.industry_rank --year 2025 --lens ../DhanHq/other_analysis/sector_rotation/scripts

Writes inputs/industry_rank_<year>.json: {days, n: [industries ranked], ind: {name: {r: [rank], v: [1M %], m: members}}, of: {stock: name}}.

LENS     Industry = Dhan Company Info INDUSTRY. Group return = equal-weight average of its members' 21-session
         return. Rank 1 = strongest, among industries with >= 5 members. Members: NSE EQ series, traded in
         every one of the last 30+ sessions, market cap >= 300 cr, 20-day average turnover >= 2 cr.
HISTORY  Lens ranks past days with today's members. Here the chart goes back to 2024, so a stock must pass
         the filters ON THAT DAY (else past ranks would favour industries whose stocks later grew into them).
         On the latest day the two are the same rule. Renamed stocks are followed through NSE's symbol-change list.
LIMITS   The industry map is today's. A stock delisted since has no industry and is left out.
KNOWN AT r[i] is the rank at the close of days[i]. The page shows the PREVIOUS close's rank on a candle, as Lens
         does: what was known before that day's trade.

Downloads (public NSE archives, paced) go to cache/market/. The industry map is read from the private DhanHq
checkout and is not copied into this repo.
"""
import argparse, bisect, csv, datetime as dt, io, json, re, sys, time, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .common import ROOT
from .corp_actions import URL as CA_URL, HDR

MK = ROOT / "cache" / "market"
UA = {"User-Agent": "Mozilla/5.0"}
K, MIN_RUN, MIN_MCAP, MIN_T20, MIN_MEMBERS = 21, 30, 300, 2.0, 5
FIRST = dt.date(2024, 1, 15)


def get(url, headers=UA, params=None):
    import requests
    for a in range(4):
        try:
            r = requests.get(url, headers=headers, params=params, timeout=45)
            if r.status_code in (200, 404):
                return r
        except requests.RequestException:
            pass
        time.sleep(3 * (a + 1))
    raise SystemExit(f"no answer: {url}")


def fetch(last):
    """Bhavcopies for every session, one market-cap report a month, renames, corporate actions. Restartable."""
    bh, mc = MK / "bhav", MK / "mcap"
    bh.mkdir(parents=True, exist_ok=True); mc.mkdir(exist_ok=True)
    none = MK / "no_session.txt"; closed = set(none.read_text().split()) if none.exists() else set()
    def one(d):
        r = get(f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{d:%d%m%Y}.csv"); time.sleep(0.3)
        if r.status_code == 200 and f"{d:%d-%b-%Y}" in r.text[:600]:          # some holiday files hold the session before
            (bh / f"{d}.csv").write_bytes(r.content); return None
        return str(d)
    todo = [d for d in (FIRST + dt.timedelta(days=i) for i in range((last - FIRST).days + 1))   # weekends too: Budget, Muhurat
            if not (bh / f"{d}.csv").exists() and str(d) not in closed]
    with ThreadPoolExecutor(3) as ex:
        closed |= {x for x in ex.map(one, todo) if x}
    none.write_text("\n".join(sorted(closed)))
    days = sorted(p.stem for p in bh.glob("*.csv"))
    for x in sorted({min(q for q in days if q[:7] == m) for m in {q[:7] for q in days}} | {days[-1]}):
        p = mc / f"{x}.csv"
        if not p.exists():
            r = get(f"https://nsearchives.nseindia.com/archives/equities/bhavcopy/pr/PR{dt.date.fromisoformat(x):%d%m%y}.zip")
            if r.status_code != 200:
                print("  no market-cap report", x); continue
            z = zipfile.ZipFile(io.BytesIO(r.content))
            nm = [n for n in z.namelist() if re.match(r"(?i)(.*/)?mcap.*\.csv$", n)]
            if nm:
                p.write_bytes(z.read(nm[0]))
            time.sleep(0.4)
    (MK / "symbolchange.csv").write_bytes(get("https://nsearchives.nseindia.com/content/equities/symbolchange.csv").content)
    rows, a, end = set(), FIRST, last + dt.timedelta(days=1)
    while a <= end:
        b = min(a + dt.timedelta(days=60), end)           # NSE cuts long ranges short
        for x in get(CA_URL, HDR, {"index": "equities", "from_date": f"{a:%d-%m-%Y}", "to_date": f"{b:%d-%m-%Y}"}).json():
            if x.get("series") in ("EQ", "BE") and x.get("exDate") not in (None, "", "-"):
                rows.add((x["symbol"].strip(), str(dt.datetime.strptime(x["exDate"], "%d-%b-%Y").date()), " ".join(x["subject"].split())))
        a = b + dt.timedelta(days=1); time.sleep(1)
    (MK / "actions.json").write_text(json.dumps(sorted(rows)))


def renames():
    """old symbol -> current symbol, following chains."""
    m = {}
    for r in csv.reader(io.StringIO((MK / "symbolchange.csv").read_text(errors="replace"))):
        try:
            when = dt.datetime.strptime(r[3].strip().title(), "%d-%b-%Y").date()
        except (IndexError, ValueError):
            continue
        if when >= FIRST:
            m[r[1].strip()] = r[2].strip()
    def end(s):
        seen = set()
        while s in m and s not in seen:
            seen.add(s); s = m[s]
        return s
    return {s: end(s) for s in m}


def load(names, ratio, is_other):
    """Adjusted closes, turnover (cr) and market cap (cr), sessions x symbols. NaN = not traded in EQ that day."""
    files = sorted((MK / "bhav").glob("*.csv")); days = [f.stem for f in files]; at = {}
    O, C, T = [], [], []
    for f in files:
        rd = csv.reader(io.StringIO(f.read_text(errors="replace"))); h = [x.strip() for x in next(rd)]
        i = {c: h.index(c) for c in ("SYMBOL", "SERIES", "OPEN_PRICE", "CLOSE_PRICE", "TURNOVER_LACS")}
        o, c, t = {}, {}, {}
        for r in rd:
            if len(r) < len(h) or r[i["SERIES"]].strip() != "EQ":
                continue
            s = r[i["SYMBOL"]].strip(); s = names.get(s, s)
            try:
                x, y = float(r[i["OPEN_PRICE"]]), float(r[i["CLOSE_PRICE"]])
            except ValueError:
                continue
            if x > 0 and y > 0:
                o[s], c[s] = x, y
                try: t[s] = float(r[i["TURNOVER_LACS"]]) / 100
                except ValueError: t[s] = 0.0
                at.setdefault(s, len(at))
        O.append(o); C.append(c); T.append(t)
    mat = lambda L: np.array([[d.get(s, np.nan) for s in at] for d in L])
    O, C, T = mat(O), mat(C), mat(T); raw = C.copy(); syms = list(at); bad, gaps = [], []
    act = {}
    for s, d, x in json.loads((MK / "actions.json").read_text()):
        act.setdefault(names.get(s, s), {}).setdefault(d, set()).add(x)
    for s, ev in act.items():
        if s not in at:
            continue
        j = at[s]; ok = np.flatnonzero(~np.isnan(raw[:, j]))
        for a, b in zip(ok[:-1], ok[1:]):                 # same tests as Lens compute.adjust()
            sub = [x for d, xs in ev.items() if days[a] < d <= days[b] for x in xs]
            if not sub:
                continue
            R = float(np.prod([ratio(x) or 1 for x in sub])); pc, o = raw[a, j], O[b, j]
            if abs(R - 1) > 1e-9 and not 0.65 < o * R / pc < 1.5:
                bad.append((s, days[b], R, sub)); R = 1.0
            if o * R / pc < 0.86 and any(is_other(x) for x in sub):
                R = pc / o
            C[:a + 1, j] /= R
    for j, s in enumerate(syms):                          # what NSE's list does not explain
        for b in np.flatnonzero(np.abs(np.log(O[1:, j] / raw[:-1, j])) > 0.5) + 1:
            if not any(days[b - 1] < d <= days[b] for d in act.get(s, {})):
                gaps.append((s, days[b], round(float(O[b, j] / raw[b - 1, j]), 3)))
    M = np.full_like(C, np.nan); reps = []
    for f in sorted((MK / "mcap").glob("*.csv")):
        v = np.full(len(syms), np.nan)
        for r in csv.reader(io.StringIO(f.read_text(errors="replace"))):
            s = names.get(r[1].strip(), r[1].strip()) if len(r) > 9 else None
            if s in at and r[2].strip() == "EQ":
                try: v[at[s]] = float(r[9]) / 1e7
                except ValueError: pass
        reps.append((days.index(f.stem), v))
    for i in range(len(days)):                            # last report on or before the day, moved with the price
        k = max(0, bisect.bisect_right([r[0] for r in reps], i) - 1); ri, v = reps[k]
        M[i] = v * C[i] / C[ri]
    return days, syms, C, T, M, bad, gaps


def rank(days, syms, C, T, M, ind):
    """Per industry: rank and 1M return at each close."""
    has = ~np.isnan(C); run = np.zeros(C.shape, int)
    for i in range(len(days)):
        run[i] = np.where(has[i], (run[i - 1] if i else 0) + 1, 0)
    names = sorted({ind[s] for s in syms if ind.get(s)}); g = np.array([names.index(ind[s]) if ind.get(s) else -1 for s in syms])
    R = np.full((len(days), len(names)), np.nan); V = R.copy(); cnt = np.zeros(R.shape, int)
    for i in range(MIN_RUN - 1, len(days)):
        ok = (run[i] >= MIN_RUN) & (np.nanmean(np.nan_to_num(T[i - 19:i + 1]), axis=0) >= MIN_T20) & (np.nan_to_num(M[i]) >= MIN_MCAP) & (g >= 0)
        r = (C[i] / C[i - K] - 1) * 100
        n = np.bincount(g[ok], minlength=len(names)); cnt[i] = n
        with np.errstate(invalid="ignore", divide="ignore"):
            v = np.bincount(g[ok], weights=r[ok], minlength=len(names)) / n
        V[i] = v; q = np.flatnonzero(n >= MIN_MEMBERS)
        R[i, q[np.argsort(-v[q], kind="stable")]] = np.arange(1, len(q) + 1)
    return names, R, V, cnt


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--year", type=int, default=2025)
    ap.add_argument("--lens", default=str(ROOT.parent.parent / "DhanHq/other_analysis/sector_rotation/scripts"))
    ap.add_argument("--last", default=str(dt.date.today() - dt.timedelta(days=1))); ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args(); lens = Path(a.lens)
    if not a.no_fetch:
        fetch(dt.date.fromisoformat(a.last))
    sys.path.insert(0, str(lens)); import corp_actions as lens_ca       # Lens's own split/bonus reader
    ind = {s: ((v or {}).get("CO") or {}).get("INDUSTRY") or None for s, v in json.loads((lens / "dhan_info.json").read_text()).items()}
    nm = renames(); ind = {nm.get(s, s): i for s, i in ind.items()}
    days, syms, C, T, M, bad, gaps = load(nm, lens_ca.ratio, lens_ca.is_other)
    names, R, V, cnt = rank(days, syms, C, T, M, ind)
    from .ppvol import page_daily
    page = page_daily(a.year); of = {s: ind.get(nm.get(s, s)) for s in page}
    lo, hi = min(r[0][0] for r in page.values()), max(r[-1][0] for r in page.values())
    i0 = max(0, bisect.bisect_left(days, lo) - 1); i1 = bisect.bisect_right(days, hi)
    use = sorted({x for x in of.values() if x})
    num = lambda x, f: None if np.isnan(x) else f(float(x))
    out = {"days": days[i0:i1], "n": [int(np.nanmax(R[i])) if not np.isnan(R[i]).all() else 0 for i in range(i0, i1)],
           "ind": {x: {"r": [num(R[i, names.index(x)], int) for i in range(i0, i1)], "v": [num(V[i, names.index(x)], lambda q: round(q, 1)) for i in range(i0, i1)],
                       "m": [int(cnt[i, names.index(x)]) for i in range(i0, i1)]} for x in use},
           "of": {s: x for s, x in sorted(of.items()) if x}}
    p = ROOT / "inputs" / f"industry_rank_{a.year}.json"; p.write_text(json.dumps(out, separators=(",", ":")))
    print(f"  {len(days)} sessions {days[0]}..{days[-1]}, {len(syms)} symbols, {len(names)} industries; ranked per day {min(x for x in out['n'] if x)}-{max(out['n'])}")
    print("  no industry:", [s for s, x in of.items() if not x]); print(f"  listed ratio not confirmed by price: {len(bad)}", bad[:4]); print(f"  gaps NSE does not explain: {len(gaps)}", gaps[:12])
    print(f"  wrote {p.name} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
