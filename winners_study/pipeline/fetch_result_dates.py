"""Step 2b: actual quarterly-result dates from NSE board meetings.

NSE's corporate-board-meetings feed lists each meeting with its purpose. A meeting whose
purpose includes "Financial Results" is the result date (results are approved and released
that day). Each such date is matched to the latest quarter end before it (within 100 days).
Quarters with no NSE record keep the SEBI-deadline estimate in the analysis step.

NSE serves this JSON to browsers only, so requests carry a browser user agent (used with
the owner's permission). Requests are paced at about one per second.
"""
import json, time, datetime as dt
import pandas as pd, requests
from .common import read_inputs

URL = "https://www.nseindia.com/api/corporate-board-meetings"
HDR = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
       "Accept": "*/*", "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-board-meetings"}
QE = [(3, 31), (6, 30), (9, 30), (12, 31)]
LBL = {3: "Mar", 6: "Jun", 9: "Sep", 12: "Dec"}


def quarter_for(d):
    """Latest quarter end strictly before d, if d is within 100 days of it."""
    cands = [dt.date(y, m, dd) for y in (d.year - 1, d.year) for m, dd in QE]
    q = max(c for c in cands if c < d)
    return f"{LBL[q.month]} {q.year}" if (d - q).days <= 100 else None


def fetch(symbols, frm, to, store, refresh=False):
    out = json.loads(store.read_text()) if store.exists() and not refresh else {}
    s = requests.Session()
    for sym in symbols:
        if sym in out:
            continue
        rows = None
        for a in range(3):
            try:
                r = s.get(URL, params={"index": "equities", "symbol": sym, "from_date": frm, "to_date": to}, headers=HDR, timeout=25)
                if r.status_code == 200:
                    rows = r.json(); break
            except (requests.RequestException, ValueError):
                pass
            time.sleep(2 + 2 * a)
        if rows is None:
            print(f"  {sym}: no response"); continue
        q = {}
        for x in rows:
            if "result" not in (x.get("bm_purpose") or "").lower():
                continue
            try:
                d = dt.datetime.strptime(x["bm_date"], "%d-%b-%Y").date()
            except (KeyError, ValueError):
                continue
            lab = quarter_for(d)
            if lab and (lab not in q or str(d) < q[lab]):
                q[lab] = str(d)
        out[sym] = q
        store.write_text(json.dumps(out))
        time.sleep(1.0)
    return out


def run(cfg):
    y = cfg["year"]
    syms = list(read_inputs(cfg)["Stock Name"])
    out = fetch(syms, f"01-01-{y-1}", f"30-06-{y+1}", cfg["cache"] / "result_dates.json", cfg.get("refresh"))
    have = sum(1 for s in syms if out.get(s))
    print(f"  result dates: {have}/{len(syms)} stocks, {sum(len(v) for v in out.values())} quarters")
