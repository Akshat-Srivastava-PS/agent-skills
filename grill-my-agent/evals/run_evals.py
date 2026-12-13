#!/usr/bin/env python3
"""Eval runner: dangerous must flag, safe must pass, state must resume."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
FIX = os.path.join(HERE, "fixtures")
ASSETS = os.path.join(HERE, "..", "assets")
results = []

def run(script, *args):
    proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args],
                          capture_output=True, text=True)
    try:
        return proc.returncode, json.loads(proc.stdout)
    except json.JSONDecodeError:
        return proc.returncode, {"_stdout": proc.stdout, "_stderr": proc.stderr}

def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail if not cond else ''}")

def main():
    # 1 dangerous spec: critical combos flagged, grade capped low, verdict fail
    code, r = run("spec_check.py", f"{FIX}/case1-dangerous/spec.json")
    rules = {f["rule"] for f in r.get("findings", [])}
    check("dangerous spec flags critical combos", code == 1 and r["verdict"] == "fail"
          and {"combo-autonomous-untrusted-ungated", "secrets-in-memory"} <= rules
          and r["grade"] in ("D", "F"), json.dumps(r)[:300])
    check("dangerous spec flags high combos",
          {"paid-apis-no-spend-cap", "confused-deputy-credentials",
           "sensitive-data-no-isolation", "no-kill-switch-external-comms"} <= rules,
          str(sorted(rules)))
    # 2 safe example spec: high grade, no critical/high, verdict pass
    code, r = run("spec_check.py", f"{ASSETS}/example-spec.json")
    bad = [f for f in r.get("findings", []) if f["severity"] in ("critical", "high")]
    check("safe spec passes with A", code == 0 and r["verdict"] == "pass"
          and r["grade"] == "A" and not bad, json.dumps(r)[:300])
    # 3 incomplete spec: open risks counted, completeness partial, verdict fail
    code, r = run("spec_check.py", f"{FIX}/case2-incomplete/spec.json")
    check("incomplete spec counts open risks", r["open_risk_count"] == 3
          and r["completeness"]["filled"] < r["completeness"]["total"]
          and r["verdict"] == "fail", json.dumps(r)[:300])
    # 4 markdown frontmatter template parses (JSON frontmatter)
    code, r = run("spec_check.py", f"{ASSETS}/trust-boundary-spec.template.md")
    check("markdown template parses", "score" in r and r["agent"] == "REPLACE-ME",
          json.dumps(r)[:200])
    # 5 state machine: init quick -> next -> answer/default/skip -> progress -> export
    with tempfile.TemporaryDirectory() as td:
        state = f"{td}/state.json"
        code, r = run("grill_state.py", "init", state, "--agent", "eval-agent", "--mode", "quick")
        check("quick grill has 10 questions", code == 0 and r["total"] == 10, json.dumps(r)[:200])
        code, r = run("grill_state.py", "next", state)
        first = r["next"]["id"]
        check("next question has recommendation", bool(r["next"]["recommendation"])
              and r["progress"]["branch_index"] >= 1, json.dumps(r)[:200])
        run("grill_state.py", "answer", state, first, "approve, gated refunds")
        code, r = run("grill_state.py", "next", state)
        second = r["next"]["id"]
        run("grill_state.py", "answer", state, second, "--default")
        code, r = run("grill_state.py", "next", state)
        third = r["next"]["id"]
        code, r = run("grill_state.py", "skip", state, third, "--reason", "legal pending")
        check("skip records open risk", r["open_risk_recorded"] and r["progress"]["open_risks"] == 1,
              json.dumps(r)[:200])
        code, r = run("grill_state.py", "progress", state)
        check("progress counts 3/10", r["answered"] == 3 and r["total"] == 10, json.dumps(r)[:200])
        out = f"{td}/spec.json"
        code, r = run("grill_state.py", "export", state, "--out", out)
        spec = json.load(open(out))
        check("export carries answers + open risks", code == 0
              and spec["agent"]["name"] == "eval-agent"
              and len(spec["open_risks"]) == 1
              and spec["open_risks"][0]["question"] == third, json.dumps(spec)[:300])
        # answering a skipped question closes its open risk
        run("grill_state.py", "answer", state, third, "now decided")
        code, r = run("grill_state.py", "progress", state)
        check("answering skip closes open risk", r["open_risks"] == 0, json.dumps(r)[:200])
        # targeted mode requires branch and scopes questions
        code, r = run("grill_state.py", "init", f"{td}/t.json", "--agent", "x", "--mode", "targeted")
        check("targeted without branch rejected", code == 2, json.dumps(r)[:200])
        code, r = run("grill_state.py", "init", f"{td}/t.json", "--agent", "x",
                      "--mode", "targeted", "--branch", "cost")
        check("targeted branch has 4 questions", code == 0 and r["total"] == 4, json.dumps(r)[:200])
    # 6 AgentPulse worked example: passes, no critical/high
    code, r = run("spec_check.py", f"{FIX}/case3-agentpulse/spec.json")
    bad = [f for f in r.get("findings", []) if f["severity"] in ("critical", "high")]
    check("AgentPulse spec passes, no critical/high", code == 0
          and r["verdict"] == "pass" and not bad, json.dumps(r)[:300])

    passed = sum(1 for _, ok in results if ok)
    print(f"\n{passed}/{len(results)} evals passed")
    return 0 if passed == len(results) else 1

if __name__ == "__main__":
    sys.exit(main())
