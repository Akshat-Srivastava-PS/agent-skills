#!/usr/bin/env python3
"""Eval runner: planted violations must be caught, clean must stay clean."""
import json, os, random, struct, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
FIX = os.path.join(HERE, "fixtures")
results = []


def run(script, *args):
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args],
                          capture_output=True, text=True)
    try:
        return proc.returncode, json.loads(proc.stdout)
    except json.JSONDecodeError:
        return proc.returncode, {"_stdout": proc.stdout, "_stderr": proc.stderr}


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail if not cond else ''}")


def write_png(path, w, h, fn):
    raw = b""
    for y in range(h):
        raw += b"\x00" + b"".join(bytes(fn(x, y)) for x in range(w))
    def chunk(typ, data):
        c = typ + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" \
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def main():
    # 1 a11y violations caught
    code, r = run("a11y_scan.py", f"{FIX}/case1-a11y-violations/index.html")
    rules = {f["rule"] for f in r.get("findings", [])}
    check("a11y violations caught", code == 1 and
          {"image-alt", "form-label", "color-contrast", "html-lang",
           "link-name", "button-name", "duplicate-id", "heading-order",
           "target-size", "positive-tabindex"} <= rules, str(sorted(rules)))
    # 2 clean stays clean
    code, r = run("a11y_scan.py", f"{FIX}/case2-clean/index.html")
    check("clean HTML stays clean", code == 0 and r["findings"] == [], json.dumps(r)[:200])
    # 3 budgets over/under + baseline deltas + lighthouse parse
    code, r = run("budget_check.py", f"{FIX}/case3-budget/over.json")
    check("over-budget fails", code == 1 and r["verdict"] == "fail" and r["failed"] >= 4)
    code, r = run("budget_check.py", f"{FIX}/case3-budget/under.json",
                  "--baseline", f"{FIX}/case3-budget/baseline.json")
    deltas = {x["metric"]: x.get("delta") for x in r["results"]}
    check("under-budget passes with negative deltas",
          code == 0 and r["verdict"] == "pass" and deltas.get("lcp_ms") == -300, str(deltas))
    code, r = run("budget_check.py", f"{FIX}/case3-budget/lighthouse.json")
    check("lighthouse report parsed", r.get("source") == "lighthouse"
          and r["metrics"].get("lcp_ms") == 1950 and r["metrics"].get("js_bytes") == 230000)
    # 4 bundle bloated (generated) vs lean + diff
    with tempfile.TemporaryDirectory() as td:
        random.seed(7)
        blob = "".join(random.choice("abcdefghijklmnopqrstuvwxyz0123456789")
                       for _ in range(500000))
        open(f"{td}/vendor.aaaa1111.js", "w").write(blob)
        open(f"{td}/vendor.bbbb2222.js", "w").write(blob)
        code, r = run("bundle_audit.py", td)
        check("bloated bundle fails + duplicates named", code == 1
              and r["verdict"] == "fail" and r["identical_content_groups"]
              and r["same_stem_groups"], json.dumps(r.get("summary")))
        code, r = run("bundle_audit.py", f"{FIX}/case5-bundle-lean", "--baseline", td)
        check("lean bundle passes, diff negative", code == 0
              and r["diff_vs_baseline"]["total_delta_gzip"] < 0)
    # 5 visual identical / changed / slight-under-threshold / PNG decode
    code, r = run("visual_diff.py", f"{FIX}/case6-visual/base.ppm",
                  f"{FIX}/case6-visual/identical.ppm")
    check("identical images pass 0%", code == 0 and r["changed_pct"] == 0)
    code, r = run("visual_diff.py", f"{FIX}/case6-visual/base.ppm",
                  f"{FIX}/case6-visual/changed.ppm")
    check("changed half fails, bbox right side", code == 1
          and r["changed_pct"] == 50.0 and r["changed_bbox"]["x0"] == 20, json.dumps(r)[:200])
    code, r = run("visual_diff.py", f"{FIX}/case6-visual/base.ppm",
                  f"{FIX}/case6-visual/slight.ppm")
    check("slight shift under pixel threshold passes", code == 0 and r["changed_pixels"] == 0)
    with tempfile.TemporaryDirectory() as td:
        write_png(f"{td}/a.png", 20, 10, lambda x, y: (255, 255, 255))
        write_png(f"{td}/b.png", 20, 10, lambda x, y: (0, 0, 0) if x < 5 else (255, 255, 255))
        code, r = run("visual_diff.py", f"{td}/a.png", f"{td}/b.png")
        check("PNG decoder: quarter changed", code == 1 and r["changed_pct"] == 25.0,
              json.dumps(r)[:200])
    # 6 score: full pass = A; missing gates cannot earn A; failed gate fails overall
    with tempfile.TemporaryDirectory() as td:
        gates = []
        for name, script, args in [
                ("budget", "budget_check.py", [f"{FIX}/case3-budget/under.json"]),
                ("a11y", "a11y_scan.py", [f"{FIX}/case2-clean/index.html"]),
                ("bundle", "bundle_audit.py", [f"{FIX}/case5-bundle-lean"]),
                ("visual", "visual_diff.py", [f"{FIX}/case6-visual/base.ppm",
                                              f"{FIX}/case6-visual/identical.ppm"])]:
            out = f"{td}/{name}.json"
            run(script, *args, "--json-out", out)
            gates.append(out)
        proc = subprocess.run([sys.executable, f"{SCRIPTS}/score_report.py", *gates,
                               "--json-out", f"{td}/score.json"],
                              capture_output=True, text=True)
        score = json.load(open(f"{td}/score.json"))
        check("all gates pass = 100/A", proc.returncode == 0
              and score["total"] == 100 and score["grade"] == "A", json.dumps(score)[:200])
        proc = subprocess.run([sys.executable, f"{SCRIPTS}/score_report.py", gates[0],
                               "--json-out", f"{td}/score2.json"],
                              capture_output=True, text=True)
        score2 = json.load(open(f"{td}/score2.json"))
        check("unmeasured gates earn 0 (no A by skipping)",
              score2["total"] == 35 and score2["grade"] == "F", json.dumps(score2)[:200])

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n{passed}/{len(results)} evals passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
