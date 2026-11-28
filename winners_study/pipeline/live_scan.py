"""Live scan, step 2: apply the 2025 winner pattern to today's market.

For every liquid stock (live_fetch), measured at the latest session:

Stage tags
- Breakout:     close above the prior 50-session high on >= 2x the 50-day average volume,
                in the last 10 sessions.
- New 52w high: close above the prior 250-session high in the last 20 sessions, with
                close > 50-day > 200-day average.
- RS leader:    relative strength (close / Nifty Smallcap 250) at a 52-week high in the
                last 10 sessions while price is still at least 5% below its own 52-week
                high (RS led price in 26 of 30 of the 2025 winners).

A stock is a candidate if it has a stage tag and closes above its 50-day average. Candidates
are scored on nine checks (below), the top `live.max_candidates` keep a full chart, and their
quarterly results (Screener) and result dates (NSE board meetings) are fetched.
"""
import json, re
import numpy as np, pandas as pd
from .common import CACHE
from .analyze import _jsonable, qdate, result_date, yoy
from . import fetch_screener, fetch_result_dates

CHECKS = [("rs_new_high", "RS at a 52-week high (last 10 sessions)"),
          ("rs_lead", "RS at a high while price is still below its own"),
          ("trend", "Close > 50-day > 150-day > 200-day, 200-day rising"),
          ("near_high", "Within 15% of the 52-week high"),
          ("bo_volume", "Breakout on >= 2x volume (last 10 sessions)"),
          ("accumulation", "Up-volume > down-volume (50 sessions)"),
          ("mb_recent", "Momentum burst in the last 10 sessions"),
          ("earnings", "Earnings acceleration or turnaround"),
          ("market", "Market regime: uptrend")]


def _ema(v, n):
    k, o, e, s = 2 / (n + 1), [], None, 0
    for i, x in enumerate(v):
        if e is None:
            s += x
            if i == n - 1: e = s / n
            o.append(e)
        else:
            e = x * k + e * (1 - k); o.append(e)
    return o


def regime_now(ix):
    c = ix.close.tolist(); e10, e20 = _ema(c, 10), _ema(c, 20)
    raw = [None if a is None or b is None else ("G" if x > a and x > b else "R" if x < a and x < b else "A") for x, a, b in zip(c, e10, e20)]
    s, since = None, None
    for i, r in enumerate(raw):
        if r and i > 0 and r == raw[i - 1] and r != s:
            s, since = r, str(ix.date.iloc[i].date())
    return s, since


def _signals(d):
    pc = d.close.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    avg = d.volume.rolling(21).mean(); chg = (d.close / pc - 1) * 100
    cc = ((d.close - d.open) / (d.high - d.open) * 100).where(d.high > d.open, -1)
    mb = (d.volume > avg * 1.4) & (chg > 4) & (cc > 70)
    return mb


def measure(sym, d, ix, tv_cr):
    d = d.set_index("date").sort_index(); d = d[~d.index.duplicated()]
    if len(d) < 260: return None
    for n in (50, 150, 200): d[f"sma{n}"] = d.close.rolling(n).mean()
    d["v50"] = d.volume.rolling(50).mean()
    ixa = ix.set_index("date").close.reindex(d.index).ffill()
    rs = d.close / ixa; d["rs"] = rs / rs.dropna().iloc[0] * 100
    n = len(d) - 1; c = d.iloc[n]
    if not (c.close > c.sma50): return None
    hi52 = d.high.iloc[n - 249:n + 1].max(); pct_from_hi = (c.close / hi52 - 1) * 100
    # stage tags
    bo = None
    for k in range(n - 9, n + 1):
        prior = d.iloc[k - 50:k]
        if d.close.iloc[k] > prior.high.max() and d.volume.iloc[k] >= 2 * d.v50.iloc[k - 1]: bo = k
    nh = None
    for k in range(n - 19, n + 1):
        if d.close.iloc[k] > d.high.iloc[k - 250:k].max(): nh = k
    trend_ok = bool(c.close > c.sma50 > c.sma150 > c.sma200 and d.sma200.iloc[n] > d.sma200.iloc[n - 20])
    rs_hi_k = None
    for k in range(n - 9, n + 1):
        if d.rs.iloc[k] >= d.rs.iloc[k - 250:k].max(): rs_hi_k = k
    rs_lead = rs_hi_k is not None and pct_from_hi <= -5
    tags = []
    if bo is not None: tags.append("Breakout")
    if nh is not None and trend_ok: tags.append("New 52w high")
    if rs_lead: tags.append("RS leader")
    if not tags: return None
    # context for the chart and checks
    w = d.iloc[n - 249:n + 1]; L = w.low.idxmin(); iL = d.index.get_loc(L)
    pre = d.iloc[max(0, iL - 250):iL + 1]; dd = (1 - d.low.iloc[iL] / pre.high.max()) * 100
    kb = bo if bo is not None else n
    p50 = d.iloc[kb - 50:kb]; chg = p50.close.diff()
    ud = p50.volume[chg > 0].sum() / max(1, p50.volume[chg < 0].sum())
    mb = _signals(d.reset_index())
    rs_gain = ((c.close / d.low.iloc[iL] - 1) - (ixa.iloc[n] / ixa.iloc[iL] - 1)) * 100
    base = d.iloc[max(0, kb - 60):kb] if bo is not None else d.iloc[n - 60:n]
    rec = dict(stock=sym, tier="L", tags=tags, as_of=str(d.index[n].date()), tv30_cr=tv_cr,
               calc_return=round((c.close / d.low.iloc[iL] - 1) * 100, 1), low_date=str(L.date()),
               bo_date=str(d.index[kb].date()), no_bo=bo is None, nh_date=str(d.index[nh].date()) if nh is not None else None,
               high_date=str(d.index[n].date()), days_low_to_bo=(d.index[kb] - L).days,
               gained_before_bo=round((d.close.iloc[kb] / d.low.iloc[iL] - 1) * 100, 1),
               bo_to_high=round((c.close / d.close.iloc[kb] - 1) * 100, 1),
               nh_to_high=round((c.close / d.close.iloc[nh] - 1) * 100, 1) if nh is not None else None,
               nh_gained_from_low=None, nh_vol_x=round(float(d.volume.iloc[nh] / d.v50.iloc[nh - 1]), 1) if nh is not None else None,
               bo_vol_x=round(float(d.volume.iloc[kb] / d.v50.iloc[kb - 1]), 1), bo_gap=round(float((d.open.iloc[kb] / d.close.iloc[kb - 1] - 1) * 100), 1),
               drawdown_into_low=round(float(dd), 1), rs_gain_low_to_bo=round(float(rs_gain), 1), held_higher_low=None,
               updown_vol=round(float(ud), 2), median_turnover_cr=tv_cr, pct_from_hi=round(float(pct_from_hi), 1),
               rs_hi_date=str(d.index[rs_hi_k].date()) if rs_hi_k is not None else None,
               base_start=str(base.index[0].date()), base_hi=float(base.high.max()), base_lo=float(base.low.min()),
               mb_recent=bool(mb.iloc[n - 9:n + 1].any()), trend_ok=trend_ok,
               rs_3m=round(float((d.rs.iloc[n] / d.rs.iloc[n - 63] - 1) * 100), 1))
    return rec, d


def run(cfg):
    live = cfg.get("live", {}); out = CACHE / "live"
    uni = json.loads((out / "universe.json").read_text())
    ix = pd.read_csv(out / "INDEX.csv", parse_dates=["date"]).drop_duplicates("date", keep="last").sort_values("date")
    reg, reg_since = regime_now(ix)
    cands, frames = [], {}
    for p in sorted((out / "prices").glob("*.csv")):
        sym = p.stem
        if sym not in uni: continue
        d = pd.read_csv(p, parse_dates=["date"])
        m = measure(sym, d, ix, uni[sym]["tv_cr"])
        if m: cands.append(m[0]); frames[sym] = m[1]
    print(f"  candidates before scoring: {len(cands)}  (market regime: {reg} since {reg_since})")
    # pre-rank without earnings, keep a pool, then fetch fundamentals for the pool only
    for r in cands:
        r["checks"] = {"rs_new_high": r["rs_hi_date"] is not None, "rs_lead": "RS leader" in r["tags"], "trend": r["trend_ok"],
                       "near_high": r["pct_from_hi"] >= -15, "bo_volume": not r["no_bo"] and r["bo_vol_x"] >= 2,
                       "accumulation": r["updown_vol"] > 1, "mb_recent": r["mb_recent"], "earnings": None, "market": reg == "G"}
        r["pre"] = sum(1 for v in r["checks"].values() if v)
    cands.sort(key=lambda r: (-r["pre"], -r["rs_3m"]))
    pool = cands[: int(live.get("max_candidates", 40) * 1.5)]
    scr_store = out / "screener.json"
    scr = json.loads(scr_store.read_text()) if scr_store.exists() else {}
    for r in pool:
        if r["stock"] in scr: continue
        scr.update(fetch_screener.fetch_one(r["stock"], min_year=int(r["as_of"][:4]) - 1))
        scr_store.write_text(json.dumps(scr))
    y = int(cands[0]["as_of"][:4]) if cands else 2026
    rd = fetch_result_dates.fetch([r["stock"] for r in pool], f"01-01-{y-2}", f"31-12-{y}", out / "result_dates.json")
    for r in pool:
        sc = scr.get(r["stock"]) or {}; q = sc.get("q", []); eq = []
        for k, lbl in enumerate(q):
            try: qe = qdate(lbl)
            except Exception: continue
            act = (rd.get(r["stock"]) or {}).get(lbl)
            eq.append({"q": lbl, "rd": act or str(result_date(qe).date()), "est": act is None,
                       "sales_yoy": yoy(sc.get("sales") or [], q, k), "np_yoy": yoy(sc.get("np") or [], q, k)})
        d = frames[r["stock"]]
        for e in eq:
            if e["est"]: continue
            j = d.index.searchsorted(pd.Timestamp(e["rd"]))
            if j <= 0 or j >= len(d): continue
            k2 = j + 1 if j + 1 < len(d) and d.volume.iloc[j + 1] > d.volume.iloc[j] else j
            e.update(react_date=str(d.index[k2].date()), react=round(float((d.close.iloc[k2] / d.close.iloc[k2 - 1] - 1) * 100), 1),
                     react_vx=round(float(d.volume.iloc[k2] / d.v50.iloc[k2 - 1]), 1) if d.v50.iloc[k2 - 1] else None)
        r["earnings"] = eq
        seen = [e for e in eq if e["np_yoy"] is not None and pd.Timestamp(e["rd"]) <= pd.Timestamp(r["as_of"])][-3:]
        acc = sum(1 for e in seen if e["np_yoy"] >= 25 and (e["sales_yoy"] or 0) >= 10)
        r["earn_type"] = "Accelerating" if acc >= 2 else ("Turnaround" if any(e["np_yoy"] == 999 for e in seen) or acc == 1 else "Weak / none")
        r["checks"]["earnings"] = r["earn_type"] != "Weak / none"
        r["score"] = sum(1 for v in r["checks"].values() if v)
        r["industry"] = (sc.get("about") or "").split(".")[0][:60] if sc.get("about") else "Live candidate"
        r["industry"] = re.sub(r"^About\s+", "", r["industry"])
        r["about"] = (sc.get("about") or "")[:400]
        r["bo_after_result"] = None; r["nh_after_result"] = None
    pool.sort(key=lambda r: (-r["score"], -r["rs_3m"]))
    keep = pool[: live.get("max_candidates", 40)]
    ixs = ix.set_index("date")
    charts = {}
    for r in keep:
        d = frames[r["stock"]]; cs = d.iloc[-330:]
        r2 = lambda v: None if pd.isna(v) else round(float(v), 2)
        ixc = ixs.close.pct_change() * 100
        rows = []
        for t, x in cs.iterrows():
            o = ixs.loc[t] if t in ixs.index else None
            rows.append([str(t.date()), r2(x.open), r2(x.high), r2(x.low), r2(x.close), int(x.volume), r2(x.sma50), r2(x.sma200), r2(x.v50), r2(x.rs),
                         r2(o.close) if o is not None else None, r2(ixc.get(t)) if o is not None else None,
                         r2(o.open) if o is not None else None, r2(o.high) if o is not None else None, r2(o.low) if o is not None else None])
        charts[r["stock"]] = rows
        r.pop("pre", None)
    meta = {"as_of": keep[0]["as_of"] if keep else None, "regime": reg, "regime_since": reg_since,
            "universe": len(uni), "liquid": sum(1 for v in uni.values() if v.get("tv_cr") and v["tv_cr"] >= live.get("min_turnover_cr", 25)),
            "tagged": len(cands), "min_turnover_cr": live.get("min_turnover_cr", 25), "checks": CHECKS}
    (out / "live.json").write_text(json.dumps({"meta": meta, "stocks": keep}, default=_jsonable))
    (out / "live_charts.json").write_text(json.dumps(charts))
    print(f"  kept {len(keep)} candidates; top: {', '.join(r['stock'] + ' ' + str(r['score']) for r in keep[:8])}")
