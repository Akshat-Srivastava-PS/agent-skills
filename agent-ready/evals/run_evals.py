#!/usr/bin/env python3
"""Eval harness: audit fixture sites, check expectations, plus generator
and scorer checks. Published-eval discipline: every case must pass; a
failing case means the auditor regressed. Add a fixture for every real
site pattern you confirm.
Usage: python3 evals/run_evals.py   (exit 1 on any failure)"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}

def run(*args):
    return subprocess.run([sys.executable, *args],
                          capture_output=True, text=True)

def audit(case):
    out = run(os.path.join(SCRIPTS, "audit_site.py"),
              os.path.join(HERE, "fixtures", case), "--format", "json")
    return json.loads(out.stdout)["findings"]

def main():
    cases = json.load(open(os.path.join(HERE, "cases.json")))
    failed = 0
    for c in cases:
        try:
            findings = audit(c["case"])
        except Exception as e:
            print(f"FAIL {c['case']}: auditor error {e}"); failed += 1
            continue
        ids = {f["id"] for f in findings}
        sevs = [f["severity"] for f in findings]
        problems = [f"missing {w}" for w in c.get("expect_ids", [])
                    if w not in ids]
        problems += [f"unexpected {w}" for w in c.get("expect_not_ids", [])
                     if w in ids]
        if "expect_min_severity" in c and (
                not sevs or min(ORDER[s] for s in sevs)
                > ORDER[c["expect_min_severity"]]):
            problems.append(f"no finding at >= {c['expect_min_severity']}")
        if "expect_max_severity" in c:
            bad = [s for s in sevs if ORDER[s] < ORDER[c["expect_max_severity"]]]
            if bad:
                problems.append(f"unexpected severities {bad} (ready fixture)")
        if problems:
            failed += 1
            print(f"FAIL {c['case']}: {'; '.join(problems)} (got {sorted(ids)})")
        else:
            print(f"PASS {c['case']}: {sorted(ids) or 'no findings'}")

    # Generator: inventory -> llms.txt must validate; broken file must not.
    inv = {"name": "Acme Docs",
           "summary": "Acme API docs for agents.",
           "sections": [{"title": "Docs", "links": [
               {"name": "Quickstart",
                "url": "https://acme.example/quickstart.md",
                "notes": "5-minute setup"}]}],
           "optional": [{"name": "Changelog",
                         "url": "https://acme.example/changelog.md"}]}
    with tempfile.TemporaryDirectory() as td:
        inv_p, out_p = os.path.join(td, "inv.json"), os.path.join(td, "llms.txt")
        json.dump(inv, open(inv_p, "w"))
        gen = run(os.path.join(SCRIPTS, "gen_llms_txt.py"), inv_p, "-o", out_p)
        val = run(os.path.join(SCRIPTS, "gen_llms_txt.py"),
                  "--validate", out_p)
        bad = run(os.path.join(SCRIPTS, "gen_llms_txt.py"), "--validate",
                  os.path.join(HERE, "fixtures", "case5-broken-llms",
                               "llms.txt"))
        if gen.returncode == 0 and val.returncode == 0 and bad.returncode == 1:
            print("PASS gen_llms_txt: generated file validates, broken "
                  "fixture rejected")
        else:
            failed += 1
            print(f"FAIL gen_llms_txt: gen={gen.returncode} "
                  f"val={val.returncode} bad={bad.returncode}")

        # Scorer: ready site must outscore bare site.
        scores = {}
        for case in ("case1-bare-site", "case2-ready-site"):
            fp = os.path.join(td, case + ".json")
            json.dump({"target": case, "findings": audit(case)}, open(fp, "w"))
            out = run(os.path.join(SCRIPTS, "score_report.py"), fp)
            for line in out.stdout.splitlines():
                if "score:" in line:
                    scores[case] = int(line.split("score:")[1]
                                       .split("/")[0].strip())
        if scores.get("case2-ready-site", 0) > scores.get("case1-bare-site", 100):
            print(f"PASS score_report: ready={scores['case2-ready-site']} "
                  f"> bare={scores['case1-bare-site']}")
        else:
            failed += 1
            print(f"FAIL score_report: {scores}")

    total = len(cases) + 2
    print(f"\n{total - failed}/{total} eval cases passed")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
