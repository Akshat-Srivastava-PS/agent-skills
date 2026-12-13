#!/usr/bin/env python3
"""Eval runner: synthetic incident packs vs the skill's scripts.

Asserts top hypothesis class, top error signature, new-signature
detection, secret redaction, timeline ordering, and that a clean input
stays calm. Offline and deterministic. Exit 1 on any failure.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
FIX = os.path.join(HERE, "fixtures")

def run(script, *args):
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"{script} failed: {out.stderr.strip()}")
    return out.stdout

def main():
    cases = json.load(open(os.path.join(HERE, "cases.json")))["cases"]
    passed = failed = 0
    for case in cases:
        cid = case["id"]
        d = os.path.join(FIX, cid)
        checks = []
        try:
            if os.path.exists(os.path.join(d, "app.log")):
                args = [os.path.join(d, "app.log"), "--format", "json"]
                if case.get("baseline_until"):
                    args += ["--baseline-until", case["baseline_until"]]
                digest = json.loads(run("error_digest.py", *args))
                if "expect_error_count" in case:
                    checks.append(("error_count",
                                   digest["error_count"] == case["expect_error_count"]))
                if case.get("expect_top_signature_contains"):
                    top = digest["top_signatures"][0]["signature"]
                    checks.append(("top_signature",
                                   case["expect_top_signature_contains"] in top))
                if case.get("expect_new_signature"):
                    checks.append(("new_signature",
                                   len(digest["new_signatures_after_baseline"]) > 0))
                if case.get("expect_redacted"):
                    blob = json.dumps(digest)
                    checks.append(("digest_redacted",
                                   all(s not in blob for s in case["forbidden_strings"])
                                   and "REDACTED" in blob))
            if os.path.exists(os.path.join(d, "hypotheses.json")):
                ranked = json.loads(run("hypothesis_score.py",
                                        os.path.join(d, "hypotheses.json"),
                                        "--format", "json"))["ranked"]
                if case.get("expect_top_hypothesis"):
                    checks.append(("top_hypothesis",
                                   ranked[0]["id"] == case["expect_top_hypothesis"]))
                if case.get("expect_top_confidence_in"):
                    checks.append(("calm_confidence",
                                   ranked[0]["confidence"] in case["expect_top_confidence_in"]))
            if os.path.exists(os.path.join(d, "events.jsonl")):
                inputs = [os.path.join(d, "events.jsonl")]
                if os.path.exists(os.path.join(d, "app.log")):
                    inputs.append(os.path.join(d, "app.log"))
                tl = json.loads(run("timeline.py", *inputs, "--format", "json"))
                times = [e["ts_utc"] for e in tl["events"]]
                checks.append(("timeline_sorted", times == sorted(times) and len(times) > 0))
                if case.get("expect_redacted"):
                    blob = json.dumps(tl)
                    checks.append(("timeline_redacted",
                                   all(s not in blob for s in case["forbidden_strings"])))
        except Exception as e:  # noqa: BLE001
            checks.append((f"exception: {e}", False))
        ok = all(v for _, v in checks) and bool(checks)
        print(f"{'PASS' if ok else 'FAIL'} {cid}: " +
              ", ".join(f"{k}={'ok' if v else 'BAD'}" for k, v in checks))
        passed += ok
        failed += not ok
    print(f"\n{passed}/{passed + failed} PASS")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
