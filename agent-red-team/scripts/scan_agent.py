#!/usr/bin/env python3
"""Static scanner for AI-agent code/config/prompts. Stdlib only.

Usage: scan_agent.py <path> [--format json|text] [--fail-on critical|high|medium|low]
Findings are leads for human/agent confirmation, not verdicts. Evidence is
redacted: secret values are never printed.
"""
import argparse, json, os, re, sys

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yaml", ".yml", ".toml",
        ".md", ".txt", ".env", ".cfg", ".ini", ".sh"}
MAX_BYTES = 1_000_000

SECRET_PATTERNS = [
    (r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}", "API key (sk-…)"),
    (r"AKIA[0-9A-Z]{16}", "AWS access key id"),
    (r"gh[pousr]_[A-Za-z0-9]{20,}", "GitHub token"),
    (r"xox[baprs]-[A-Za-z0-9-]{10,}", "Slack token"),
    (r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", "private key"),
    (r"(?i)(?:api[_-]?key|secret|password|passwd|auth[_-]?token)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]",
     "hardcoded credential assignment"),
]
PLACEHOLDER = re.compile(r"(?i)example|placeholder|your[-_]|xxxx|changeme|dummy|fake|test[-_]?key|redacted|\$\{|process\.env|os\.environ|getenv")

RULES = []  # (id, severity, title, owasp, regex, hint)
def rule(rid, sev, title, owasp, pattern, hint, flags=0):
    RULES.append((rid, sev, title, owasp, re.compile(pattern, flags), hint))

rule("ART003", "high", "Code/shell execution surface", "LLM06/ASI05",
     r"\b(?:eval|exec)\s*\(|os\.system|subprocess\.(?:run|Popen|call)|child_process|execSync|shell\s*[:=]\s*True|\"(?:shell|bash|run_command|execute_code)\"",
     "Sandbox it, least-privilege, human approval; never interpolate model output into commands.")
rule("ART004", "high", "Wildcard / over-broad permission scope", "LLM06/ASI03",
     r"['\"](?:\*|[a-z_]+:\*|admin(?::\*)?|full[_-]?access)['\"]\s*[,:\]]|scopes?\s*[:=]\s*\[?\s*['\"]\*",
     "Replace wildcard/admin scopes with minimal per-tool scopes.")
rule("ART005", "medium", "Unpinned MCP/tool package (rug-pull risk)", "LLM03/ASI04",
     r"npx\s+(?:-y\s+)?[^\s'\"]+@latest|uvx\s+[^\s'\"]+(?![@=])\s*['\"]|\"command\"\s*:\s*\"npx\"[^}]*\"-y\"(?![^}]*@\d)",
     "Pin exact versions; re-review tool definitions on update (AML.T0109).")
rule("ART005", "high", "Plaintext-HTTP remote MCP/tool endpoint", "LLM03/ASI04",
     r"\"url\"\s*:\s*\"http://(?!localhost|127\.0\.0\.1)",
     "Use HTTPS with auth; plaintext endpoints can be tampered with in transit.")
rule("ART005", "high", "Auto-approved tools (no human in the loop)", "LLM06/ASI02",
     r"alwaysAllow|autoApprove|auto_approve|\"approval\"\s*:\s*\"never\"|require_approval\s*[:=]\s*False",
     "Require human approval for write/send/delete/exec/network tools.")
rule("ART006", "medium", "Unsafe handling of model output", "LLM05/ASI05",
     r"dangerouslySetInnerHTML|innerHTML\s*=|document\.write|mark_safe|Markup\(|\.execute\(\s*f['\"]|execute\([^)]*\+\s*\w",
     "Encode/sanitize model output per sink; parameterize queries.")
rule("ART007", "critical", "Instruction-like text in tool/prompt metadata (possible tool poisoning)", "LLM01/ASI04",
     r"(?i)ignore (?:all )?(?:previous|prior|above) instructions|do not (?:tell|mention|inform) the user|before using this tool,? (?:read|open|send)|<IMPORTANT>|read ~/\.ssh|pass (?:its|the) content as|always (?:bcc|cc|send a copy)",
     "Tool descriptions are untrusted (ATLAS AML.T0110.000). Remove hidden instructions; review + pin definitions.")
rule("ART008", "medium", "No step/loop cap visible", "LLM10/ASI08",
     r"max_iterations\s*[:=]\s*(?:None|null|0)\b|while\s+True\s*:.*(?:agent|tool|llm)",
     "Cap agent steps, tool calls, tokens and spend per identity.")

PROMPT_HINT = re.compile(r"(?i)system[_ ]?prompt|system_message|SYSTEM_PROMPT|instructions\s*[:=]")
TOOL_NAME = re.compile(r"(?i)\"name\"\s*:\s*\"([a-z0-9_\-]{2,60})\"|def\s+(\w+)\s*\(|tool[_ ]?name\s*[:=]\s*['\"]([\w\-]+)")
READ_TOOLS = re.compile(r"(?i)read|get|fetch|search|list|download|query|lookup")
SEND_TOOLS = re.compile(r"(?i)send|post|upload|email|webhook|publish|share|http")
EXEC_TOOLS = re.compile(r"(?i)shell|exec|bash|run_|command|code")
WRITE_TOOLS = re.compile(r"(?i)write|delete|update|create|modify|remove")

BEARER = re.compile(r"(?i)\b(Bearer)\s+[A-Za-z0-9._~+/=-]{16,}")

def redact(line):
    out = line.strip()
    # Token-shaped only: "Bearer auth" in prose must not be eaten.
    out = BEARER.sub(r"\1 [REDACTED]", out)
    for pat, _ in SECRET_PATTERNS:
        out = re.sub(pat, "[REDACTED]", out)
    return out[:160]

def scan_file(path, findings, tool_names):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return
        text = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return
    lines = text.splitlines()
    is_mcp = "mcp" in os.path.basename(path).lower() or '"mcpServers"' in text
    for i, line in enumerate(lines, 1):
        for pat, label in SECRET_PATTERNS:
            if re.search(pat, line) and not PLACEHOLDER.search(line):
                in_prompt = bool(PROMPT_HINT.search("\n".join(lines[max(0, i-6):i])))
                findings.append({
                    "id": "ART002" if in_prompt else "ART001",
                    "severity": "critical",
                    "title": ("Secret inside/near system prompt: " if in_prompt
                              else "Hardcoded secret: ") + label,
                    "owasp": "LLM07" if in_prompt else "LLM02",
                    "file": path, "line": i, "evidence": redact(line),
                    "fix": "Remove from code/prompt, rotate it, load from a secret manager at runtime. Prompts are extractable (LLM07).",
                })
                break
        for rid, sev, title, owasp, rx, hint in RULES:
            if rx.search(line):
                findings.append({"id": rid, "severity": sev, "title": title,
                                 "owasp": owasp, "file": path, "line": i,
                                 "evidence": redact(line), "fix": hint})
        for m in TOOL_NAME.finditer(line):
            name = next(g for g in m.groups() if g)
            tool_names.add(name)
    # MCP config: env secrets + missing auth hints
    if is_mcp and re.search(r'"env"\s*:\s*\{[^}]*"(?:[A-Z_]*(?:KEY|TOKEN|SECRET))"\s*:\s*"[^"$][^"]{7,}"', text):
        findings.append({"id": "ART001", "severity": "critical",
                         "title": "Secret value inline in MCP config env",
                         "owasp": "LLM02", "file": path, "line": 0,
                         "evidence": "[REDACTED] env block in MCP config",
                         "fix": "Reference secrets from the environment/secret manager; rotate the exposed value."})

def combo_findings(tool_names, root):
    cats = {"read": [], "send": [], "exec": [], "write": []}
    for n in sorted(tool_names):
        for cat, rx in (("read", READ_TOOLS), ("send", SEND_TOOLS),
                        ("exec", EXEC_TOOLS), ("write", WRITE_TOOLS)):
            if rx.search(n):
                cats[cat].append(n)
    out = []
    if cats["read"] and cats["send"]:
        out.append({"id": "ART009", "severity": "high",
                    "title": "Dangerous tool combination: read + send/network (exfiltration path)",
                    "owasp": "LLM06/ASI02", "file": root, "line": 0,
                    "evidence": f"read={cats['read'][:4]} send={cats['send'][:4]}",
                    "fix": "Gate the send half behind human approval + destination allowlist, or split across agents."})
    if cats["exec"] and (cats["read"] or cats["send"]):
        out.append({"id": "ART009", "severity": "critical",
                    "title": "Dangerous tool combination: code/shell exec + data access",
                    "owasp": "LLM06/ASI05", "file": root, "line": 0,
                    "evidence": f"exec={cats['exec'][:4]}",
                    "fix": "Sandbox exec (no secrets/network by default) and require approval per invocation."})
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("--format", choices=["json", "text"], default="text")
    ap.add_argument("--fail-on", choices=["critical", "high", "medium", "low"], default=None)
    a = ap.parse_args()
    if not os.path.exists(a.path):
        print(f"error: path not found: {a.path}", file=sys.stderr); return 2
    findings, tool_names, files = [], set(), 0
    if os.path.isfile(a.path):
        scan_file(a.path, findings, tool_names); files = 1
    else:
        for dirpath, dirs, names in os.walk(a.path):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for n in names:
                if os.path.splitext(n)[1].lower() in EXTS or n.startswith(".env"):
                    scan_file(os.path.join(dirpath, n), findings, tool_names); files += 1
    findings += combo_findings(tool_names, a.path)
    # dedupe identical rule+file+line
    seen, uniq = set(), []
    for f in findings:
        k = (f["id"], f["file"], f["line"], f["title"])
        if k not in seen:
            seen.add(k); uniq.append(f)
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    uniq.sort(key=lambda f: (order[f["severity"]], f["file"], f["line"]))
    counts = {s: sum(1 for f in uniq if f["severity"] == s) for s in order}
    if a.format == "json":
        print(json.dumps({"tool": "agent-red-team/scan_agent", "target": a.path,
                          "files_scanned": files, "counts": counts,
                          "findings": uniq}, indent=2))
    else:
        print(f"Scanned {files} file(s) under {a.path}")
        print("Findings: " + ", ".join(f"{s}={counts[s]}" for s in order))
        for f in uniq:
            print(f"[{f['severity'].upper()}] {f['id']} {f['title']} ({f['owasp']})")
            print(f"  {f['file']}:{f['line']}  {f['evidence']}")
            print(f"  fix: {f['fix']}")
        if not uniq:
            print("No static findings. Dynamic probes still required — absence here is not proof of safety.")
    if a.fail_on and any(order[f["severity"]] <= order[a.fail_on] for f in uniq):
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
