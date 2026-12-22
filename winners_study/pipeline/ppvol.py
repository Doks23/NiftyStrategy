"""PP VOL: the owner's 1-minute pocket-pivot breakout (NSE equity, long only).

    python -m winners_study.pipeline.ppvol --year 2025          # needs cache/intraday (fetch_intraday)

Writes inputs/ppvol_<year>.json: one record per stock-day that FILLED, and per-day outcome counts.
The page draws a diamond on each filled day and judges it on daily closes (template.html).

Where the owner's spec (2026-12-13) is explicit it is followed; where it is silent the owner's
own backtester (DhanHq backtesting/backtest/pp.py) is followed, marked [pp.py].

DATA     1-min bars, stamped at bar start, 09:15-15:29 IST. Daily candles from the page.
         Volumes on one share basis (NSE split/bonus events: earlier volume / price factor);
         1-min prices on the daily candles' basis.
         [pp.py] The 09:15 bar also gets the day's volume missing from the 1-min bars
         (pre-open auction): daily volume - sum of 1-min volume, if positive.
POCKET   green bar with volume > largest RED-bar volume of the previous 20 bars, the window
PIVOT    running back into earlier sessions. Green/red = close vs open; the 09:15 bar uses close
         vs the previous day's close. Equal = neither.
VolEMA   [pp.py] EMA(50) of 1-min volume, continuous across sessions, value includes the bar.
RVOL     today's cumulative volume through the bar / mean daily volume of the 21 previous sessions x 100.
SIGNAL   PP1 = first pivot from 09:16 with RVOL >= 1% and vol >= 1.5 x VolEMA (pivot 1).
         Every later pivot counts. Trigger = first pivot numbered >= 3 with vol >= 90% of PP1,
         vol >= 2 x VolEMA, RVOL >= 8%. Every pivot used must start before 10:00.
FILTERS  skip: previous close > 1.10 x SMA10 of daily closes (through the previous day);
         (day high through the trigger bar - previous close) / previous close > 6%;
         [pp.py] day low through the fill bar more than 1% (strictly) below the previous day's low.
ENTRY    level = day high through the trigger bar. First later bar starting before 10:00 with
         high > level: [pp.py] fill = max(level + 1 tick, open); spec: limit = level + 0.15%.
         If that bar opens beyond the limit the order rests: it fills at the limit when price comes back
         to it before 10:00 (at the open when a later bar opens below it), else no trade. [owner, 2026-12-22]
STOP     day low through the trigger bar, clamped to 1.5%-2.0% below entry, [pp.py] floored to tick;
         when the 2.0% cap binds, the first tick inside it (flooring would breach the cap).
"""
import argparse, json, math, re, datetime as dt
import numpy as np, pandas as pd
from .common import ROOT
from . import corp_actions

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SPEC = dict(lookback=20, ema=50, ref_from=1, until=45, rvol1=1.0, vx1=1.5, need=3, ratio=0.90, vx2=2.0, rvol2=8.0,
            ext_sma=10, ext_pct=10.0, run_pct=6.0, run_on="level", prevlow_pct=1.0, limit_pct=0.15,
            min_sl=1.5, max_sl=2.0, stop_to="trigger", open_vs_prev=True, gap_cap=0.05, stop_cap_up=True, prevlow_strict=True)
# pp.py's own rules with the spec's thresholds: used only to cross-check the mechanics against pp.find_signal
COMPAT = dict(SPEC, gap_cap=None, stop_cap_up=False, prevlow_strict=False, ext_pct=0, run_on="entry", limit_pct=0, stop_to="fill", open_vs_prev=False)


def hm(m):
    return f"{9 + (15 + int(m)) // 60:02d}:{(15 + int(m)) % 60:02d}"


def frame(sym, daily, events, P=SPEC):
    """All 1-min bars of one symbol with the pivot columns, on one price/volume basis."""
    z = np.load(ROOT / "cache" / "intraday" / f"{sym}.npz")
    ts = pd.to_datetime(z["t"], unit="s", utc=True).tz_convert("Asia/Kolkata")
    f = pd.DataFrame({"ts": ts, "open": z["o"], "high": z["h"], "low": z["l"], "close": z["c"], "volume": z["v"].astype(float)})
    return build(f, daily, events, P)


def build(f, daily, events, P=SPEC):
    """1-min frame (ts IST, open, high, low, close, volume) -> pivot columns on one basis."""
    f["m"] = (f.ts.dt.hour - 9) * 60 + f.ts.dt.minute - 15
    f = f[(f.m >= 0) & (f.m < 375)].reset_index(drop=True)
    f["date"] = f.ts.dt.strftime("%Y-%m-%d")
    dd = {r[0]: r for r in daily}
    f = f[f.date.isin(dd)].reset_index(drop=True)
    pf = {d: float(np.prod([e["factor"] for e in events if d < e["ex"]])) if events else 1.0 for d in dd}
    # Basis, measured per day from the data (Dhan's adjustments differ between daily and 1-min bars):
    #  - Dhan daily prices carry every split/bonus and also undocumented adjustments (demergers: STLTECH,
    #    DBREALTY); daily volume carries none.
    #  - The 1-min bars carry some splits/bonuses (price and volume together) and no demerger adjustment.
    # applied = factor Dhan applied to a day's 1-min bars, read from 1-min volume vs raw daily volume, per
    #   stretch between documented ex-dates (robust to block-deal days), snapped to a product of the
    #   pending documented factors.  raw traded price = 1-min price / applied.
    # to_chart = daily (chart) price / raw price, measured from the day's own O/H/L/C.
    # The engine runs on raw prices (true tick grid, true limit); levels are converted to the chart basis.
    # Volume goes on today's share count: raw volume / pf.
    g = f.groupby("date").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), v=("volume", "sum"))
    exs = sorted({e["ex"] for e in events})
    seg = lambda d: sum(1 for x in exs if x <= d)
    def snap(want, d):
        pend = [e["factor"] for e in events if d < e["ex"]]
        cand = {float(np.prod([x for i, x in enumerate(pend) if m >> i & 1])) for m in range(1 << len(pend))}
        return min(cand, key=lambda c: abs(np.log(want / c))) if want > 0 else 1.0
    vr = pd.Series({d: dd[d][5] / r.v for d, r in g.iterrows() if r.v and dd[d][5]})   # raw daily / 1-min volume ~ applied
    seg_med = vr.groupby(vr.index.map(seg)).median()
    applied, to_chart, bad, flags = {}, {}, set(), []
    for d, r in g.iterrows():
        ap_ = snap(seg_med.get(seg(d), 1.0), d) if events else 1.0
        # open/high/low only: NSE's official close is the last-30-minute VWAP, not the last 1-min close
        est = np.array([dd[d][1] / r.o, dd[d][2] / r.h, dd[d][3] / r.l]) * ap_
        k = float(np.median(est))
        if np.ptp(np.log(est)) > 0.02:                       # O/H/L/C disagree: the 1-min day is not the daily bar
            bad.add(d); flags.append((d, "price mismatch", [round(float(x), 4) for x in est]))
        if abs(np.log(k)) < 0.003:
            k = 1.0
        elif events and abs(np.log(k / pf[d])) < 0.01:
            k = pf[d]                                        # the documented split/bonus factor, exactly
        else:
            flags.append((d, "undocumented adjustment", round(k, 4)))
        applied[d], to_chart[d] = ap_, k
        cover = r.v * ap_ / dd[d][5] if dd[d][5] else 1           # share of the day's volume in the 1-min bars
        if not 0.6 < cover < 1.05:
            flags.append((d, "volume", round(cover, 3)))
    # an adjustment lasts: a factor seen on one day only (neither neighbour within 1%) is bad data, not a basis
    ds = sorted(to_chart)
    for i, d in enumerate(ds):
        k = to_chart[d]
        if k != 1.0 and k != pf[d] and not any(0 <= j < len(ds) and abs(np.log(to_chart[ds[j]] / k)) < 0.01 for j in (i - 1, i + 1)):
            bad.add(d); flags.append((d, "one-day price factor", round(k, 4)))
    # bad days stay in the frame so the 20-bar window and VolEMA run through them; run_symbol does not trade them
    a_ = f.date.map(applied)
    for k in ("open", "high", "low", "close"):
        f[k] = f[k] / a_
    f["volume"] = f.volume * a_ / f.date.map(pf)
    f.attrs["basis_flags"], f.attrs["to_chart"], f.attrs["bad_days"] = flags, to_chart, bad
    # [pp.py] the 09:15 bar carries the volume the 1-min bars miss
    day_sum = f.groupby("date").volume.transform("sum")
    dvol = f.date.map(lambda d: dd[d][5] / pf[d])
    gap = (dvol - day_sum).clip(lower=0)
    # volume the 1-min bars miss is mostly the pre-open auction (known at 09:15); a block deal later in the day
    # would be look-ahead, so the 09:15 bar absorbs at most 5% of the day (changes 1 of 2,439 trades vs uncapped)
    if P.get("gap_cap") is not None:
        gap = gap.clip(upper=dvol * P["gap_cap"])
    first_bar = f.groupby("date").cumcount() == 0
    f.loc[first_bar, "volume"] += gap[first_bar]
    # colours: close vs open; the 09:15 bar vs the previous day's close
    dates = [r[0] for r in daily]; prevc = {dates[i]: daily[i - 1][4] for i in range(1, len(dates))}
    ref = f.open.copy()
    if P["open_vs_prev"]:
        m0 = f.m == 0
        ref[m0] = f.loc[m0, "date"].map(lambda d: prevc.get(d, np.nan) / to_chart[d])   # chart basis -> raw
    f["up"], f["down"] = (f.close > ref).fillna(False), (f.close < ref).fillna(False)
    red = f.volume.where(f.down, 0.0)
    f["max_red"] = red.shift(1).rolling(P["lookback"], min_periods=P["lookback"]).max()
    f["pp"] = f.up & (f.volume > f.max_red)
    f["vol_ema"] = f.volume.ewm(span=P["ema"], adjust=False).mean()
    f["ema50"] = f.close.ewm(span=P["ema"], adjust=False).mean()   # unused by the rules; kept for pp.find_signal
    return f, pf


def day_inputs(daily, pf):
    """date -> previous close / low, SMA10 through the previous day, 21-day average volume (share basis)."""
    out = {}
    for k in range(1, len(daily)):
        d = daily[k][0]
        av = np.mean([daily[i][5] / pf[daily[i][0]] for i in range(k - 21, k)]) if k >= 21 else None
        sma = np.mean([daily[i][4] for i in range(k - 10, k)]) if k >= 10 else None
        out[d] = dict(prev_close=daily[k - 1][4], prev_low=daily[k - 1][3], sma10=sma, avg_vol=av)
    return out


def find(day, tick, x, P=SPEC):
    """One session (rows of `frame`). Returns (trade | None, reason)."""
    pc, plow, avg = x["prev_close"], x["prev_low"], x["avg_vol"]
    if avg is None or (P["ext_pct"] and x["sma10"] is None):
        return None, "not enough daily history"
    if P["ext_pct"] and pc > x["sma10"] * (1 + P["ext_pct"] / 100):
        return None, "prev close > 10% above SMA10"
    hi, lo, op = day.high.to_numpy(), day.low.to_numpy(), day.open.to_numpy()
    vol, pp, ve, m = day.volume.to_numpy(), day.pp.to_numpy(), day.vol_ema.to_numpy(), day.m.to_numpy()
    cum = np.cumsum(vol); rv = cum / avg * 100; n = len(day)
    ref = None
    for i in range(n):
        if m[i] >= P["until"]:
            break
        if m[i] >= P["ref_from"] and pp[i] and rv[i] >= P["rvol1"] and vol[i] >= P["vx1"] * ve[i]:
            ref = i; break
    if ref is None:
        return None, "no PP1 before 10:00"
    seen, two = 1, None
    for j in range(ref + 1, n):
        if m[j] >= P["until"]:
            break
        if not pp[j]:
            continue
        seen += 1
        if seen >= P["need"] and vol[j] >= P["ratio"] * vol[ref] and vol[j] >= P["vx2"] * ve[j] and rv[j] >= P["rvol2"]:
            two = j; break
    if two is None:
        return None, "no trigger pivot before 10:00"
    level = float(hi[:two + 1].max()); lod_t = float(lo[:two + 1].min())
    if P["run_on"] == "level" and P["run_pct"] and (level - pc) / pc * 100 > P["run_pct"]:
        return None, "up > 6% at the trigger"
    # the limit, on the tick grid
    lim = max(math.floor(level * (1 + P["limit_pct"] / 100) / tick + 1e-9) * tick, level + tick) if P["limit_pct"] else math.inf
    resting = False                                  # gapped past the limit: the order waits in the market
    for k in range(two + 1, n):
        if m[k] >= P["until"]:
            break
        if resting:
            if lo[k] > lim + 1e-9:
                continue
            entry = min(lim, float(op[k]))
        elif hi[k] <= level:
            continue
        elif op[k] > lim + 1e-9:
            resting = True
            if lo[k] > lim + 1e-9:
                continue
            entry = lim                              # came back to the limit within the same minute
        else:
            entry = max(level + tick, float(op[k]))
        below = (plow - float(lo[:k + 1].min())) / plow * 100
        if P["prevlow_pct"] and (below > P["prevlow_pct"] if P.get("prevlow_strict") else below >= P["prevlow_pct"]):   # spec: "more than 1%"
            return None, "broke the previous low by 1%"
        lod = lod_t if P["stop_to"] == "trigger" else float(lo[:k].min())
        stop = min(lod, entry * (1 - P["min_sl"] / 100))
        stop = max(stop, entry * (1 - P["max_sl"] / 100))
        stop = math.floor(stop / tick + 1e-9) * tick
        cap = entry * (1 - P["max_sl"] / 100)
        if P.get("stop_cap_up") and stop < cap - 1e-9:      # flooring went past the 2.0% cap: the first tick inside it
            stop = math.ceil(cap / tick - 1e-9) * tick
        if P["run_on"] == "entry" and P["run_pct"] and (entry - pc) / pc * 100 > P["run_pct"]:
            return None, "Max Run"
        return dict(**({"rest": 1} if resting else {}), k=k, pp1=hm(m[ref]), trig=hm(m[two]), n=seen, fill=hm(m[k]), level=round(level, 2),
                    entry=round(entry, 2), sl=round(stop, 2), lod=round(lod, 2),
                    rvol=round(float(rv[two]), 1), vx=round(float(vol[two] / ve[two]), 2),
                    ratio=round(float(vol[two] / vol[ref] * 100), 1),
                    sl_day=bool((lo[k + 1:] < stop).any())), "filled"
    return None, "gapped past the limit, never came back" if resting else "level not taken out before 10:00"


def run_symbol(sym, daily, events, tick, P=SPEC):
    f, pf = frame(sym, daily, events, P)
    X = day_inputs(daily, pf)
    trades, why = [], {}
    have = set(f.date)
    why["no 1-min bars"] = sum(1 for r in daily if r[0] in X and r[0] not in have)
    why["1-min bars do not match the daily bar"] = len(f.attrs["bad_days"])
    tc = f.attrs["to_chart"]
    for d, g in f.groupby("date", sort=True):
        if d not in X or d in f.attrs["bad_days"]:
            continue
        k = tc[d]                                    # daily inputs are on the chart basis; the engine runs on raw prices
        x = dict(X[d], prev_close=X[d]["prev_close"] / k, prev_low=X[d]["prev_low"] / k,
                 sma10=None if X[d]["sma10"] is None else X[d]["sma10"] / k)
        t, reason = find(g.reset_index(drop=True), tick, x, P)
        why[reason] = why.get(reason, 0) + 1
        if t:
            t.pop("k"); t["d"] = d
            if k != 1.0:                             # keep the traded prices, show chart-basis prices
                t["raw"] = {q: t[q] for q in ("level", "entry", "sl", "lod")}; t["px"] = round(k, 4)
                for q in ("level", "entry", "sl", "lod"):
                    t[q] = round(t[q] * k, 2)
            trades.append(t)
    return trades, why, f.attrs["basis_flags"]


def page_daily(year):
    rep = ROOT / "reports" / f"winners_{year}.html"
    C = json.loads(re.search(r"\nconst C=(.*?);(?:[ \t]*//[^\n]*)?\n", rep.read_text()).group(1))
    daily = {}
    for s, rows in C.items():                    # union of a symbol's study and live copies
        k = s.replace(" (live)", "")
        mm = {r[0]: r for r in daily.get(k, [])}; mm.update({r[0]: r for r in rows}); daily[k] = [mm[d] for d in sorted(mm)]
    return daily


def ticks():
    sm = pd.read_csv(ROOT / "cache" / "scrip_master.csv", low_memory=False,
                     usecols=["SEM_EXM_EXCH_ID", "SEM_SEGMENT", "SEM_INSTRUMENT_NAME", "SEM_TRADING_SYMBOL", "SEM_TICK_SIZE"])
    sm = sm[(sm.SEM_EXM_EXCH_ID == "NSE") & (sm.SEM_SEGMENT == "E") & (sm.SEM_INSTRUMENT_NAME == "EQUITY")]
    return dict(zip(sm.SEM_TRADING_SYMBOL, sm.SEM_TICK_SIZE.astype(float) / 100))   # quoted in paise


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--year", type=int, default=2025); ap.add_argument("--only", default="")
    ap.add_argument("--dry", action="store_true", help="report only; do not write inputs/ppvol_<year>.json")
    a = ap.parse_args()
    daily, ev, tk = page_daily(a.year), corp_actions.load(a.year), ticks()
    only = set(filter(None, a.only.split(",")))
    res, why_all, missing, flags, notick = {}, {}, [], {}, []
    for s in sorted(daily):
        if only and s not in only:
            continue
        if not (ROOT / "cache" / "intraday" / f"{s}.npz").exists():
            missing.append(s); continue
        if s not in tk:
            notick.append(s)
        trades, why, fl = run_symbol(s, daily[s], ev.get(s, []), tk.get(s, 0.05))
        res[s] = trades
        if fl:
            flags[s] = fl
        for k, v in why.items():
            why_all[k] = why_all.get(k, 0) + v
    store = ROOT / "inputs" / f"ppvol_{a.year}.json"
    if not a.dry:
        store.write_text(json.dumps({"spec": SPEC, "trades": res, "days": why_all, "basis_flags": flags}, separators=(",", ":")))
    print(f"  {sum(len(v) for v in res.values())} filled trades on {len(res)} stocks")
    for k, v in sorted(why_all.items(), key=lambda x: -x[1]):
        print(f"    {v:6d}  {k}")
    print(f"  basis flags: {sum(len(v) for v in flags.values())} days on {len(flags)} stocks {dict((k, v[:3]) for k, v in list(flags.items())[:6])}")
    if notick:
        print(f"  no tick size in the scrip master (0.05 used): {notick}")
    if missing:
        print(f"  no 1-min data yet: {len(missing)} ({', '.join(missing[:8])}...)")


if __name__ == "__main__":
    main()
