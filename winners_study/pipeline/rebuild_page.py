"""Re-render the report from the data already embedded in it (no cache, no downloads).

Use this for page-only changes when `cache/` is missing, e.g. on a fresh machine:

    python -m winners_study.pipeline.rebuild_page --year 2025

It reads the current reports/winners_<year>.html, takes the embedded data blocks
(A, C, READ, IDX, LIVE, REMOVED), fills them into pipeline/template.html and writes the
report again, plus a body-only fragment for publishing.
"""
import argparse, json, re
from pathlib import Path
from .common import ROOT, load_config

NAMES = {"A": "__DATA__", "C": "__CHARTS__", "READ": "__READ__", "IDX": "__IDX__", "LIVE": "__LIVE__", "REMOVED": "__REMOVED__"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--year", type=int, default=2025); ap.add_argument("--fragment", default="")
    a = ap.parse_args()
    cfg = load_config(a.year)
    report = ROOT / "reports" / f"winners_{a.year}.html"
    old = report.read_text()
    t = (ROOT / "pipeline" / "template.html").read_text()
    for name, ph in NAMES.items():
        m = re.search(r"\nconst " + name + r"=(.*?);(?:[ \t]*//[^\n]*)?\n", old)
        if not m:
            raise SystemExit(f"{name} not found in {report.name}")
        t = t.replace(ph, m.group(1), 1)
    y = cfg["year"]
    for k, v in {"__YEAR__": str(y), "__PYEAR__": str(y - 1), "__IXLO_FROM__": cfg["index_low_window"][0],
                 "__IXLO_TO__": cfg["index_low_window"][1]}.items():
        t = t.replace(k, v)
    ppv = ROOT / "inputs" / f"ppvol_{a.year}.json"          # PP VOL trades from pipeline/ppvol.py
    t = t.replace("__PPV__", json.dumps(json.loads(ppv.read_text())["trades"] if ppv.exists() else {}, separators=(",", ":")), 1)
    irk = ROOT / "inputs" / f"industry_rank_{a.year}.json"   # industry 1M ranks from pipeline/industry_rank.py
    t = t.replace("__IRK__", irk.read_text() if irk.exists() else "null", 1)
    assert "__DATA__" not in t and "__CHARTS__" not in t and "__PPV__" not in t
    frag = Path(a.fragment) if a.fragment else cfg["cache"] / "page_fragment.html"
    frag.parent.mkdir(parents=True, exist_ok=True); frag.write_text(t)
    report.write_text('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                      '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
                      '</head><body style="margin:0">\n' + t + '\n</body></html>\n')
    print(f"  rebuilt {report.relative_to(ROOT.parent)} ({len(t)//1024} KB) from its embedded data")


if __name__ == "__main__":
    main()
