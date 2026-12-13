#!/usr/bin/env python3
"""Check performance metrics against budgets, with baseline deltas.

Inputs: a simple metrics JSON ({"lcp_ms": 2100, "cls": 0.05, ...}) or a
Lighthouse report JSON (audits.*.numericValue). Budgets JSON:
{"metrics": {"lcp_ms": {"max": 2500}, "performance_score": {"min": 0.9}}}
Defaults are the Core Web Vitals "good" thresholds (web.dev): LCP <= 2.5s,
INP <= 200ms, CLS <= 0.1. Lab data diagnoses; field p75 decides CWV pass.
Exit 0 = all gates pass, 1 = a budget failed, 2 = usage/input error.
Stdlib only.
"""
import argparse, json, sys

DEFAULT_BUDGETS = {
    "lcp_ms": {"max": 2500, "label": "LCP (ms)"},
    "inp_ms": {"max": 200, "label": "INP (ms)"},
    "cls": {"max": 0.1, "label": "CLS"},
    "tbt_ms": {"max": 200, "label": "Total Blocking Time (ms)"},
    "total_bytes": {"max": 1600000, "label": "Total transfer (bytes)"},
    "js_bytes": {"max": 350000, "label": "JavaScript transfer (bytes)"},
}
# Lighthouse audit id -> canonical metric (numericValue units: ms / unitless / bytes)
LH_MAP = {
    "largest-contentful-paint": "lcp_ms",
    "interaction-to-next-paint": "inp_ms",
    "cumulative-layout-shift": "cls",
    "total-blocking-time": "tbt_ms",
    "first-contentful-paint": "fcp_ms",
    "speed-index": "speed_index_ms",
    "total-byte-weight": "total_bytes",
}
ALIASES = {"lcp": "lcp_ms", "inp": "inp_ms", "tbt": "tbt_ms", "fcp": "fcp_ms"}


def load_metrics(path):
    with open(path) as f:
        data = json.load(f)
    metrics, source = {}, "simple"
    if isinstance(data, dict) and "audits" in data:
        source = "lighthouse"
        for audit_id, key in LH_MAP.items():
            audit = data["audits"].get(audit_id) or {}
            if isinstance(audit.get("numericValue"), (int, float)):
                metrics[key] = audit["numericValue"]
        cats = data.get("categories") or {}
        for name in ("performance", "accessibility"):
            score = (cats.get(name) or {}).get("score")
            if isinstance(score, (int, float)):
                metrics[f"{name}_score"] = score
        # JS bytes from resource-summary if present
        rs = (data["audits"].get("resource-summary") or {}).get("details") or {}
        for item in rs.get("items", []):
            if item.get("resourceType") == "script" and isinstance(item.get("transferSize"), (int, float)):
                metrics["js_bytes"] = item["transferSize"]
    elif isinstance(data, dict):
        raw = data.get("metrics", data)
        for k, v in raw.items():
            if isinstance(v, (int, float)):
                metrics[ALIASES.get(k, k)] = v
    else:
        raise ValueError("metrics file must be a JSON object")
    return metrics, source


def check(metrics, budgets, baseline=None):
    rows, failed = [], 0
    for key, rule in budgets.items():
        label = rule.get("label", key)
        if key not in metrics:
            rows.append({"metric": key, "label": label, "status": "not-measured",
                         "value": None, "budget": rule,
                         "note": "not in metrics input — not a pass"})
            continue
        value = metrics[key]
        ok = True
        if "max" in rule and value > rule["max"]:
            ok = False
        if "min" in rule and value < rule["min"]:
            ok = False
        row = {"metric": key, "label": label, "value": value, "budget": rule,
               "status": "pass" if ok else "fail"}
        if baseline and key in baseline:
            row["baseline"] = baseline[key]
            row["delta"] = round(value - baseline[key], 6)
            if baseline[key]:
                row["delta_pct"] = round(100.0 * (value - baseline[key]) / baseline[key], 2)
        if not ok:
            failed += 1
        rows.append(row)
    measured = [r for r in rows if r["status"] != "not-measured"]
    return {"gate": "performance-budgets",
            "verdict": "fail" if failed else ("pass" if measured else "not-measured"),
            "failed": failed, "results": rows,
            "note": "Lab metrics diagnose; Core Web Vitals pass is field p75 over 28 days."}


def to_markdown(report):
    lines = ["| Metric | Value | Budget | Baseline | Delta | Verdict |",
             "|---|---:|---:|---:|---:|---|"]
    for r in report["results"]:
        budget = r["budget"].get("max", r["budget"].get("min", ""))
        kind = "<=" if "max" in r["budget"] else ">="
        lines.append("| {} | {} | {} {} | {} | {} | {} |".format(
            r["label"], r["value"] if r["value"] is not None else "—",
            kind, budget, r.get("baseline", "—"),
            (f"{r['delta']:+} ({r.get('delta_pct', 0):+}%)" if "delta" in r else "—"),
            r["status"].upper()))
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("metrics", help="metrics JSON or Lighthouse report JSON")
    p.add_argument("--budgets", help="budgets JSON (default: CWV good thresholds)")
    p.add_argument("--baseline", help="baseline metrics JSON for deltas")
    p.add_argument("--json-out")
    p.add_argument("--markdown-out")
    args = p.parse_args(argv)
    try:
        metrics, source = load_metrics(args.metrics)
        budgets = DEFAULT_BUDGETS
        if args.budgets:
            with open(args.budgets) as f:
                budgets = json.load(f).get("metrics", {})
        baseline = load_metrics(args.baseline)[0] if args.baseline else None
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    report = check(metrics, budgets, baseline)
    report["source"] = source
    report["metrics"] = metrics
    out = json.dumps(report, indent=2)
    if args.json_out:
        open(args.json_out, "w").write(out + "\n")
    if args.markdown_out:
        open(args.markdown_out, "w").write(to_markdown(report))
    print(out)
    return 1 if report["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
