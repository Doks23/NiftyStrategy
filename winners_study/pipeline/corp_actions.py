"""Splits, bonuses and consolidations from NSE, and the volume adjustment they need.

Dhan's daily candles come with prices adjusted for these events but volume NOT adjusted, so
volume before an ex-date is in the old share count. Anything comparing volumes across an
ex-date (pocket pivots, 50-day average volume, breakout volume, up/down volume) is then wrong.
TradingView adjusts volume; this module does the same: volume before an ex-date is divided by
the event's price factor (a 1:1 bonus has factor 0.5, so earlier volume is doubled).

    python -m winners_study.pipeline.corp_actions --year 2025      # fetch for every stock on the page

Events are stored in inputs/corp_actions_<year>.json (committed: small, and needed offline).
NSE serves this JSON to browsers only, so requests carry a browser user agent (used with the
owner's permission), paced at about one per second.
"""
import argparse, json, re, time, datetime as dt
from pathlib import Path

URL = "https://www.nseindia.com/api/corporates-corporateActions"
HDR = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
       "Accept": "*/*", "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-actions"}


def factor(subject):
    """Price factor of a split / bonus / consolidation subject line, or None (dividends, rights...)."""
    s = subject.lower(); f = 1.0; hit = False
    for a, b in re.findall(r"bonus\s*(\d+)\s*:\s*(\d+)", s):
        f *= int(b) / (int(a) + int(b)); hit = True
    if "split" in s or "sub-division" in s or "consolidation" in s:
        m = re.search(r"from\s*r[se]\.?\s*([\d.]+).*?to\s*r[se]\.?\s*([\d.]+)", s)
        if m:
            f *= float(m.group(2)) / float(m.group(1)); hit = True
    return f if hit and f != 1 else None


def fetch(symbols, store, frm="01-01-2022", to=None):
    import requests
    to = to or dt.date.today().strftime("%d-%m-%Y")
    out = json.loads(store.read_text()) if store.exists() else {}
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
            except Exception:  # noqa: BLE001 - network/JSON errors: retry
                pass
            time.sleep(2 + 2 * a)
        if rows is None:
            print(f"  {sym}: no response"); continue
        ev = []
        for x in rows:
            f = factor(x.get("subject") or "")
            if f:
                ev.append({"ex": str(dt.datetime.strptime(x["exDate"], "%d-%b-%Y").date()), "factor": round(f, 6), "subject": x["subject"]})
        out[sym] = sorted(ev, key=lambda e: e["ex"])
        store.write_text(json.dumps(out, indent=1))
        time.sleep(1.0)
    return out


def vol_mult(dates, events):
    """Multiplier for each date's volume: 1 / product of factors of events with ex-date after it."""
    out = []
    for d in dates:
        m = 1.0
        for e in events:
            if d < e["ex"]:
                m /= e["factor"]
        out.append(m)
    return out


def adjust_rows(rows, events):
    """Chart rows [date, o, h, l, c, v, ...]: volume adjusted in place. Returns the number of rows changed."""
    if not events:
        return 0
    n = 0
    for r, m in zip(rows, vol_mult([r[0] for r in rows], events)):
        if m != 1:
            r[5] = int(round(r[5] * m)); n += 1
    return n


def store_path(year):
    return Path(__file__).resolve().parent.parent / "inputs" / f"corp_actions_{year}.json"


def load(year):
    p = store_path(year)
    return json.loads(p.read_text()) if p.exists() else {}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--year", type=int, default=2025); a = ap.parse_args()
    rep = Path(__file__).resolve().parent.parent / "reports" / f"winners_{a.year}.html"
    C = json.loads(re.search(r"\nconst C=(.*?);(?:[ \t]*//[^\n]*)?\n", rep.read_text()).group(1))
    syms = sorted({s.replace(" (live)", "") for s in C})
    ev = fetch(syms, store_path(a.year))
    print(f"  {len(ev)} symbols, {sum(len(v) for v in ev.values())} split/bonus events")
