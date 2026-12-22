"""Rule-by-rule checks of the PP VOL engine on hand-built 1-minute sessions.

    python -m winners_study.tests.test_ppvol
Each case builds two sessions of bars, changes one thing, and checks the clause it exercises.
"""
import datetime as dt
import pandas as pd
from winners_study.pipeline import ppvol as E

D0, D1 = "2025-01-09", "2025-01-10"


def session(day, bars):
    """bars: list of (minute, o, h, l, c, v); minutes not given are flat 100-share bars at the prior close."""
    out, last = [], None
    given = {b[0]: b for b in bars}
    px = bars[0][1] if bars else 100.0
    for m in range(375):
        if m in given:
            _, o, h, l, c, v = given[m]; px = c
        else:
            o = h = l = c = px; v = 100.0
        t = pd.Timestamp(f"{day} 09:15", tz="Asia/Kolkata") + pd.Timedelta(minutes=m)
        out.append((t, o, h, l, c, v))
    return out


def run(cur_bars, prev_bars=(), prev_close=100.0, prev_low=99.0, sma=100.0, avg_vol=10_000.0, tick=0.05, daily_vol=None):
    rows = session(D0, list(prev_bars) or [(0, 100, 100, 100, 100, 100), (300, 100, 100, prev_low, 100, 100)]) + session(D1, cur_bars)
    f = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    vol = lambda d: float(f[f.ts.dt.strftime("%Y-%m-%d") == d].volume.sum())
    def bar(d):   # the daily bar = the session's 1-min bars (the engine rejects days where they disagree)
        x = f[f.ts.dt.strftime("%Y-%m-%d") == d]
        return [d, x.open.iloc[0], x.high.max(), x.low.min(), x.close.iloc[-1], vol(d)]
    d0 = bar(D0); d0[4] = prev_close    # yesterday's official close as the case needs (the close is not basis-checked)
    d1 = bar(D1); d1[5] = daily_vol or d1[5]
    daily = [["2025-01-08", 100, 100, 100, 100, vol(D0)], d0, d1]
    g, pf = E.build(f, daily, [], E.SPEC)
    day = g[g.date == D1].reset_index(drop=True)
    x = dict(prev_close=prev_close, prev_low=prev_low, sma10=sma, avg_vol=avg_vol)
    return E.find(day, tick, x, E.SPEC), day


# a clean setup: PP1 09:20, pivot 2 09:30, pivot 3 (trigger) 09:40, first bar above the level 09:41
BASE = [(5, 100, 100.6, 100, 100.5, 2000), (15, 100.5, 100.9, 100.4, 100.8, 1500),
        (25, 100.8, 101.2, 100.7, 101.1, 2500), (26, 101.1, 101.4, 101.1, 101.3, 100), (30, 101.3, 101.5, 101.25, 101.45, 100)]
CASES = []


def case(fn):
    CASES.append(fn); return fn


@case
def clean_trade():
    (t, why), _ = run(BASE)
    assert t and (t["pp1"], t["trig"], t["n"], t["fill"]) == ("09:20", "09:40", 3, "09:41"), (t, why)
    assert t["level"] == 101.2 and t["entry"] == 101.25, t            # 09:41 opens 101.1 under the level, so entry = level + 1 tick


@case
def open_above_level_fills_at_open():
    b = BASE[:-2] + [(30, 101.3, 101.5, 101.25, 101.45, 100)]
    (t, why), _ = run(b[:3] + [(30, 101.3, 101.5, 101.25, 101.45, 100)])
    assert t and t["entry"] == 101.3, (t, why)                        # open 101.3 within limit 101.35


@case
def gap_beyond_limit_no_fill():
    (t, why), _ = run(BASE[:3] + [(30, 101.5, 101.6, 101.45, 101.5, 100)])   # limit = 101.2 x 1.0015 = 101.35
    assert t is None and why == "gapped past the limit, never came back", why


@case
def gap_beyond_limit_fills_when_price_returns():
    gap = (30, 101.5, 101.6, 101.45, 101.5, 100)
    (t, why), _ = run(BASE[:3] + [(30, 101.5, 101.6, 101.3, 101.5, 100)])                 # back within the same minute
    assert t and t["entry"] == 101.35 and t["fill"] == "09:45" and t["rest"] == 1, (t, why)
    (t, why), _ = run(BASE[:3] + [gap, (31, 101.45, 101.5, 101.35, 101.4, 100)])          # touches the limit later
    assert t and t["entry"] == 101.35 and t["fill"] == "09:46", (t, why)
    (t, why), _ = run(BASE[:3] + [gap, (31, 101.1, 101.2, 101.0, 101.1, 100)])            # opens below it: fills at the open
    assert t and t["entry"] == 101.1, (t, why)
    (t, why), _ = run(BASE[:3] + [gap, (45, 101.4, 101.4, 101.0, 101.1, 100)])            # back at 10:00: too late
    assert t is None, (t, why)


@case
def stop_clamped_to_min_and_max():
    (t, _), _ = run(BASE)
    assert t["sl"] == round(int(t["entry"] * 0.985 / 0.05 + 1e-9) * 0.05, 2) or t["sl"] <= t["entry"] * 0.985, t
    deep = [(1, 100, 100, 97, 99.9, 100)] + BASE                      # day low 97: 4% under -> capped at 2%
    (t2, _), _ = run(deep, prev_low=96)
    import math; assert t2 and abs(t2["sl"] - math.ceil(t2["entry"] * 0.98 / 0.05 - 1e-9) * 0.05) < 1e-6 and (1 - t2["sl"] / t2["entry"]) <= 0.02 + 1e-12, t2   # never wider than 2.0%


@case
def opening_bar_coloured_vs_prev_close():
    # 09:15 bar closes 100.2 above its open 100.0 but below the previous close 101 -> RED, so its volume
    # must be beaten by later pivots
    b = [(0, 100, 100.5, 99.8, 100.2, 9000)] + BASE
    _, day = run(b, prev_close=101.0, sma=101.0)
    assert bool(day.loc[0, "down"]) and not bool(day.loc[0, "up"])
    assert not bool(day.loc[5, "pp"])                                   # 2000 < 9000 red within 20 bars


@case
def window_reaches_into_previous_session():
    # a big red bar at 15:29 yesterday blocks a pivot at 09:16 today (within 20 bars)
    prev = [(0, 100, 100, 100, 100, 100), (374, 100.2, 100.2, 99.9, 100.0, 50_000)]
    _, day = run([(1, 100, 100.4, 100, 100.3, 3000)], prev_bars=prev)
    assert not bool(day.loc[1, "pp"])
    _, day2 = run([(30, 100, 100.4, 100, 100.3, 3000)], prev_bars=prev)   # 31 bars later: out of the window
    assert bool(day2.loc[30, "pp"])


@case
def pp1_needs_rvol_and_vol_x():
    (t, why), _ = run(BASE, avg_vol=1_000_000)                          # RVOL < 1% at every pivot
    assert t is None and why == "no PP1 before 10:00", why


@case
def trigger_must_be_before_10():
    late = BASE[:2] + [(46, 100.8, 101.2, 100.7, 101.1, 2500), (50, 101.1, 101.4, 101.1, 101.3, 100)]
    (t, why), _ = run(late)
    assert t is None and why == "no trigger pivot before 10:00", why


@case
def trigger_needs_90pct_of_pp1():
    weak = BASE[:2] + [(25, 100.8, 101.2, 100.7, 101.1, 1700)] + BASE[3:]   # 1700 < 90% of 2000
    (t, why), _ = run(weak)
    assert t is None, (t, why)


@case
def run_over_6pct_skipped():
    (t, why), _ = run(BASE, prev_close=95.0, prev_low=94.0, sma=95.0)       # level 101.2 is +6.5% on 95
    assert t is None and why == "up > 6% at the trigger", why


@case
def extended_over_sma10_skipped():
    (t, why), _ = run(BASE, sma=90.0)                                       # 100 > 1.10 x 90
    assert t is None and why == "prev close > 10% above SMA10", why


@case
def broke_prev_low_skipped():
    dip = [(2, 100, 100, 98.0, 99.9, 100)] + BASE                           # 98 is 1.0% under 99
    (t, why), _ = run(dip, prev_low=99.0)
    assert t is None and why == "broke the previous low by 1%", why


@case
def stop_uses_low_through_trigger_bar():
    after = BASE[:3] + [(27, 101.1, 101.15, 99.6, 101.0, 100)] + BASE[4:]   # new low AFTER the trigger
    (t, _), _ = run(after)
    assert t and t["lod"] < 100.8 and t["lod"] >= 99.95, t                  # low through 09:40 only


def _basis(one_min_px, one_min_vol_x, daily_px, events):
    """Day D0 traded at raw 200 with raw volume 1000/bar; D1 (ex-date) traded at raw 100."""
    rows = []
    for d, px, vx in (("2025-01-08", 200 * one_min_px, one_min_vol_x), (D0, 200 * one_min_px, one_min_vol_x), (D1, 100.0, 1.0)):
        for b in session(d, [(0, px, px, px, px, 1000 * vx)]):
            rows.append(b[:5] + (1000 * vx,))
    f = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    daily = [["2025-01-08"] + [200 * daily_px] * 4 + [375_000], [D0, 200 * daily_px, 200 * daily_px, 200 * daily_px, 200 * daily_px, 375_000], [D1, 100, 100, 100, 100, 375_000]]
    g, pf = E.build(f, daily, events, E.SPEC)
    d0 = g[g.date == D0]
    return float(d0.open.iloc[0]), float(d0.volume.iloc[5]), g.attrs["to_chart"][D0], g.attrs["basis_flags"]


@case
def split_applied_to_1min_bars():
    # 1:1 bonus ex D1; Dhan's 1-min bars carry it (price x0.5, volume x2), as does the daily price
    px, v, k, fl = _basis(0.5, 2.0, 0.5, [{"ex": D1, "factor": 0.5}])
    assert (px, v, k, fl) == (200.0, 2000.0, 0.5, []), (px, v, k, fl)   # raw price; volume on today's share count


@case
def split_not_applied_to_1min_bars():
    px, v, k, fl = _basis(1.0, 1.0, 0.5, [{"ex": D1, "factor": 0.5}])
    assert (px, v, k, fl) == (200.0, 2000.0, 0.5, []), (px, v, k, fl)


@case
def undocumented_adjustment_measured():
    # a demerger: daily prices x0.867, 1-min bars raw, no share-count change
    px, v, k, fl = _basis(1.0, 1.0, 0.867, [])
    assert (px, v, round(k, 3)) == (200.0, 1000.0, 0.867) and fl[0][1] == "undocumented adjustment", (px, v, k, fl)


if __name__ == "__main__":
    bad = 0
    for fn in CASES:
        try:
            fn(); print(f"PASS  {fn.__name__}")
        except AssertionError as e:
            bad += 1; print(f"FAIL  {fn.__name__}  {e}")
    print(f"\n{len(CASES) - bad} passed, {bad} failed"); raise SystemExit(1 if bad else 0)
