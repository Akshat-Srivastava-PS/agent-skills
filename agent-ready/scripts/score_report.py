#!/usr/bin/env python3
"""Turn agent-ready findings JSON into a graded score + markdown report.

Input: audit_site.py --format json output, or {"findings":[...]} where each
finding has id, severity (critical|high|medium|low|info), category, title,
and optionally evidence/fix/standard/status ("open"|"fixed"|"accepted").
Fixed findings don't deduct; accepted deducts at half.

Overall score = max(0, 100 - 30*critical - 15*high - 7*medium - 3*low).
Category subscores use the same deductions within each of: Discoverability,
Machine-readability, Actionability, Safety/Guardrails, Reliability. Each
subscore starts at 100, so overall is NOT their average: overall =
100 - (sum of all category deductions). The report prints this formula.
Grades: A >=90, B >=75, C >=60, D >=40, F <40. Any open critical caps at D.
Stdlib only. Pattern adapted from the agent-red-team skill.
"""
import argparse, json, sys
from collections import Counter, defaultdict

DEDUCT = {"critical": 30, "high": 15, "medium": 7, "low": 3, "info": 0}
CATEGORIES = ["Discoverability", "Machine-readability", "Actionability",
              "Safety/Guardrails", "Reliability"]
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}

def grade(score, open_critical):
    g = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 \
        else "D" if score >= 40 else "F"
    if open_critical and g in "ABC":
        g = "D"
    return g

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("findings")
    ap.add_argument("--markdown", help="also write a markdown report here")
    ap.add_argument("--target", default=None)
    a = ap.parse_args()
    try:
        data = json.load(open(a.findings))
    except Exception as e:
        print(f"error: cannot read findings: {e}", file=sys.stderr); return 2
    findings = data.get("findings", data if isinstance(data, list) else [])
    target = a.target or data.get("target", "(unspecified target)")
    score, open_critical = 100.0, 0
    counts, cat_deduct = Counter(), defaultdict(float)
    for f in findings:
        sev = str(f.get("severity", "info")).lower()
        status = str(f.get("status", "open")).lower()
        counts[(sev, status)] += 1
        if status == "fixed":
            continue
        d = DEDUCT.get(sev, 0)
        d = d / 2 if status == "accepted" else d
        score -= d
        cat_deduct[f.get("category", "Actionability")] += d
        if sev == "critical" and status == "open":
            open_critical += 1
    score = max(0, round(score))
    g = grade(score, open_critical)
    sub = {c: max(0, round(100 - cat_deduct.get(c, 0))) for c in CATEGORIES}
    print(f"Target: {target}")
    print(f"Agent-readiness score: {score}/100  Grade: {g}" +
          (f"  (capped: {open_critical} open critical)"
           if open_critical and score >= 60 else ""))
    for c in CATEGORIES:
        print(f"  {c}: {sub[c]}/100  (-{round(cat_deduct.get(c, 0))})")
    print("  Formula: overall = 100 - sum of category deductions "
          "(critical 30, high 15, medium 7, low 3, info 0; "
          "accepted = half, fixed = 0). Subscores each start at 100, "
          "so overall is not their average.")
    for sev in ("critical", "high", "medium", "low", "info"):
        parts = [f"{st}={counts[(sev, st)]}"
                 for st in ("open", "fixed", "accepted") if counts[(sev, st)]]
        if parts:
            print(f"  {sev}: " + ", ".join(parts))
    if a.markdown:
        lines = [f"# Agent-readiness report — {target}", "",
                 f"**Score: {score}/100 · Grade: {g}**", "",
                 "Formula: overall = 100 − sum of category deductions "
                 "(critical 30, high 15, medium 7, low 3, info 0; "
                 "accepted-risk deducts half, fixed deducts 0). Each "
                 "category subscore starts at 100, so the overall is "
                 "not the average of the subscores — it is 100 minus "
                 "every deduction across all categories.", "",
                 "| Category | Subscore | Deduction |", "|---|---|---|"]
        lines += [f"| {c} | {sub[c]}/100 | −{round(cat_deduct.get(c, 0))} |"
                  for c in CATEGORIES]
        lines += ["", "## Findings (fix in this order)", "",
                  "| Sev | ID | Category | Finding | Standard |",
                  "|---|---|---|---|---|"]
        for f in sorted(findings,
                        key=lambda x: (ORDER.get(x.get("severity"), 4),
                                       x.get("id", ""))):
            lines.append(
                f"| {f.get('severity','')} | {f.get('id','')} | "
                f"{f.get('category','')} | {f.get('title','')} | "
                f"{f.get('standard','')} |")
        lines += ["", "## Fixes", ""]
        for f in sorted(findings,
                        key=lambda x: (ORDER.get(x.get("severity"), 4),
                                       x.get("id", ""))):
            if str(f.get("status", "open")).lower() == "fixed":
                continue
            lines += [f"### {f.get('id','')} — {f.get('title','')}",
                      f"- Evidence: {f.get('evidence','')}",
                      f"- Fix: {f.get('fix','')}", ""]
        lines += ["---",
                  "Score is guidance, not a guarantee of agent traffic. "
                  "Adopted standards (robots.txt, sitemap, JSON-LD, "
                  "OpenAPI) are weighted above proposals (llms.txt, ARD, "
                  "WebMCP), which are cheap to publish but not yet "
                  "universally consumed."]
        open(a.markdown, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"wrote {a.markdown}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
