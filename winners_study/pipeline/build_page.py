"""Step 4: render the self-contained HTML report from the template + analysis output."""
import json
from .common import ROOT, read_exclusions

KEEP = ["stock","industry","calc_return","low_date","high_date","bo_date","nh_date","days_low_to_bo",
        "gained_before_bo","bo_to_high","nh_to_high","nh_gained_from_low","nh_vol_x","bo_vol_x","bo_gap",
        "drawdown_into_low","rs_gain_low_to_bo","held_higher_low","updown_vol","median_turnover_cr",
        "earn_type","checks","score","tier","bo_after_result","nh_after_result","base_start","base_hi","base_lo","earnings"]


def _index(cache):
    """Full benchmark history for the market-regime indicator: [date, open, high, low, close]."""
    import pandas as pd
    parts = [pd.read_csv(cache / "dhan" / "INDEX.csv")]
    if (cache.parent / "live" / "INDEX.csv").exists():
        parts.append(pd.read_csv(cache.parent / "live" / "INDEX.csv"))
    ix = pd.concat(parts).assign(date=lambda x: x.date.str[:10]).drop_duplicates("date", keep="last").sort_values("date")
    return [[str(r.date)[:10], round(r.open, 2), round(r.high, 2), round(r.low, 2), round(r.close, 2)] for r in ix.itertuples()]


def run(cfg):
    y = cfg["year"]; cache = cfg["cache"]
    a = json.loads((cache / "analysis.json").read_text())
    c = json.loads((cache / "charts.json").read_text())
    notes_path = ROOT / cfg["notes"]
    notes = json.loads(notes_path.read_text()) if notes_path.exists() else {}
    A = [{k: r.get(k) for k in KEEP} for r in sorted(a, key=lambda r: -r["calc_return"])]
    # live scan (optional): candidates join A with tier "L", their charts join C
    live_meta = None
    lj = cache.parent / "live" / "live.json"
    if lj.exists():
        L = json.loads(lj.read_text())
        LK = KEEP + ["tags", "as_of", "no_bo", "pct_from_hi", "rs_hi_date", "rs_3m", "tv30_cr"]
        lc = json.loads((cache.parent / "live" / "live_charts.json").read_text())
        study = {r["stock"] for r in A}
        for r in L["stocks"]:
            x = {k: r.get(k) for k in LK}
            key = r["stock"] + " (live)" if r["stock"] in study else r["stock"]   # e.g. APOLLO is also a 2025 winner
            x["stock"] = key; A.append(x); c[key] = lc[r["stock"]]
        live_meta = {**L["meta"], "checks": L["meta"]["checks"]}
    for r in A:
        r["earnings"] = [{k: e.get(k) for k in ("q","rd","est","sales_yoy","np_yoy","react","react_vx","react_date")} for e in r["earnings"]]
    missing = [r["stock"] for r in A if r["stock"] not in notes and r.get("tier") != "L"]   # live candidates use the generated read
    if missing:
        print(f"  no read note for: {', '.join(missing)} (add them to {cfg['notes']})")
    j = lambda o: json.dumps(o, separators=(",", ":"))
    t = (ROOT / "pipeline" / "template.html").read_text()
    for k, v in {"__DATA__": j(A), "__CHARTS__": j(c), "__READ__": j(notes), "__YEAR__": str(y),
                 "__PYEAR__": str(y - 1), "__IXLO_FROM__": cfg["index_low_window"][0],
                 "__IXLO_TO__": cfg["index_low_window"][1],
                 "__IDX__": j(_index(cache)),
                 "__LIVE__": j(live_meta),
                 "__REMOVED__": j([{"stock": x["Stock Name"], "reason": x["Reason"]} for _, x in read_exclusions(cfg).iterrows()]),
                 "__IRK__": irk.read_text() if (irk := ROOT / "inputs" / f"industry_rank_{y}.json").exists() else "null",
                 # PP VOL trades from pipeline/ppvol.py (1-minute algorithm)
                 "__PPV__": j(json.loads(ppv.read_text())["trades"] if (ppv := ROOT / "inputs" / f"ppvol_{y}.json").exists() else {})}.items():
        t = t.replace(k, v)
    # fragment: page content only (the claude.ai Artifact host adds the document skeleton)
    (cache / "page_fragment.html").write_text(t)
    out = ROOT / "reports" / f"winners_{y}.html"
    out.write_text('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                   '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
                   '</head><body style="margin:0">\n' + t + '\n</body></html>\n')
    print(f"  wrote {out.relative_to(ROOT.parent)} ({len(t)//1024} KB)")
