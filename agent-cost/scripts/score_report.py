#!/usr/bin/env python3
"""Turn agent-cost findings JSON into a graded score + markdown report.

Overall = max(0, 100 - 30*critical - 15*high - 7*medium - 3*low);
info deducts 0, accepted half, fixed zero. Category subscores use the
same deductions within Catalog, Schema, Duplication, Always-loaded,
Cacheability; each starts at 100, so overall is NOT their average.
Grades: A >=90, B >=75, C >=60, D >=40, F <40. Open critical caps at D.
--compare OLD.json adds a before/after metrics + score delta section.
Stdlib only. Pattern adapted from agent-ready / agent-red-team.
"""
import argparse, json, sys
from collections import Counter, defaultdict

DEDUCT = {"critical": 30, "high": 15, "medium": 7, "low": 3, "info": 0}
CATEGORIES = ["Catalog", "Schema", "Duplication", "Always-loaded",
              "Cacheability"]
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
FORMULA = ("overall = 100 - sum of category deductions (critical 30, "
           "high 15, medium 7, low 3, info 0; accepted = half, fixed = 0). "
           "Subscores each start at 100, so overall is not their average.")


def score(data):
    findings = data.get("findings", data if isinstance(data, list) else [])
    total, critical = 100.0, 0
    counts, cat = Counter(), defaultdict(float)
    for f in findings:
        sev = str(f.get("severity", "info")).lower()
        status = str(f.get("status", "open")).lower()
        counts[(sev, status)] += 1
        if status == "fixed":
            continue
        d = DEDUCT.get(sev, 0) / (2 if status == "accepted" else 1)
        total -= d
        cat[f.get("category", "Catalog")] += d
        if sev == "critical" and status == "open":
            critical += 1
    total = max(0, round(total))
    grade = ("A" if total >= 90 else "B" if total >= 75 else
             "C" if total >= 60 else "D" if total >= 40 else "F")
    if critical and grade in "ABC":
        grade = "D"
    sub = {c: max(0, round(100 - cat.get(c, 0))) for c in CATEGORIES}
    return total, grade, sub, cat, counts, findings


def delta_lines(old, new):
    om, nm = old.get("metrics", {}), new.get("metrics", {})
    rows = []
    for key, label in [("tool_count", "Tools"),
                       ("catalog_estimated_tokens", "Catalog tokens (est.)"),
                       ("catalog_bytes", "Catalog bytes"),
                       ("always_loaded_estimated_tokens",
                        "Always-loaded tokens (est.)")]:
        if key in om and key in nm:
            d = nm[key] - om[key]
            pct = f" ({d/om[key]:+.1%})" if om[key] else ""
            rows.append(f"| {label} | {om[key]:,} | {nm[key]:,} | "
                        f"{d:+,}{pct} |")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("findings")
    ap.add_argument("--compare", help="earlier findings JSON for before/after")
    ap.add_argument("--markdown", help="also write a markdown report here")
    ap.add_argument("--target", default=None)
    a = ap.parse_args()
    try:
        data = json.load(open(a.findings))
        old = json.load(open(a.compare)) if a.compare else None
    except Exception as e:
        print(f"error: cannot read findings: {e}", file=sys.stderr); return 2
    total, grade, sub, cat, counts, findings = score(data)
    target = a.target or data.get("target", "(unspecified target)")
    print(f"Target: {target}")
    print(f"Cost-efficiency score: {total}/100  Grade: {grade}")
    for c in CATEGORIES:
        print(f"  {c}: {sub[c]}/100  (-{round(cat.get(c, 0))})")
    print(f"  Formula: {FORMULA}")
    if old:
        ot, og, *_ = score(old)
        print(f"  Before: {ot}/100 Grade {og} -> After: {total}/100 "
              f"Grade {grade} ({total-ot:+d})")
    if a.markdown:
        lines = [f"# Agent cost report — {target}", "",
                 f"**Score: {total}/100 · Grade: {grade}**", "",
                 f"Formula: {FORMULA}", "",
                 "| Category | Subscore | Deduction |", "|---|---|---|"]
        lines += [f"| {c} | {sub[c]}/100 | -{round(cat.get(c, 0))} |"
                  for c in CATEGORIES]
        m = data.get("metrics", {})
        if m:
            lines += ["", "## Measured surface (estimates)", "",
                      f"- Tools: {m.get('tool_count', '?')}; catalog "
                      f"~{m.get('catalog_estimated_tokens', 0):,} tokens "
                      f"({m.get('catalog_bytes', 0):,} bytes), "
                      f"{m.get('catalog_context_share', 0):.1%} of a "
                      f"{m.get('context_window', 0):,}-token window",
                      f"- Always-loaded: "
                      f"~{m.get('always_loaded_estimated_tokens', 0):,} tokens",
                      f"- Estimator: {data.get('estimator', 'unspecified')}"]
            if m.get("largest_tools"):
                lines += ["", "| Largest tools | Est. tokens | Bytes |",
                          "|---|---|---|"]
                lines += [f"| {t['name']} | {t['estimated_tokens']:,} | "
                          f"{t['bytes']:,} |" for t in m["largest_tools"][:10]]
        if old:
            ot, og, *_ = score(old)
            lines += ["", "## Before / after", "",
                      f"Score {ot}/100 ({og}) -> {total}/100 ({grade}), "
                      f"{total-ot:+d}.", "",
                      "| Metric | Before | After | Delta |",
                      "|---|---|---|---|"] + delta_lines(old, data)
        lines += ["", "## Findings (fix in this order)", "",
                  "| Sev | ID | Category | Finding |", "|---|---|---|---|"]
        ordered = sorted(findings, key=lambda x: (
            ORDER.get(x.get("severity"), 4), x.get("id", "")))
        lines += [f"| {f.get('severity','')} | {f.get('id','')} | "
                  f"{f.get('category','')} | {f.get('title','')} |"
                  for f in ordered]
        lines += ["", "## Fixes", ""]
        for f in ordered:
            if str(f.get("status", "open")).lower() == "fixed":
                continue
            lines += [f"### {f.get('id','')} — {f.get('title','')}",
                      f"- Evidence: {f.get('evidence','')}",
                      f"- Fix: {f.get('fix','')}", ""]
        lines += ["---",
                  "Token counts are estimates unless a provider tokenizer "
                  "was used; pricing changes — verify current rates and "
                  "confirm billing-critical numbers with the provider's "
                  "token counter and usage records."]
        open(a.markdown, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"wrote {a.markdown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
