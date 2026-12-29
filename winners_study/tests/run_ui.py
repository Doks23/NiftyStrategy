"""Browser checks for the winners report.

    python -m winners_study.tests.run_ui --year 2025

Needs node + Playwright with Chromium. Builds a preview of the report, generates the
Python reference data, runs every script in tests/ui and prints PASS/FAIL per check.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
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
    "volume_candles":     (["a.png", "b.png", "x.pdf"], lambda d: d["s1"]["panes"] == 2 and d["s3"]["panes"] == 4),
    "vc_regime_strip":    (["a.png", "x.pdf"], lambda d: d["s1"]["rgVis"] and d["rp"]["ok"]),
    "vc_no_overlap":      (["a.png"], lambda d: d["ov"]["bad"] == 0),
    "tradingview_link":   (["a.png"], lambda d: "tradingview.com/chart/?symbol=NSE%3A" in d["opened"]),
    "remove_header":      (["a.png"], lambda d: not d["s2"]["inList"] and d["s4"]["btn"].endswith("Remove")),
    "pane_toggles":       (["a.png", "b.png", "x.pdf"], lambda d: [d["a"]["panes"], d["c"]["panes"], d["f"]["panes"]] == [4, 2, 4]),
    "result_badges":      (["a.png", "b.png"], lambda d: d["libQ"] == 0),
    "tinted_labels":      (["a.png", "b.png"], lambda d: d["blind"] is True),
    "reviewed_flag":      (["a.png"], lambda d: d["a"]["cur"] != d["first"] and d["a"]["foot"].startswith("Reviewed 1 of") and not d["hid"]["firstListed"] and d["kept"]["rev"] and d["cleared"]),
    "live_scan":          (["a.png", "b.png"], lambda d: d.get("skipped") or (d["rows"] > 0 and d["st"]["tab"] == "#charts" and d["st"]["grp"] == "L" and d["st"]["cur"] == d["first"] and d["st"]["checks"] == 9 and "Live" in d["st"]["ret"] and "stocks gained" in d["st"]["thesis"] and d["pp"]["hdr"] == ["PP VOL 1y", "Last PP"] and d["pp"]["cell"].startswith(d["pp"]["want"]) and d["pp"]["rec"].startswith(f"{d['pp']['g']}G"))),
    "pp_vol":             (["a.png", "@pp"], lambda d: d["trades"] > 0 and d["nbad"] == 0 and d["unplaced"] == [] and d["st"]["pp"] == d["st"]["n"] > 0 and d["chipOk"] and "PP VOL trade" in d["st"]["study"] and d["leg"] and d["pend"] is True and d["off"] == {"leg": False, "kept": False}),
    "notes_text":         (["a.png", "b.png"], lambda d: d["focus"] == [True, True, None] and d["line"] and d["saved"] == "Watch the 560 support" and d["mk"] == {"n": 1, "li": 1, "txt": "base breakout here", "on": False, "pen": True} and d["kept"] == {"text": "Watch the 560 support", "marks": 1} and d["del"] == 0),
    "draw_tools":         (["a.png"], lambda d: d["lnOn"] == "line" and d["bxOn"] == "box" and d["live"] and d["line"]["k"] == "line" and d["line"]["lab"] == d["line"]["want"] and d["line"]["bars"] > 0 and d["line"]["off"] and d["box"] == {"n": 2, "k": "box", "li": 2, "pen": True} and d["esc"] == {"mode": None, "n": 2} and d["sel"] == {"k": "line", "btn": True} and d["afterBtn"] == {"ks": ["box"], "btn": False, "sel": None} and d["kept"] == ["box"] and d["selBox"] == "box" and d["del"] == [] and d["txSel"] and d["txLeft"] == 0 and d["lineCol"] == {"c": "red", "def": "red", "bar": True, "pressed": "red"} and d["txCol"] == "green"),
    "draw_db":            ([], lambda d: d["c1"] == {"d": ["red"], "t": []} and d["c2"] == {"d": ["green"], "t": []} and d["gone"] is None),
    "industry_rank":      ([], lambda d: d["all"]["n"] > 30000 and d["all"]["bad"] == 0 and d["all"]["late"] == 0 and d["bars"] and d["on"]["panes"] == 4 and d["on"]["bars"] > 200 and d["on"]["leg"] and d["off"] == {"panes": 3, "bars": 0, "leg": False} and d["back"] == d["on"] and d["pick"]["want"] in d["tl"] and d["rp"]["ok"] and d["vc"] == {"bars": True, "pane": 1} and d["chip"] == {"ok": True, "off": True}),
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
    refs = {"@regime": tmp / "regime.json", "@signals": tmp / "signals.json", "@pp": tmp / "pp.json"}
    ix_csvs = [str(f) for f in (cache / "dhan" / "INDEX.csv", cache.parent / "live" / "INDEX.csv") if f.exists()]
    charts = cache / "charts.json"
    if not ix_csvs or not charts.exists():   # no download cache (fresh machine): use the data embedded in the page
        def block(n): return json.loads(re.search(r"\nconst " + n + r"=(.*?);(?:[ \t]*//[^\n]*)?\n", frag).group(1))
        if not ix_csvs:
            f = tmp / "INDEX.csv"; f.write_text("date,open,high,low,close\n" + "".join(",".join(map(str, r[:5])) + "\n" for r in block("IDX"))); ix_csvs = [str(f)]
        if not charts.exists():
            charts = tmp / "charts.json"; charts.write_text(json.dumps(block("C")))
    refs["@regime"].write_text(subprocess.check_output([sys.executable, str(HERE / "ref_regime.py"), *ix_csvs], text=True))
    refs["@signals"].write_text(subprocess.check_output([sys.executable, str(HERE / "ref_signals.py"), str(charts), "GABRIEL", "CUPID", "GRSE"], text=True))
    refs["@pp"].write_text(subprocess.check_output([sys.executable, str(HERE / "ref_ppvol.py"), str(charts), str(ROOT / "inputs" / f"ppvol_{a.year}.json")], text=True))
    only = set(filter(None, a.only.split(",")))

    def check(name):
        extra, ok = CHECKS[name]
        args = [str(refs[x]) if x in refs else str(tmp / f"{name}_{x}") for x in extra]
        r = None
        try:
            r = subprocess.run(["node", str(HERE / "ui" / f"{name}.js"), str(page), *args], capture_output=True, text=True, timeout=240)
            out = r.stdout; d = json.loads(out[out.index("{"):out.rindex("}") + 1]); passed = not d.get("errs") and ok(d); return passed, "" if passed else str(d)[:300]
        except Exception as e:  # noqa: BLE001 - report any failure as a failed check
            return False, ((r and (r.stderr or r.stdout)) or str(e)).strip()[-300:]

    names = [n for n in CHECKS if not only or n in only]
    failed = 0
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as ex:        # each check has its own browser
        for name, (passed, note) in zip(names, ex.map(check, names)):
            failed += not passed
            print(f"{'PASS' if passed else 'FAIL'}  {name}{'  ' + note if note else ''}")
    print(f"\n{len(names) - failed} passed, {failed} failed  (screens and PDFs in {tmp})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
