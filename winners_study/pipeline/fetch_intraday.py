"""1-minute candles from Dhan for every stock-day on the page (input to the PP VOL algorithm).

    python -m winners_study.pipeline.fetch_intraday --year 2025

Dhan's intraday endpoint serves up to 90 days per call; bars are stamped at their START
(09:15 ... 15:29 IST). Each symbol is stored as cache/intraday/<SYM>.npz with arrays
t (unix seconds), o, h, l, c, v. Re-running only fetches what is missing.
"""
import argparse, json, re, time, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd, requests
from .common import ROOT, dhan_creds

URL = "https://api.dhan.co/v2/charts/intraday"
SCRIP_URL = "https://images.dhan.co/api-data/api-scrip-master.csv"
OUT = ROOT / "cache" / "intraday"


def chunks(a, b, days=85):
    d = a
    while d <= b:
        e = min(b, d + dt.timedelta(days=days)); yield d, e; d = e + dt.timedelta(days=1)


def fetch_symbol(H, sid, a, b):
    parts = []
    for x, y in chunks(a, b):
        for k in range(4):
            try:
                r = requests.post(URL, headers=H, timeout=60, json={"securityId": str(sid), "exchangeSegment": "NSE_EQ", "instrument": "EQUITY",
                                  "interval": "1", "oi": False, "fromDate": f"{x} 09:00:00", "toDate": f"{y} 15:59:00"})
                if r.status_code == 200:
                    j = r.json()
                    if j.get("timestamp"):
                        parts.append(pd.DataFrame({k2: j[k2] for k2 in ("timestamp", "open", "high", "low", "close", "volume")}))
                    break
                if r.status_code in (429, 500, 502, 503):
                    time.sleep(2 + 3 * k); continue
                raise SystemExit(f"Dhan {r.status_code}: {r.text[:200]}")
            except requests.RequestException:
                time.sleep(2 + 3 * k)
        time.sleep(0.25)
    if not parts:
        return None
    f = pd.concat(parts).drop_duplicates("timestamp").sort_values("timestamp")
    return f


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--year", type=int, default=2025); a = ap.parse_args()
    rep = ROOT / "reports" / f"winners_{a.year}.html"
    C = json.loads(re.search(r"\nconst C=(.*?);(?:[ \t]*//[^\n]*)?\n", rep.read_text()).group(1))
    span = {}
    for s, rows in C.items():
        k = s.replace(" (live)", ""); lo, hi = rows[0][0], rows[-1][0]
        span[k] = (min(lo, span.get(k, (lo, hi))[0]), max(hi, span.get(k, (lo, hi))[1]))
    cid, tok = dhan_creds()
    H = {"access-token": tok, "client-id": cid, "Content-Type": "application/json", "Accept": "application/json"}
    sp = ROOT / "cache" / "scrip_master.csv"
    if not sp.exists():
        sp.parent.mkdir(parents=True, exist_ok=True); sp.write_bytes(requests.get(SCRIP_URL, timeout=120).content)
    sm = pd.read_csv(sp, low_memory=False)
    eq = sm[(sm.SEM_EXM_EXCH_ID == "NSE") & (sm.SEM_SEGMENT == "E") & (sm.SEM_INSTRUMENT_NAME == "EQUITY")]
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (s, (lo, hi)) in enumerate(sorted(span.items())):
        p = OUT / f"{s}.npz"
        if p.exists():
            continue
        m = eq[eq.SEM_TRADING_SYMBOL == s]
        if m.empty:
            print(f"  {s}: no NSE security id"); continue
        f = fetch_symbol(H, m.SEM_SMST_SECURITY_ID.iloc[0], dt.date.fromisoformat(lo), dt.date.fromisoformat(hi))
        if f is None:
            print(f"  {s}: no data"); continue
        np.savez_compressed(p, t=f.timestamp.to_numpy(np.int64), o=f.open.to_numpy(np.float64), h=f.high.to_numpy(np.float64),
                            l=f.low.to_numpy(np.float64), c=f.close.to_numpy(np.float64), v=f.volume.to_numpy(np.int64))
        print(f"  [{i+1}/{len(span)}] {s}: {len(f)} bars {lo}..{hi}", flush=True)


if __name__ == "__main__":
    main()
