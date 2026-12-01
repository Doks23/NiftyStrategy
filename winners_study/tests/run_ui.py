"""Browser checks for the winners report.

    python -m winners_study.tests.run_ui --year 2025

Needs node + Playwright with Chromium. Builds a preview of the report, generates the
Python reference data, runs every script in tests/ui and prints PASS/FAIL per check.
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# check name -> (extra args beyond the page, assertion on the script's JSON output)
CHECKS = {
    "themes_overflow":    (["a.png", "b.png", "c.png"], lambda d: d["overflow"] == [False, False, False]),
    "all_stocks_context": (["a.png", "b.png"], lambda d: d["bad"] == []),
    "measure_math":       (["a.png"], lambda d: d["chk"]["pct"] is not None and d["cleared"]),
    "ema_toggles":        (["a.png"], lambda d: d["emaChk"][0] == d["emaChk"][1] and d["persisted"]["ind"]["e10"] is False),
    "index_ema":          (["a.png"], lambda d: d["chk"][0] == d["chk"][1]),
    "arrow_keys":         (["a.png"], lambda d: d["dFB"] == [-1, 1, -10] and d["dRange"] == [-1, 1, -10]),
    "measure_oneshot":    (["a.png"], lambda d: d["done"]["box"] and not d["done"]["on"] and not d["cleared"]["box"]),
    "groups":             (["a.png", "b.png"], lambda d: d["bad"] == []),
    "remove_local":       (["a.png"], lambda d: int(d["s1"]["n"]) == int(d["s0"]["n"]) - 1 and d["s4"]["ex"] == []),
    "regime_vs_python":   (["a.png", "b.png", "@regime"], lambda d: d["sameAsPython"] and d["rp"]["ok"]),
    "separate_toggles":   (["a.png"], lambda d: d["b1"]["ie10"] and not d["b1"]["e10"]),
    "print_pdf":          (["x.pdf", "a.png"], lambda d: d["size"] > 50000 and d["after"]["theme"] is None),
    "signals_vs_python":  (["a.png", "@signals"], lambda d: all(v["mb"][1] and v["nr"][1] for v in d["cmp"].values())),
    "volume_candles":     (["a.png", "b.png", "x.pdf"], lambda d: d["s1"]["panes"] == 1 and d["s3"]["panes"] == 3),
    "vc_regime_strip":    (["a.png", "x.pdf"], lambda d: d["s1"]["rgVis"] and d["rp"]["ok"]),
    "vc_no_overlap":      (["a.png"], lambda d: d["ov"]["bad"] == 0),
    "tradingview_link":   (["a.png"], lambda d: "tradingview.com/chart/?symbol=NSE%3A" in d["opened"]),
    "remove_header":      (["a.png"], lambda d: not d["s2"]["inList"] and d["s4"]["btn"].endswith("Remove")),
    "pane_toggles":       (["a.png", "b.png", "x.pdf"], lambda d: [d["a"]["panes"], d["c"]["panes"], d["f"]["panes"]] == [3, 1, 3]),
    "result_badges":      (["a.png", "b.png"], lambda d: d["libQ"] == 0),
    "tinted_labels":      (["a.png", "b.png"], lambda d: d["blind"] is True),
    "reviewed_flag":      (["a.png"], lambda d: d["a"]["cur"] != d["first"] and d["a"]["foot"].startswith("Reviewed 1 of") and not d["hid"]["firstListed"] and d["kept"]["rev"] and d["cleared"]),
    "live_scan":          (["a.png", "b.png"], lambda d: d.get("skipped") or (d["rows"] > 0 and d["st"]["tab"] == "#charts" and d["st"]["grp"] == "L" and d["st"]["cur"] == d["first"] and d["st"]["checks"] == 9 and "Live" in d["st"]["ret"] and "stocks gained" in d["st"]["thesis"])),
    "label_toggles":      (["a.png"], lambda d: d["changed"] and d["st"]["range"] == 0 and d["st"]["pressed"] == ["false", "false"] and d["kept"] == {"lbl": False, "qlb": False}),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--year", type=int, default=2025); ap.add_argument("--only", default="")
    a = ap.parse_args()
    cache = ROOT / "cache" / str(a.year)
    tmp = Path(tempfile.mkdtemp(prefix="winners_ui_"))
    frag = (cache / "page_fragment.html").read_text()
    page = tmp / "preview.html"
    page.write_text('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' + frag + "</body></html>")
    refs = {"@regime": tmp / "regime.json", "@signals": tmp / "signals.json"}
    refs["@regime"].write_text(subprocess.check_output([sys.executable, str(HERE / "ref_regime.py"), str(cache / "dhan" / "INDEX.csv")] + ([str(cache.parent / "live" / "INDEX.csv")] if (cache.parent / "live" / "INDEX.csv").exists() else []), text=True))
    refs["@signals"].write_text(subprocess.check_output([sys.executable, str(HERE / "ref_signals.py"), str(cache / "charts.json"), "GABRIEL", "CUPID", "GRSE"], text=True))
    only = set(filter(None, a.only.split(",")))
    failed = 0
    for name, (extra, ok) in CHECKS.items():
        if only and name not in only:
            continue
        args = [str(refs[x]) if x in refs else str(tmp / f"{name}_{x}") for x in extra]
        r = subprocess.run(["node", str(HERE / "ui" / f"{name}.js"), str(page), *args], capture_output=True, text=True, timeout=240)
        try:
            out = r.stdout; d = json.loads(out[out.index("{"):out.rindex("}") + 1]); passed = not d.get("errs") and ok(d); note = "" if passed else str(d)[:300]
        except Exception as e:  # noqa: BLE001 - report any failure as a failed check
            passed, note = False, (r.stderr or r.stdout or str(e)).strip()[-300:]
        failed += not passed
        print(f"{'PASS' if passed else 'FAIL'}  {name}{'  ' + note if note else ''}")
    print(f"\n{len([n for n in CHECKS if not only or n in only]) - failed} passed, {failed} failed  (screens and PDFs in {tmp})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
