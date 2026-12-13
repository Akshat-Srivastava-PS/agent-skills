#!/usr/bin/env python3
"""Audit the token/cost surface of an agent or MCP setup (stdlib only).

Inputs may be MCP config JSON, a tools/list JSON dump, prompt/skill files,
or directories containing them. The audit is read-only and never prints
secret-shaped config values.

Token counts are estimates unless tiktoken is importable. The fallback is
content-aware (JSON ~2.6 chars/token, technical prose ~4.4, code ~3.4);
treat results as roughly +/-35% for JSON/code and +/-25% for prose, and
confirm billing-critical numbers with the provider's token counter.
"""
import argparse, hashlib, json, math, os, re, sys
from collections import Counter, defaultdict

try:
    import tiktoken  # optional; absence is normal
    _ENC = tiktoken.get_encoding("o200k_base")
except Exception:
    _ENC = None

TEXT_EXT = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".py", ".js",
            ".ts", ".tsx", ".jsx"}
ALWAYS = {"claude.md", "agents.md", "gemini.md", ".cursorrules",
          "muse-instructions.md"}
SECRET_RE = re.compile(r"(?i)(api[_-]?key|token|secret|password|authorization)")
TOKEN_SHAPE = re.compile(r"(sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|"
                         r"xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})")


def estimate(text, kind="prose"):
    if _ENC is not None:
        return len(_ENC.encode(text)), "tiktoken:o200k_base"
    divisor = {"json": 2.6, "code": 3.4, "prose": 4.4}[kind]
    return max(1, math.ceil(len(text) / divisor)), f"heuristic:{kind}/{divisor}"


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True)


def depth(obj, level=0):
    if isinstance(obj, dict):
        return max([level] + [depth(v, level + 1) for v in obj.values()])
    if isinstance(obj, list):
        return max([level] + [depth(v, level + 1) for v in obj])
    return level


def walk(obj):
    yield obj
    if isinstance(obj, dict):
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v)


def collect_tools(obj, source, out):
    if isinstance(obj, dict):
        tools = obj.get("tools")
        if isinstance(tools, list) and tools and all(
                isinstance(t, dict) and "name" in t for t in tools):
            for t in tools:
                out.append((t, source))
        result = obj.get("result")
        if isinstance(result, dict):
            collect_tools(result, source, out)
        for key, value in obj.items():
            if key not in ("tools", "result"):
                collect_tools(value, source, out)
    elif isinstance(obj, list):
        for value in obj:
            collect_tools(value, source, out)


def secret_paths(obj, path="$"):
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}"
            if isinstance(v, str) and v and (
                    SECRET_RE.search(str(k)) and len(v) >= 8
                    and not v.startswith(("${", "env:", "op://"))
                    or TOKEN_SHAPE.search(v)):
                hits.append(p)
            hits += secret_paths(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += secret_paths(v, f"{path}[{i}]")
    return hits


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def finding(fid, sev, cat, title, evidence, fix):
    return {"id": fid, "severity": sev, "category": cat, "title": title,
            "evidence": evidence, "fix": fix, "status": "open"}


def audit(paths, context_window):
    raw_tools, files, servers, secret_hits = [], [], [], []
    seen_files = set()

    def add_file(path):
        path = os.path.abspath(path)
        if path in seen_files or os.path.splitext(path)[1].lower() not in TEXT_EXT:
            return
        seen_files.add(path)
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            return
        name = os.path.basename(path).lower()
        kind = "json" if path.endswith(".json") else (
            "code" if os.path.splitext(path)[1] in
            {".py", ".js", ".ts", ".tsx", ".jsx"} else "prose")
        tokens, method = estimate(text, kind)
        role = "always-loaded" if name in ALWAYS else (
            "skill" if name == "skill.md" else "on-demand")
        entry = {"path": path, "bytes": len(text.encode()), "chars": len(text),
                 "estimated_tokens": tokens, "role": role, "method": method}
        if name == "skill.md":
            m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
            if m:
                entry["metadata_tokens"] = estimate(m.group(1))[0]
                entry["body_tokens"] = estimate(m.group(2))[0]
        files.append(entry)
        if path.endswith(".json"):
            try:
                data = json.loads(text)
            except Exception:
                return
            collect_tools(data, path, raw_tools)
            if isinstance(data, dict) and isinstance(data.get("mcpServers"), dict):
                servers.extend(sorted(data["mcpServers"]))
            secret_hits.extend(f"{path}:{p}" for p in secret_paths(data))

    for raw in paths:
        if os.path.isdir(raw):
            for root, dirs, names in os.walk(raw):
                dirs[:] = [d for d in dirs if d not in
                           {".git", "node_modules", "__pycache__", ".venv",
                            "evals", "fixtures"}]  # fixtures aren't loaded
                for name in sorted(names):
                    add_file(os.path.join(root, name))
        elif os.path.isfile(raw):
            add_file(raw)
        else:
            raise FileNotFoundError(raw)

    tools = []
    for tool, source in raw_tools:
        serialized = compact(tool)
        tokens, method = estimate(serialized, "json")
        schema = tool.get("inputSchema") or tool.get("input_schema") or {}
        props = schema.get("properties", {}) if isinstance(schema, dict) else {}
        enums = [len(n["enum"]) for n in walk(schema)
                 if isinstance(n, dict) and isinstance(n.get("enum"), list)]
        tools.append({
            "name": str(tool.get("name")), "source": source,
            "bytes": len(serialized.encode()), "chars": len(serialized),
            "estimated_tokens": tokens, "method": method,
            "description_chars": len(str(tool.get("description", ""))),
            "schema_depth": depth(schema), "property_count": len(props),
            "max_enum_values": max(enums or [0]),
            "defer_loading": bool(tool.get("defer_loading")),
            "_desc_words": words(str(tool.get("description", ""))),
            "_hash": hashlib.sha256(serialized.encode()).hexdigest()[:12],
        })
    tools.sort(key=lambda t: -t["estimated_tokens"])
    catalog = sum(t["estimated_tokens"] for t in tools)
    always = sum(f["estimated_tokens"] for f in files
                 if f["role"] == "always-loaded")
    skill_meta = sum(f.get("metadata_tokens", 0) for f in files)
    skill_body = sum(f.get("body_tokens", 0) for f in files)
    findings = []

    if catalog > 50000:
        findings.append(finding("AC001", "critical", "Catalog",
            "Tool catalog exceeds 50k estimated tokens",
            f"{len(tools)} tools, ~{catalog:,} tokens "
            f"({catalog/context_window:.1%} of a {context_window:,}-token window)",
            "Defer tools behind tool search, split catalogs by task, or "
            "remove servers this agent does not use every session."))
    elif catalog > 10000:
        findings.append(finding("AC001", "high", "Catalog",
            "Tool catalog exceeds 10k estimated tokens",
            f"{len(tools)} tools, ~{catalog:,} tokens "
            f"({catalog/context_window:.1%} of a {context_window:,}-token window)",
            "Anthropic's tool-search guidance starts paying off around "
            "10+ tools / 10k definition tokens: defer rarely used tools."))
    elif catalog > 5000:
        findings.append(finding("AC001", "medium", "Catalog",
            "Tool catalog is a material fixed prefix",
            f"{len(tools)} tools, ~{catalog:,} estimated tokens",
            "Trim the largest schemas/descriptions or defer cold tools."))
    if len(tools) > 50:
        findings.append(finding("AC010", "high", "Catalog",
            "More than 50 tools loaded at once",
            f"{len(tools)} tools; selection accuracy degrades beyond "
            "roughly 30-50 loaded tools (provider guidance)",
            "Use deferred/tool-search loading; keep 3-5 hot tools loaded."))
    elif len(tools) > 30:
        findings.append(finding("AC010", "medium", "Catalog",
            "More than 30 tools loaded at once",
            f"{len(tools)} tools",
            "Consider deferred loading before selection quality suffers."))
    if len(tools) >= 10 and not any(t["defer_loading"] for t in tools):
        findings.append(finding("AC013", "medium", "Cacheability",
            "No deferred tools in a 10+ tool catalog",
            f"{len(tools)} tools, none marked defer_loading",
            "Mark cold tools defer_loading where the host supports tool "
            "search; discovered tools expand inline and preserve cache."))
    for t in tools[:10]:
        if t["estimated_tokens"] > 2500:
            findings.append(finding("AC002", "high", "Schema",
                f"Oversized tool definition: {t['name']}",
                f"~{t['estimated_tokens']:,} tokens, {t['bytes']:,} bytes",
                "Flatten nested schema, cut repeated property prose, move "
                "examples/edge cases server-side or into references."))
        elif t["estimated_tokens"] > 1000:
            findings.append(finding("AC002", "medium", "Schema",
                f"Large tool definition: {t['name']}",
                f"~{t['estimated_tokens']:,} tokens, {t['bytes']:,} bytes",
                "Trim description/schema; validate flexible values server-side."))
        if t["description_chars"] > 1200:
            findings.append(finding("AC003", "medium", "Schema",
                f"Verbose tool description: {t['name']}",
                f"{t['description_chars']:,} description characters",
                "Keep trigger + contract in the description; move tutorials "
                "and examples to on-demand references."))
        if t["schema_depth"] >= 7 or t["property_count"] > 25:
            findings.append(finding("AC004", "medium", "Schema",
                f"Deep or wide input schema: {t['name']}",
                f"depth {t['schema_depth']}, {t['property_count']} top-level properties",
                "Flatten wrappers, split the operation, or accept an ID and "
                "resolve detail server-side."))
        if t["max_enum_values"] > 20:
            findings.append(finding("AC011", "low", "Schema",
                f"Large enum in tool schema: {t['name']}",
                f"{t['max_enum_values']} enum values serialized every request",
                "Use a string plus server-side validation/discovery when the "
                "value set is large or changes often."))

    names = Counter(t["name"] for t in tools)
    for name, count in sorted(names.items()):
        if count > 1:
            findings.append(finding("AC005", "high", "Duplication",
                f"Duplicate tool name: {name}",
                f"{count} definitions with the same name",
                "Keep one canonical tool; namespace genuinely distinct "
                "servers instead of loading duplicates."))
    pairs = []
    for i, a in enumerate(tools):
        for b in tools[i + 1:]:
            if a["name"] == b["name"] or not a["_desc_words"] or not b["_desc_words"]:
                continue
            j = len(a["_desc_words"] & b["_desc_words"]) / len(
                a["_desc_words"] | b["_desc_words"])
            if j >= 0.8:
                pairs.append((j, a["name"], b["name"]))
    for j, a, b in sorted(pairs, reverse=True)[:10]:
        findings.append(finding("AC006", "medium", "Duplication",
            f"Near-duplicate tools: {a} / {b}",
            f"description word-set Jaccard {j:.2f}",
            "Merge behind one operation/mode parameter or sharpen the "
            "boundary so the model is not paying twice for one capability."))
    fragments = Counter()
    for tool, _ in raw_tools:
        for node in walk(tool.get("inputSchema") or {}):
            if isinstance(node, dict) and len(node) >= 3:
                fragments[compact(node)] += 1
    repeated = [(c, len(s)) for s, c in fragments.items() if c >= 5 and len(s) > 300]
    if repeated:
        c, size = max(repeated)
        findings.append(finding("AC012", "low", "Duplication",
            "Repeated schema fragment serialized many times",
            f"one {size:,}-char fragment appears {c} times",
            "Simplify the shared shape; $ref does not help if the host "
            "expands it into every definition sent to the model."))

    if always > 15000:
        findings.append(finding("AC007", "high", "Always-loaded",
            "Always-loaded instructions exceed 15k estimated tokens",
            f"~{always:,} tokens across "
            f"{sum(f['role']=='always-loaded' for f in files)} file(s)",
            "Move task-specific detail into skills/references loaded on "
            "demand; keep only invariants in always-loaded files."))
    elif always > 5000:
        findings.append(finding("AC007", "medium", "Always-loaded",
            "Always-loaded instructions exceed 5k estimated tokens",
            f"~{always:,} estimated tokens",
            "Split by task and load detail progressively."))
    for f in files:
        if f["role"] == "skill" and f.get("metadata_tokens", 0) > 220:
            findings.append(finding("AC008", "low", "Always-loaded",
                "Skill discovery metadata is heavy",
                f"{f['path']}: ~{f['metadata_tokens']} metadata tokens "
                "(spec guidance is roughly 100/skill)",
                "Shorten the description to trigger conditions; detail "
                "belongs in the body/references."))
        if f["role"] == "skill" and f.get("body_tokens", 0) > 5000:
            findings.append(finding("AC008", "medium", "Always-loaded",
                "SKILL.md body exceeds recommended 5k tokens",
                f"{f['path']}: ~{f['body_tokens']:,} body tokens",
                "Move detail into references/ loaded per phase."))
    if secret_hits:
        findings.append(finding("AC009", "info", "Cacheability",
            "Secret-shaped config values present (redacted)",
            f"{len(secret_hits)} value(s) at: " + ", ".join(secret_hits[:5]),
            "Reference secrets from the environment/secret store; never "
            "paste config values into prompts, reports, or repos."))
    if not findings:
        findings.append(finding("AC000", "info", "Catalog",
            "No material cost findings",
            f"{len(tools)} tools, ~{catalog:,} catalog tokens; "
            f"~{always:,} always-loaded tokens",
            "Keep measuring after catalog or prompt changes; small "
            "additions compound across turns."))

    for t in tools:
        t.pop("_desc_words"); t.pop("_hash")
    return {
        "target": ", ".join(paths),
        "estimator": "tiktoken:o200k_base" if _ENC else
                     "content-aware heuristic (estimates, not billing counts)",
        "metrics": {
            "tool_count": len(tools), "catalog_estimated_tokens": catalog,
            "catalog_bytes": sum(t["bytes"] for t in tools),
            "context_window": context_window,
            "catalog_context_share": round(catalog / context_window, 4)
                                     if context_window else None,
            "always_loaded_estimated_tokens": always,
            "skill_metadata_estimated_tokens": skill_meta,
            "skill_body_estimated_tokens": skill_body,
            "mcp_servers_in_config": sorted(set(servers)),
            "largest_tools": tools[:15],
            "files": sorted(files, key=lambda f: -f["estimated_tokens"]),
        },
        "findings": findings,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--context-window", type=int, default=200000)
    ap.add_argument("--format", choices=("json", "text"), default="json")
    a = ap.parse_args()
    try:
        result = audit(a.paths, a.context_window)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if a.format == "json":
        print(json.dumps(result, indent=2))
    else:
        m = result["metrics"]
        print(f"Tools: {m['tool_count']}  Catalog: "
              f"~{m['catalog_estimated_tokens']:,} tokens "
              f"({m['catalog_context_share']:.1%} of window)")
        print(f"Always-loaded: ~{m['always_loaded_estimated_tokens']:,} tokens")
        for t in m["largest_tools"][:10]:
            print(f"  {t['name']}: ~{t['estimated_tokens']:,} tokens")
        for f in result["findings"]:
            print(f"[{f['severity']}] {f['id']} {f['title']} — {f['evidence']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
