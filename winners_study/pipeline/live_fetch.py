"""Live scan, step 1: universe + prices from Dhan.

Phase 1: last ~45 calendar days for every NSE equity (series EQ/BE) -> keep stocks whose
         average daily turnover over the last 30 sessions is >= live.min_turnover_cr.
Phase 2: ~20 months of daily history for the survivors (enough for 52-week, 200-day
         and the chart window), plus the benchmark index.
"""
import json, time, datetime as dt
import pandas as pd, requests
from .common import CACHE, dhan_creds

SCRIP_URL = "https://images.dhan.co/api-data/api-scrip-master.csv"
HIST_URL = "https://api.dhan.co/v2/charts/historical"


def _hist(H, sid, seg, inst, frm, to, tries=4):
    for a in range(tries):
        try:
            r = requests.post(HIST_URL, headers=H, timeout=30, json={
                "securityId": str(sid), "exchangeSegment": seg, "instrument": inst,
                "expiryCode": 0, "oi": False, "fromDate": frm, "toDate": to})
            if r.status_code == 429:
                time.sleep(2 * (a + 1)); continue
            j = r.json()
            if "timestamp" not in j:
                return None
            ts = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("Asia/Kolkata").normalize().tz_localize(None)
            return pd.DataFrame({"date": ts, "open": j["open"], "high": j["high"], "low": j["low"],
                                 "close": j["close"], "volume": j["volume"]}).drop_duplicates("date")
        except (requests.RequestException, ValueError):
            time.sleep(1 + a)
    return None


def run(cfg):
    live = cfg.get("live", {})
    min_cr = live.get("min_turnover_cr", 25)
    today = dt.date.today()
    out = CACHE / "live"; (out / "prices").mkdir(parents=True, exist_ok=True)
    cid, tok = dhan_creds()
    H = {"access-token": tok, "client-id": cid, "Content-Type": "application/json", "Accept": "application/json"}
    scrip = out / "scrip_master.csv"
    if not scrip.exists() or cfg.get("refresh"):
        scrip.write_bytes(requests.get(SCRIP_URL, timeout=180).content)
    sm = pd.read_csv(scrip, low_memory=False)
    eq = sm[(sm.SEM_EXM_EXCH_ID == "NSE") & (sm.SEM_SEGMENT == "E") & (sm.SEM_INSTRUMENT_NAME == "EQUITY")
            & sm.SEM_SERIES.isin(["EQ", "BE"])].drop_duplicates("SEM_TRADING_SYMBOL")
    print(f"  universe: {len(eq)} NSE equities")
    # phase 1: liquidity filter
    uni_path = out / "universe.json"
    uni = json.loads(uni_path.read_text()) if uni_path.exists() and not cfg.get("refresh") else {}
    f1, t1 = str(today - dt.timedelta(days=50)), str(today)
    done = 0
    for _, r in eq.iterrows():
        s = r.SEM_TRADING_SYMBOL
        if s in uni:
            continue
        d = _hist(H, r.SEM_SMST_SECURITY_ID, "NSE_EQ", "EQUITY", f1, t1)
        if d is None or len(d) < 15:
            uni[s] = {"sid": int(r.SEM_SMST_SECURITY_ID), "tv_cr": None}
        else:
            last = d.tail(30)
            uni[s] = {"sid": int(r.SEM_SMST_SECURITY_ID), "tv_cr": round(float((last.close * last.volume).mean() / 1e7), 2),
                      "name": str(r.SM_SYMBOL_NAME)}
        done += 1
        if done % 200 == 0:
            uni_path.write_text(json.dumps(uni)); print(f"  phase 1: {done} fetched")
        time.sleep(0.22)
    uni_path.write_text(json.dumps(uni))
    liquid = {s: v for s, v in uni.items() if v.get("tv_cr") and v["tv_cr"] >= min_cr}
    print(f"  liquid (>= Rs {min_cr} cr/day, 30-session average): {len(liquid)}")
    # phase 2: history for the liquid names + index
    f2 = str(today - dt.timedelta(days=600))
    for s, v in liquid.items():
        p = out / "prices" / (s.replace("/", "_") + ".csv")
        if p.exists() and not cfg.get("refresh"):
            continue
        d = _hist(H, v["sid"], "NSE_EQ", "EQUITY", f2, t1)
        if d is not None:
            d.to_csv(p, index=False)
        time.sleep(0.22)
    d = _hist(H, cfg["index_security_id"], "IDX_I", "INDEX", f2, t1)
    d.to_csv(out / "INDEX.csv", index=False)
    print(f"  phase 2 done: {len(list((out / 'prices').glob('*.csv')))} price files, index to {d.date.max().date()}")
