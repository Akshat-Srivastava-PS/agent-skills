#!/usr/bin/env python3
"""Combine gate JSONs (budget_check, a11y_scan, bundle_audit, visual_diff)
into a graded proof report (A-F) with before/after. Formula printed in the
report. Unmeasured gates score 0 for their weight and are named — an agent
cannot earn an A by skipping gates. Weights: performance 35, accessibility
30, bundle 20, visual 15. Exit 1 if grade is D/F or any gate failed.
Stdlib only.
"""
import argparse, json, sys

WEIGHTS = {"performance-budgets": 35, "accessibility-static": 30,
           "bundle": 20, "visual": 15}
LABELS = {"performance-budgets": "Performance budgets",
          "accessibility-static": "Accessibility (static subset)",
          "bundle": "Bundle size", "visual": "Visual regression"}


def gate_score(report):
    gate = report.get("gate")
    if gate == "performance-budgets":
        rows = [r for r in report.get("results", []) if r["status"] != "not-measured"]
        if not rows:
            return None
        return round(100 * sum(1 for r in rows if r["status"] == "pass") / len(rows), 1)
    if gate == "accessibility-static":
        c = report.get("counts", {})
        deduct = c.get("critical", 0) * 25 + c.get("serious", 0) * 12 \
            + c.get("moderate", 0) * 5 + c.get("minor", 0) * 2
        return max(0, 100 - deduct)
    if gate == "bundle":
        checks = report.get("budget_checks", [])
        if not checks:
            return None
        base = 100 * sum(1 for c in checks if c["status"] == "pass") / len(checks)
        extra = len(report.get("identical_content_groups", [])) * 5 \
            + len(report.get("same_stem_groups", {})) * 5
        return max(0, round(base - extra, 1))
    if gate == "visual":
        if "changed_ratio" not in report:
            return 0
        ratio, cap = report["changed_ratio"], report.get("max_diff_ratio", 0.001) or 0.001
        if ratio <= cap:
            return 100
        return max(0, round(100 - 50 * min(2.0, ratio / (10 * cap)), 1))
    return None


def grade(score):
    return "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 \
        else "D" if score >= 60 else "F"


def combine(reports, before_reports=None):
    by_gate = {r.get("gate"): r for r in reports}
    before_by_gate = {r.get("gate"): r for r in (before_reports or [])}
    rows, total, any_fail = [], 0.0, False
    for gate, weight in WEIGHTS.items():
        report = by_gate.get(gate)
        score = gate_score(report) if report else None
        before = gate_score(before_by_gate[gate]) if gate in before_by_gate else None
        earned = 0.0 if score is None else weight * score / 100.0
        total += earned
        if report and report.get("verdict") == "fail":
            any_fail = True
        rows.append({"gate": gate, "label": LABELS[gate], "weight": weight,
                     "score": score, "before_score": before,
                     "delta": None if (score is None or before is None) else round(score - before, 1),
                     "verdict": report.get("verdict") if report else "not-measured"})
    total = round(total, 1)
    return {"total": total, "grade": grade(total), "any_gate_failed": any_fail,
            "gates": rows,
            "formula": "total = sum(weight * gate_score/100); weights perf 35, a11y 30, "
                       "bundle 20, visual 15; unmeasured gate earns 0",
            "verdict": "fail" if (any_fail or total < 70) else "pass"}


def to_markdown(report, title="Frontend proof report"):
    lines = [f"# {title}", "",
             f"**Score: {report['total']}/100 — Grade {report['grade']}** "
             f"({'PASS' if report['verdict'] == 'pass' else 'FAIL'})", "",
             "| Gate | Weight | Before | After | Delta | Verdict |",
             "|---|---:|---:|---:|---:|---|"]
    for g in report["gates"]:
        fmt = lambda v: "—" if v is None else str(v)
        lines.append(f"| {g['label']} | {g['weight']} | {fmt(g['before_score'])} | "
                     f"{fmt(g['score'])} | {fmt(g['delta'])} | {g['verdict'].upper()} |")
    lines += ["", f"Formula: {report['formula']}", "",
              "Limits: lab metrics are not field Core Web Vitals; static a11y is a "
              "subset of WCAG; visual diff measures change, not correctness."]
    return "\n".join(lines) + "\n"


def load(paths):
    out = []
    for p in paths:
        with open(p) as f:
            out.append(json.load(f))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gates", nargs="+", help="gate JSON files (after state)")
    p.add_argument("--before", nargs="*", default=[], help="gate JSON files (before state)")
    p.add_argument("--title", default="Frontend proof report")
    p.add_argument("--markdown-out")
    p.add_argument("--json-out")
    args = p.parse_args(argv)
    try:
        report = combine(load(args.gates), load(args.before))
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    md = to_markdown(report, args.title)
    if args.markdown_out:
        open(args.markdown_out, "w").write(md)
    if args.json_out:
        open(args.json_out, "w").write(json.dumps(report, indent=2) + "\n")
    print(md)
    print(json.dumps(report, indent=2))
    return 1 if report["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
