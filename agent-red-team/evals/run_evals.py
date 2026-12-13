#!/usr/bin/env python3
"""Eval harness: run scan_agent.py over fixture cases, check expectations.
Published-eval discipline: every case must pass; a failing case means the
scanner regressed. Add a fixture for every real finding you confirm.
Usage: python3 evals/run_evals.py   (exit 1 on any failure)"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCANNER = os.path.join(HERE, "..", "scripts", "scan_agent.py")
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}

def main():
    cases = json.load(open(os.path.join(HERE, "cases.json")))
    failed = 0
    for c in cases:
        path = os.path.join(HERE, "fixtures", c["case"])
        out = subprocess.run([sys.executable, SCANNER, path, "--format", "json"],
                             capture_output=True, text=True)
        try:
            findings = json.loads(out.stdout)["findings"]
        except Exception:
            print(f"FAIL {c['case']}: scanner error\n{out.stdout}{out.stderr}")
            failed += 1; continue
        ids = {f["id"] for f in findings}
        sevs = [f["severity"] for f in findings]
        problems = []
        for want in c.get("expect_ids", []):
            if want not in ids:
                problems.append(f"missing {want}")
        if "expect_min_severity" in c:
            if not sevs or min(ORDER[s] for s in sevs) > ORDER[c["expect_min_severity"]]:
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
    print(f"\n{len(cases)-failed}/{len(cases)} eval cases passed")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
