#!/usr/bin/env python3
"""Eval harness: audit fixtures, estimator and scorer checks.
Usage: python3 evals/run_evals.py (exit 1 on any failure)"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
ASSETS = os.path.join(HERE, "..", "assets")
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def run(*args):
    return subprocess.run([sys.executable, *args],
                          capture_output=True, text=True)


def audit(case):
    out = run(os.path.join(SCRIPTS, "audit_cost.py"),
              os.path.join(HERE, "fixtures", case), "--format", "json")
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return json.loads(out.stdout)


def main():
    cases = json.load(open(os.path.join(HERE, "cases.json")))
    failed = 0
    results = {}
    for c in cases:
        try:
            data = audit(c["case"]); results[c["case"]] = data
            findings = data["findings"]
        except Exception as e:
            print(f"FAIL {c['case']}: auditor error {e}"); failed += 1
            continue
        ids = {f["id"] for f in findings}
        sevs = [f["severity"] for f in findings]
        problems = [f"missing {w}" for w in c.get("expect_ids", [])
                    if w not in ids]
        if "expect_min_severity" in c and (
                not sevs or min(ORDER[s] for s in sevs)
                > ORDER[c["expect_min_severity"]]):
            problems.append(f"no finding at >= {c['expect_min_severity']}")
        if "expect_max_severity" in c:
            bad = [s for s in sevs if ORDER[s] < ORDER[c["expect_max_severity"]]]
            if bad:
                problems.append(f"unexpected severities {bad} (clean fixture)")
        if problems:
            failed += 1
            print(f"FAIL {c['case']}: {'; '.join(problems)} (got {sorted(ids)})")
        else:
            print(f"PASS {c['case']}: {sorted(ids) or 'no findings'}")

    with tempfile.TemporaryDirectory() as td:
        # Estimator: caching beats no-cache; cost grows with turns.
        out = run(os.path.join(SCRIPTS, "estimate_session.py"),
                  "--catalog-tokens", "55000", "--turns", "20",
                  "--pricing", os.path.join(ASSETS, "pricing.example.json"),
                  "--model", "example-sonnet", "--format", "json")
        try:
            est = json.loads(out.stdout)
            e = est["estimate"]
            sens = [r["session_cached_usd"]
                    for r in est["sensitivity_by_turns"]]
            ok = (e["session_cached_usd"] < e["session_no_cache_usd"]
                  and sens == sorted(sens) and e["cache_saving_pct"] > 0)
        except Exception:
            ok = False
        print(("PASS" if ok else "FAIL") +
              " estimate_session: cached < uncached, sensitivity monotonic")
        failed += 0 if ok else 1

        # Scorer: clean outscores bloated; compare renders before/after.
        scores = {}
        for case in ("case1-bloated-catalog", "case5-clean-setup"):
            fp = os.path.join(td, case + ".json")
            json.dump(results[case], open(fp, "w"))
            out = run(os.path.join(SCRIPTS, "score_report.py"), fp)
            for line in out.stdout.splitlines():
                if "score:" in line:
                    scores[case] = int(line.split("score:")[1]
                                       .split("/")[0].strip())
        md = os.path.join(td, "report.md")
        out = run(os.path.join(SCRIPTS, "score_report.py"),
                  os.path.join(td, "case5-clean-setup.json"),
                  "--compare", os.path.join(td, "case1-bloated-catalog.json"),
                  "--markdown", md)
        report = open(md).read() if os.path.exists(md) else ""
        ok = (scores.get("case5-clean-setup", 0)
              > scores.get("case1-bloated-catalog", 100)
              and "Before / after" in report and "Formula:" in report)
        print(("PASS" if ok else "FAIL") +
              f" score_report: clean={scores.get('case5-clean-setup')} > "
              f"bloated={scores.get('case1-bloated-catalog')}, "
              "before/after + formula rendered")
        failed += 0 if ok else 1

    total = len(cases) + 2
    print(f"\n{total - failed}/{total} eval cases passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
