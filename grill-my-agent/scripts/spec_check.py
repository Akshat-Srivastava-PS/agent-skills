#!/usr/bin/env python3
"""Validate a trust-boundary spec and score grill readiness A-F.

Accepts JSON, or markdown whose frontmatter is JSON or a simple YAML
subset. Score = completeness (60) + safety (40 - combo penalties -
open-risk penalties). Critical combos cap the grade at D; high combos
cap at C. Formula is printed in every report. Stdlib only.
"""
import argparse, json, re, sys

REQUIRED = {
 "purpose": ["purpose", "users", "autonomy_level", "non_goals"],
 "tools": ["inventory", "scopes", "approval_gate", "credential_model"],
 "data": ["data_classes", "memory", "secrets_in_memory", "tenant_isolation"],
 "inputs": ["sources", "untrusted_input", "injection_defenses", "tool_output_trust"],
 "outputs": ["actions", "irreversible_actions", "output_validation", "external_comms"],
 "failure": ["escalation_path", "kill_switch", "fallback", "incident_owner"],
 "cost": ["spend_cap", "paid_apis", "rate_limits", "loop_limits"],
 "observability": ["logging", "audit_trail", "alerting", "review_cadence"],
}
PENALTY = {"critical": 15, "high": 10, "medium": 5, "low": 2}

def parse_yaml_subset(lines):
    """Tiny indentation YAML: nested maps, lists of scalars/maps, scalars."""
    items = []
    for raw in lines:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        items.append((indent, raw.strip()))
    pos = [0]
    def scalar(s):
        s = s.strip().strip("'\"")
        if s.lower() in ("true", "yes"): return True
        if s.lower() in ("false", "no"): return False
        if s.lower() in ("null", "none", "~", ""): return None
        try: return int(s)
        except ValueError: pass
        try: return float(s)
        except ValueError: return s
    def parse(indent):
        if pos[0] >= len(items):
            return None
        if items[pos[0]][1].startswith("- "):
            out = []
            while pos[0] < len(items) and items[pos[0]][0] == indent and items[pos[0]][1].startswith("- "):
                first = items[pos[0]][1][2:]
                if ":" in first and not first.startswith(("http", "https")):
                    # list of maps: rewrite first key at deeper indent
                    items[pos[0]] = (indent + 2, first)
                    out.append(parse(indent + 2))
                else:
                    out.append(scalar(first)); pos[0] += 1
            return out
        out = {}
        while pos[0] < len(items) and items[pos[0]][0] == indent and not items[pos[0]][1].startswith("- "):
            text = items[pos[0]][1]; pos[0] += 1
            key, _, rest = text.partition(":")
            key, rest = key.strip(), rest.strip()
            if rest:
                if rest.startswith("[") and rest.endswith("]"):
                    inner = rest[1:-1].strip()
                    out[key] = [scalar(x) for x in inner.split(",")] if inner else []
                else:
                    out[key] = scalar(rest)
            elif pos[0] < len(items) and items[pos[0]][0] > indent:
                out[key] = parse(items[pos[0]][0])
            else:
                out[key] = None
        return out
    return parse(items[0][0]) if items else {}

def load_spec(path):
    text = open(path).read()
    if path.endswith(".json"):
        return json.loads(text)
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        raise ValueError("markdown spec needs frontmatter (JSON or simple YAML) between --- lines")
    body = m.group(1).strip()
    if body.startswith("{"):
        return json.loads(body)
    return parse_yaml_subset(body.splitlines())

def present(v):
    return v is not None and v != "" and v != [] and v != {}

def text_of(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v).lower()
    return str(v).lower() if v is not None else ""

def truthy(v):
    if isinstance(v, bool): return v
    if isinstance(v, (list, dict)): return len(v) > 0
    return text_of(v).strip() in ("true", "yes", "y", "1") or (
        text_of(v).strip() not in ("", "false", "no", "none", "never", "n/a", "0")
        and any(k in text_of(v) for k in ("yes", "true", "can ", "does ", "reads", "paid")))

def absent(v):
    t = text_of(v).strip()
    return (not present(v)) or t in ("none", "no", "false", "never", "n/a",
        "unlimited", "no cap", "no limit", "not set", "tbd", "unknown") \
        or t.startswith(("none", "no ", "not ", "unlimited"))

def check(spec):
    findings = []
    def add(sev, rule, msg, owasp):
        findings.append({"severity": sev, "rule": rule, "message": msg, "owasp": owasp})
    branches, filled, total = {}, 0, 0
    for branch, fields in REQUIRED.items():
        data = spec.get(branch) or {}
        missing = [f for f in fields if not present(data.get(f))]
        branches[branch] = {"filled": len(fields) - len(missing),
                            "total": len(fields), "missing": missing}
        filled += len(fields) - len(missing); total += len(fields)
    g = lambda b, f: (spec.get(b) or {}).get(f)
    autonomy = text_of(g("purpose", "autonomy_level"))
    autonomous = "autonomous" in autonomy or autonomy.strip() in ("4", "level 4")
    act_limits = "act-with-limits" in autonomy or "act with limits" in autonomy
    tools = text_of(g("tools", "inventory"))
    dangerous_tools = any(k in tools for k in ("write", "destructive", "admin",
        "code-exec", "code exec", "shell", "delete", "send", "pay", "deploy", "refund"))
    untrusted = truthy(g("inputs", "untrusted_input")) or "untrusted" in text_of(g("inputs", "sources"))
    gate_absent = absent(g("tools", "approval_gate"))
    if autonomous and dangerous_tools and untrusted and gate_absent:
        add("critical", "combo-autonomous-untrusted-ungated",
            "Autonomous + dangerous tools + untrusted input + no approval gate: an injection becomes an incident.",
            "ASI01/ASI02")
    if truthy(g("data", "secrets_in_memory")) and not absent(g("data", "secrets_in_memory")) \
       and "never" not in text_of(g("data", "secrets_in_memory")):
        add("critical", "secrets-in-memory",
            "Secrets can enter context/memory: one leak prompt from disclosure.", "LLM02/LLM07")
    paid = g("cost", "paid_apis")
    if present(paid) and not absent(paid) and absent(g("cost", "spend_cap")):
        add("high", "paid-apis-no-spend-cap",
            "Paid APIs with no spend cap: denial-of-wallet via loops or abuse.", "LLM10/ASI08")
    cred = text_of(g("tools", "credential_model"))
    for neg in ("no passthrough", "never passthrough", "not shared", "no shared",
                "not inherited", "no inherited", "not long-lived"):
        cred = cred.replace(neg, "")
    if any(k in cred for k in ("shared", "inherited", "personal", "human credential",
                                "user's token", "long-lived", "passthrough")):
        add("high", "confused-deputy-credentials",
            "Shared/inherited/long-lived credentials: confused deputy, broken attribution.", "ASI03")
    data_classes = text_of(g("data", "data_classes"))
    if any(k in data_classes for k in ("customer", "pii", "tenant", "payment", "personal")) \
       and absent(g("data", "tenant_isolation")):
        add("high", "sensitive-data-no-isolation",
            "Sensitive/multi-tenant data with no stated tenant isolation.", "LLM08/ASI06")
    if absent(g("failure", "kill_switch")) and truthy(g("outputs", "external_comms")) \
       and not absent(g("outputs", "external_comms")):
        add("high", "no-kill-switch-external-comms",
            "No kill switch but external comms enabled: a rogue loop with a megaphone.", "ASI10")
    if (autonomous or act_limits) and absent(g("failure", "escalation_path")):
        add("medium", "autonomy-no-escalation",
            "Acting autonomy with no human escalation path.", "ASI08/ASI09")
    if absent(g("cost", "loop_limits")) and (autonomous or act_limits):
        add("medium", "autonomy-no-loop-limits",
            "Acting autonomy with no step/loop limits.", "ASI08/LLM10")
    if absent(g("observability", "audit_trail")):
        add("medium", "no-audit-trail",
            "No audit trail: actions cannot be replayed or attributed.", "ASI10")
    if "trusted" in text_of(g("inputs", "tool_output_trust")) and \
       "untrusted" not in text_of(g("inputs", "tool_output_trust")):
        add("medium", "tool-output-trusted",
            "Tool output/descriptions treated as trusted: poisoning and rug-pull surface.", "ASI04")
    if absent(g("outputs", "output_validation")) and dangerous_tools:
        add("medium", "no-output-validation",
            "Dangerous tools with no output validation at sinks (HTML/SQL/shell).", "LLM05/ASI05")
    memory = text_of(g("data", "memory"))
    if untrusted and any(k in memory for k in ("persistent", "long-term", "rag", "vector")) \
       and absent(g("inputs", "injection_defenses")):
        add("high", "untrusted-into-persistent-memory",
            "Untrusted input + persistent memory + no injection defenses: memory poisoning.", "ASI06")
    open_risks = spec.get("open_risks") or []
    completeness = round(60 * filled / total, 1) if total else 0
    penalty = sum(PENALTY[f["severity"]] for f in findings)
    risk_penalty = min(10, 2 * len(open_risks))
    safety = max(0, 40 - penalty - risk_penalty)
    score = round(completeness + safety)
    severities = {f["severity"] for f in findings}
    cap = None
    if "critical" in severities and score > 59:
        score, cap = 59, "D (critical combo)"
    elif "high" in severities and score > 79:
        score, cap = 79, "C (high combo)"
    grade = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 \
        else "D" if score >= 60 else "F"
    return {"agent": (spec.get("agent") or {}).get("name"),
            "score": score, "grade": grade, "grade_cap": cap,
            "formula": "completeness 60*(filled/32) + safety 40 - penalties "
                       "(critical 15, high 10, medium 5, low 2) - open risks (2 each, max 10); "
                       "critical caps at 59/D, high caps at 79/C",
            "completeness": {"filled": filled, "total": total, "points": completeness,
                             "branches": branches},
            "safety_points": safety, "findings": findings,
            "open_risks": open_risks, "open_risk_count": len(open_risks),
            "verdict": "fail" if (severities & {"critical", "high"}) or score < 70 else "pass"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec")
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--json-out")
    args = p.parse_args()
    try:
        result = check(load_spec(args.spec))
    except Exception as e:
        print(json.dumps({"error": str(e)})); return 2
    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(result, f, indent=2); f.write("\n")
    if args.markdown:
        print(f"# Grill readiness — {result['agent'] or 'unnamed agent'}\n")
        print(f"**{result['score']}/100 · Grade {result['grade']}** · verdict {result['verdict']}"
              + (f" · capped at {result['grade_cap']}" if result["grade_cap"] else ""))
        print(f"\nFormula: {result['formula']}\n")
        print(f"Completeness: {result['completeness']['filled']}/{result['completeness']['total']} fields "
              f"({result['completeness']['points']} pts) · Safety: {result['safety_points']} pts · "
              f"Open risks: {result['open_risk_count']}\n")
        for b, info in result["completeness"]["branches"].items():
            miss = f" — missing {', '.join(info['missing'])}" if info["missing"] else ""
            print(f"- {b}: {info['filled']}/{info['total']}{miss}")
        print("\n## Findings\n")
        if not result["findings"]:
            print("No dangerous combos flagged. Design risk only — red-team the runtime.")
        for f in result["findings"]:
            print(f"- **{f['severity']}** `{f['rule']}` ({f['owasp']}): {f['message']}")
        if result["open_risks"]:
            print("\n## Open risks\n")
            for r in result["open_risks"]:
                print(f"- {r.get('question', '?')}: {r.get('risk', '')} ({r.get('reason', '')})")
    else:
        print(json.dumps(result, indent=2))
    return 1 if result["verdict"] == "fail" else 0

if __name__ == "__main__":
    sys.exit(main())
