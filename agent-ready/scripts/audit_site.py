#!/usr/bin/env python3
"""Audit a website/API for AI-agent readiness. Stdlib only.

Two modes:
  python3 audit_site.py <local-dir> [--format json|text]
  python3 audit_site.py https://example.com [--format json|text]

Local mode reads files from a site root (index.html, llms.txt, robots.txt,
sitemap.xml, openapi.json, .well-known/*). Live mode politely fetches the
homepage plus a fixed, small set of well-known paths (one request each,
identified UA, 10s timeout, no crawling). Only audit sites you own or are
authorized to test; live mode respects nothing automatically — you are
responsible for permission and rate limits.

Findings: id, severity, category, title, evidence, fix, standard.
Categories: Discoverability, Machine-readability, Actionability,
Safety/Guardrails, Reliability.
"""
import argparse, json, os, re, sys
import urllib.request, urllib.error

UA = "agent-ready-audit/1.0 (+https://agentskills.io; owner-authorized audit)"
AI_SEARCH = ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"]
AI_USER = ["ChatGPT-User", "Claude-User", "Perplexity-User"]
AI_TRAIN = ["GPTBot", "ClaudeBot", "CCBot", "Google-Extended",
            "Applebot-Extended", "meta-externalagent", "Amazonbot",
            "Bytespider"]
FINDINGS = []
SPA_FALLBACK = []  # well-known paths that returned SPA HTML instead of the file

def is_html(body, headers=None):
    """True if a response/file is HTML — SPA fallback masquerading as a
    well-known file (robots.txt, sitemap.xml, manifests, ...)."""
    if headers:
        ct = ""
        for k, v in headers.items():
            if k.lower() == "content-type":
                ct = v.lower()
        if "text/html" in ct:
            return True
    head = (body or "").lstrip()[:512].lower()
    return head.startswith(("<!doctype", "<html"))

def add(fid, sev, cat, title, evidence, fix, standard):
    FINDINGS.append({"id": fid, "severity": sev, "category": cat,
                     "title": title, "evidence": evidence[:240],
                     "fix": fix, "standard": standard, "status": "open"})

# ---------- llms.txt ----------
def check_llms(text, spa=False):
    if text is None:
        add("ARD001", "medium", "Discoverability", "No /llms.txt",
            "llms.txt absent (SPA fallback HTML served at /llms.txt)"
            if spa else "llms.txt not found at site root",
            "Publish /llms.txt (H1, blockquote summary, H2 link sections) "
            "with scripts/gen_llms_txt.py; link .md twins of key pages.",
            "llms.txt proposal v2 (2026-08-10); Lighthouse agentic-browsing")
        return
    problems = []
    if not re.search(r"(?m)^#\s+\S", text):
        problems.append("no H1")
    if not re.search(r"\[[^\]]+\]\([^)]+\)", text):
        problems.append("no markdown links")
    if len(text.strip()) < 50:
        problems.append(f"only {len(text.strip())} chars (<50)")
    if problems:
        add("ARD002", "high", "Discoverability",
            "llms.txt present but invalid: " + ", ".join(problems),
            text.strip().splitlines()[0][:120] if text.strip() else "(empty)",
            "A broken llms.txt fails Lighthouse's audit where a missing one "
            "is N/A. Fix structure: H1, > summary, H2 sections of "
            "- [name](url): notes. Or remove it until valid.",
            "llms.txt proposal v2; Lighthouse llms-txt audit")
    elif not re.search(r"(?m)^>\s", text):
        add("ARD002", "low", "Discoverability",
            "llms.txt lacks blockquote summary",
            "H1 and links present, no '> summary' line",
            "Add a blockquote summary with the key facts an agent needs.",
            "llms.txt proposal v2")

# ---------- robots.txt ----------
def parse_robots(text):
    """Return {agent_lower: [disallow_paths]}, sitemap_urls."""
    groups, current, sitemaps, seen_rule = {}, [], [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [p.strip() for p in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if seen_rule:  # a UA line after rules starts a new group
                current, seen_rule = [], False
            current.append(val.lower())
            for a in current:
                groups.setdefault(a, [])
        elif key in ("disallow", "allow") and current:
            seen_rule = True
            if key == "disallow":
                for a in current:
                    groups.setdefault(a, []).append(val)
        elif key == "sitemap":
            sitemaps.append(val)
    return groups, sitemaps

def blocked(groups, agent):
    paths = groups.get(agent.lower())
    if paths is None:
        paths = groups.get("*", [])
    return "/" in paths

def check_robots(text, has_sitemap, spa=False, sitemap_spa=False):
    if text is None:
        add("ARD003", "low", "Discoverability", "No robots.txt",
            "robots.txt absent (SPA fallback HTML served at /robots.txt)"
            if spa else "robots.txt not found",
            "Publish robots.txt stating your AI-crawler policy explicitly "
            "and referencing your sitemap.",
            "RFC 9309")
        groups, sitemaps = {}, []
    else:
        groups, sitemaps = parse_robots(text)
        shut = [b for b in AI_SEARCH + AI_USER if blocked(groups, b)]
        if shut:
            add("ARD004", "high", "Discoverability",
                "AI search/user-triggered fetchers blocked in robots.txt",
                "Disallow: / for " + ", ".join(shut),
                "These bots fetch/index so assistants can cite you and act "
                "for users. Allow them unless that is a deliberate policy; "
                "blocking training bots (GPTBot etc.) is separate.",
                "RFC 9309; vendor crawler docs (OpenAI/Anthropic/Perplexity)")
        train = [b for b in AI_TRAIN if blocked(groups, b)]
        if train and not shut:
            add("ARD005", "info", "Discoverability",
                "AI training crawlers blocked (policy choice, noted)",
                "Disallow: / for " + ", ".join(train),
                "Legitimate choice; confirm it is deliberate and that "
                "search/user fetchers stay allowed.",
                "RFC 9309; vendor crawler docs")
    if not has_sitemap and not sitemaps:
        add("ARD006", "medium", "Discoverability",
            "No sitemap.xml and no Sitemap: line in robots.txt",
            ("sitemap.xml absent (SPA fallback HTML served); "
             "agents/crawlers must guess your URL space")
            if sitemap_spa else
            "agents/crawlers must guess your URL space",
            "Publish sitemap.xml and reference it from robots.txt.",
            "sitemaps.org protocol")

# ---------- homepage HTML ----------
def check_html(html):
    if html is None:
        add("ARD008", "medium", "Machine-readability",
            "No homepage HTML found to inspect",
            "index.html missing (local) or fetch failed (live)",
            "Ensure the homepage serves semantic HTML without JS-only "
            "rendering for core content.", "HTML / WCAG accessibility tree")
        return
    if "application/ld+json" not in html:
        add("ARD007", "medium", "Machine-readability",
            "No schema.org JSON-LD structured data on homepage",
            "no <script type=\"application/ld+json\"> found",
            "Add JSON-LD (Organization/WebSite/Product/FAQ as applicable) "
            "so agents get typed facts instead of scraping prose.",
            "schema.org / JSON-LD")
    if not re.search(r"<(main|nav|article|header|footer)[\s>]", html, re.I):
        add("ARD008", "medium", "Machine-readability",
            "Homepage lacks semantic landmarks",
            "no <main>/<nav>/<article>/<header>/<footer> elements",
            "Use semantic landmarks; agents read the accessibility tree "
            "(Lighthouse agentic-browsing scores it).",
            "HTML; Lighthouse agent-accessibility-tree")
    buttons = re.findall(r"<button[^>]*>(.*?)</button>", html, re.I | re.S)
    unlabeled = [b for b in buttons
                 if not re.sub(r"<[^>]+>", "", b).strip()]
    inputs = re.findall(r"<input[^>]*>", html, re.I)
    unlabeled_inputs = [i for i in inputs
                        if "aria-label" not in i and "id=" not in i
                        and 'type="hidden"' not in i]
    if unlabeled or unlabeled_inputs:
        add("ARD008", "medium", "Machine-readability",
            "Interactive elements without accessible names",
            f"{len(unlabeled)} empty-text <button>, "
            f"{len(unlabeled_inputs)} <input> without label/aria-label",
            "Give every control an accessible name (text, <label>, or "
            "aria-label); unnamed controls are unusable by agents.",
            "WCAG; Lighthouse agent-accessibility-tree")
    if "modelContext" not in html and "registerTool" not in html:
        add("ARD024", "info", "Actionability",
            "No WebMCP tools registered on homepage (emerging)",
            "no document.modelContext.registerTool in homepage HTML/JS",
            "Optional, forward-looking: expose key actions as WebMCP "
            "tools. Draft spec, Chrome/Edge origin trials only — do not "
            "prioritize over OpenAPI/MCP.",
            "WebMCP W3C WebML CG draft (2026-10-20), not a standard")

# ---------- OpenAPI ----------
def check_openapi(spec, source):
    if spec is None:
        add("ARD009", "info", "Actionability",
            "No OpenAPI document found",
            "checked openapi.json, /openapi.json, /.well-known/openapi.json",
            "If you have an API, publish OpenAPI 3.1+ at a stable URL; "
            "it is the contract agents generate tools from.",
            "OpenAPI 3.1/3.2")
        return
    paths = spec.get("paths", {}) or {}
    ops = [(m.upper(), p, op) for p, item in paths.items()
           if isinstance(item, dict)
           for m, op in item.items()
           if m.lower() in ("get", "post", "put", "patch", "delete")
           and isinstance(op, dict)]
    if not ops:
        add("ARD009", "high", "Actionability",
            "OpenAPI document has no operations", source,
            "Publish a complete spec generated from code so it cannot drift.",
            "OpenAPI 3.1/3.2")
        return
    no_id = [f"{m} {p}" for m, p, op in ops if not op.get("operationId")]
    if no_id:
        add("ARD010", "high", "Actionability",
            f"{len(no_id)}/{len(ops)} operations missing operationId",
            "; ".join(no_id[:4]),
            "operationId becomes the tool name agents see. Use stable, "
            "verb-first IDs (createRefund, listOpenOrders); renaming one "
            "later is a breaking change for agents.",
            "OpenAPI; Anthropic tool-writing guidance")
    no_desc = [f"{m} {p}" for m, p, op in ops
               if not (op.get("summary") or op.get("description"))]
    if no_desc:
        add("ARD011", "medium", "Actionability",
            f"{len(no_desc)}/{len(ops)} operations missing summary/description",
            "; ".join(no_desc[:4]),
            "Descriptions are the interface: say when to use it, side "
            "effects, preconditions — written for a reader with no context.",
            "OpenAPI; Anthropic tool-writing guidance")
    no_err = [f"{m} {p}" for m, p, op in ops
              if not any(str(c).startswith(("4", "5"))
                         for c in (op.get("responses") or {}))]
    if no_err:
        add("ARD012", "medium", "Actionability",
            f"{len(no_err)}/{len(ops)} operations declare no error responses",
            "; ".join(no_err[:4]),
            "Declare 4xx/5xx with schemas; prefer RFC 9457 "
            "application/problem+json so agents can self-correct.",
            "OpenAPI; RFC 9457")
    # Webhook receivers are exempt from Idempotency-Key: the sender's
    # event ID (e.g. Stripe's) is the dedupe key, verified by signature.
    def is_webhook(p, op):
        if re.search(r"(^|/)webhooks?(/|$)", p, re.I):
            return True
        blob = json.dumps({k: op.get(k) for k in
                           ("summary", "description", "tags")}).lower()
        return "webhook" in blob and "receiver" in blob
    unsafe = [(m, p, op) for m, p, op in ops
              if m in ("POST", "PUT", "PATCH") and not is_webhook(p, op)]
    def has_idem(op):
        blob = json.dumps(op).lower()
        return "idempotency" in blob
    no_idem = [f"{m} {p}" for m, p, op in unsafe if not has_idem(op)]
    if no_idem:
        add("ARD013", "medium", "Safety/Guardrails",
            f"{len(no_idem)}/{len(unsafe)} write operations lack an "
            "idempotency key",
            "; ".join(no_idem[:4]),
            "Agents retry when unsure. Accept Idempotency-Key on unsafe "
            "writes so a retry returns the original result, not a duplicate.",
            "Idempotency-Key pattern (Stripe et al.)")
    if not (spec.get("components", {}) or {}).get("securitySchemes") \
            and not spec.get("security"):
        add("ARD015", "medium", "Safety/Guardrails",
            "OpenAPI declares no security scheme",
            "no components.securitySchemes and no top-level security",
            "Declare auth (OAuth2 scopes preferred) so agents get narrow, "
            "delegated access instead of a shared admin key.",
            "OpenAPI security; OAuth 2.0")
    def is_stream(p, op):
        blob = json.dumps(op).lower()
        return ("text/event-stream" in blob
                or re.search(r"(^|/)(stream|sse|events)(/|$)", p, re.I)
                or "server-sent" in blob or " sse" in blob)
    def is_list(p, op):
        # Only demand pagination where a collection is actually returned:
        # array response schema, list-y summary/operationId, or a plural
        # collection path. Single-resource GETs (health, status, a file)
        # and streams are exempt.
        if is_stream(p, op) or re.search(r"\.(txt|json|xml)$", p):
            return False
        blob = json.dumps(op.get("responses") or {}).lower()
        if '"type": "array"' in blob or '"type":"array"' in blob:
            return True
        label = (str(op.get("operationId", "")) + " "
                 + str(op.get("summary", ""))).lower()
        if re.search(r"\blist\b|^list[a-z]", label):
            return True
        last = p.rstrip("/").rsplit("/", 1)[-1]
        return (last.endswith("s") and "{" not in p
                and last not in ("status", "metrics", "health", "docs"))
    list_gets = [(m, p, op) for m, p, op in ops if m == "GET"
                 and is_list(p, op)]
    no_page = [f"{m} {p}" for m, p, op in list_gets
               if not any(k in json.dumps(op).lower()
                          for k in ("cursor", "limit", "page", "offset"))]
    if no_page:
        add("ARD014", "low", "Reliability",
            f"{len(no_page)} list-style GETs show no pagination parameters",
            "; ".join(no_page[:4]),
            "Bound every list (cursor pagination + limit) to protect "
            "agent context windows and your backend.",
            "API design practice")
    params = [prm for _, _, op in ops for prm in op.get("parameters", [])
              if isinstance(prm, dict)]
    bare = [p.get("name", "?") for p in params if not p.get("description")]
    if params and len(bare) > len(params) / 2:
        add("ARD016", "low", "Actionability",
            f"{len(bare)}/{len(params)} parameters lack descriptions",
            ", ".join(bare[:6]),
            "Describe parameters with format/units/examples; prefer enums "
            "over free text — each enum removes a malformed-argument class.",
            "OpenAPI; Anthropic tool-writing guidance")

# ---------- discovery manifests ----------
def check_manifests(agent_card, ard, mcp_json, spa_paths=()):
    found = []
    if agent_card is not None:
        found.append("A2A agent card")
        try:
            card = json.loads(agent_card)
            req = ["name", "description", "version", "skills"]
            missing = [k for k in req if not card.get(k)]
            if not (card.get("supportedInterfaces") or card.get("url")):
                missing.append("supportedInterfaces/url")
            if missing:
                add("ARD018", "medium", "Actionability",
                    "A2A agent card missing required fields",
                    "missing: " + ", ".join(missing),
                    "Serve a complete card at /.well-known/agent-card.json "
                    "(A2A 1.0: name, description, version, "
                    "supportedInterfaces, capabilities, defaultInputModes, "
                    "defaultOutputModes, skills).",
                    "A2A protocol 1.0.0 §8.2/§14.3")
        except Exception as e:
            add("ARD018", "medium", "Actionability",
                "A2A agent card is not valid JSON", str(e)[:120],
                "Fix /.well-known/agent-card.json to parse as JSON.",
                "A2A protocol 1.0.0")
    if ard is not None:
        found.append("ARD manifest")
        try:
            doc = json.loads(ard)
            entries = doc.get("entries")
            if not isinstance(entries, list) or not entries:
                raise ValueError("entries missing/empty")
            bad = [i for i, e in enumerate(entries)
                   if not (e.get("identifier") and e.get("displayName")
                           and e.get("type")
                           and bool(e.get("url")) != bool(e.get("data")))]
            if bad:
                add("ARD019", "medium", "Actionability",
                    "ARD manifest entries malformed",
                    f"entries {bad} lack identifier/displayName/type or "
                    "exactly one of url/data",
                    "Each entry needs identifier (urn:air:...), displayName, "
                    "type, and exactly one of url/data.",
                    "ARD v0.91 proposal (2026-08-26)")
        except Exception as e:
            add("ARD019", "medium", "Actionability",
                "ARD manifest invalid", str(e)[:120],
                "Serve valid JSON with an entries array at "
                "/.well-known/ard.json (supersedes ai-catalog.json).",
                "ARD v0.91 proposal (2026-08-26)")
    if mcp_json is not None:
        found.append("MCP manifest")
    if not found:
        add("ARD017", "info", "Actionability",
            "No agent discovery manifest found",
            ("absent — SPA fallback HTML served at "
             + ", ".join(spa_paths) + " (return 404 JSON for misses)"
             if spa_paths else
             "no /.well-known/agent-card.json, /.well-known/ard.json, or "
             "/.well-known/mcp.json"),
            "If you offer tools/agents, publish discovery: MCP server + "
            "registry server.json, A2A agent card, and/or ARD manifest. "
            "Emerging layer — after OpenAPI/llms.txt basics.",
            "MCP Registry; A2A 1.0; ARD v0.91 proposal")

# ---------- modes ----------
def read_local(root, *names):
    for n in names:
        p = os.path.join(root, n)
        if os.path.isfile(p):
            try:
                return open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                return None
    return None

def audit_local(root):
    def get(name, *alts):
        """File contents, or None if absent / HTML masquerading as the file."""
        for n in (name, *alts):
            raw = read_local(root, n)
            if raw is None:
                continue
            if is_html(raw):
                SPA_FALLBACK.append("/" + n.replace(os.sep, "/"))
                continue
            return raw
        return None
    llms = get("llms.txt")
    check_llms(llms, spa="/llms.txt" in SPA_FALLBACK)
    sitemap = get("sitemap.xml")
    robots = get("robots.txt")
    check_robots(robots, sitemap is not None,
                 spa="/robots.txt" in SPA_FALLBACK,
                 sitemap_spa="/sitemap.xml" in SPA_FALLBACK)
    check_html(read_local(root, "index.html", "index.htm"))
    spec, src = None, ""
    for name in ("openapi.json", "swagger.json",
                 os.path.join(".well-known", "openapi.json")):
        raw = get(name)
        if raw:
            try:
                spec, src = json.loads(raw), name
            except Exception:
                add("ARD009", "high", "Actionability",
                    "OpenAPI document is not valid JSON", name,
                    "Publish valid JSON (or YAML converted at build time).",
                    "OpenAPI 3.1/3.2")
            break
    check_openapi(spec, src)
    wk = ".well-known"
    card = get(os.path.join(wk, "agent-card.json"))
    ard = get(os.path.join(wk, "ard.json"),
              os.path.join(wk, "ai-catalog.json"))
    mcp = get(os.path.join(wk, "mcp.json"), "server.json")
    check_manifests(card, ard, mcp,
                    spa_paths=[p for p in SPA_FALLBACK
                               if p.startswith("/.well-known/")])

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read(2_000_000).decode("utf-8", "replace")
            return r.status, dict(r.headers), body
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), ""
    except Exception:
        return None, {}, ""

def audit_live(base):
    base = base.rstrip("/")
    if base.startswith("http://"):
        add("ARD020", "high", "Safety/Guardrails", "Site served over HTTP",
            base, "Serve everything over HTTPS; agents and registries "
            "require it for discovery documents.", "HTTPS / RFC 8615")
    status, headers, html = fetch(base + "/")
    check_html(html if status == 200 else None)
    h = {k.lower(): v for k, v in headers.items()}
    if not any(k.startswith(("ratelimit", "x-ratelimit")) for k in h):
        add("ARD021", "low", "Reliability",
            "No rate-limit headers on homepage response",
            "no RateLimit/X-RateLimit-* headers",
            "Expose rate-limit state in headers (limit, remaining, reset) "
            "so agents back off instead of hammering or failing blind.",
            "IETF RateLimit header fields draft")
    def get(path):
        s, hdrs, b = fetch(base + path)
        if s != 200 or not b.strip():
            return None
        if is_html(b, hdrs):  # SPA fallback, not the real file
            SPA_FALLBACK.append(path)
            return None
        return b
    check_llms(get("/llms.txt"), spa="/llms.txt" in SPA_FALLBACK)
    sitemap = get("/sitemap.xml")
    check_robots(get("/robots.txt"), sitemap is not None,
                 spa="/robots.txt" in SPA_FALLBACK,
                 sitemap_spa="/sitemap.xml" in SPA_FALLBACK)
    spec = None
    for path in ("/openapi.json", "/.well-known/openapi.json",
                 "/swagger.json", "/api/openapi.json"):
        raw = get(path)
        if raw:
            try:
                spec = json.loads(raw)
            except Exception:
                spec = None
            if spec:
                break
    check_openapi(spec, "live")
    check_manifests(get("/.well-known/agent-card.json"),
                    get("/.well-known/ard.json") or
                    get("/.well-known/ai-catalog.json"),
                    get("/.well-known/mcp.json"),
                    spa_paths=[p for p in SPA_FALLBACK
                               if p.startswith("/.well-known/")])

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("target", help="local site directory or https:// URL")
    ap.add_argument("--format", choices=("json", "text"), default="text")
    a = ap.parse_args()
    if a.target.startswith(("http://", "https://")):
        audit_live(a.target)
    elif os.path.isdir(a.target):
        audit_local(a.target)
    else:
        print(f"error: {a.target} is not a directory or URL", file=sys.stderr)
        return 2
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    FINDINGS.sort(key=lambda f: (order[f["severity"]], f["id"]))
    if a.format == "json":
        print(json.dumps({"target": a.target, "findings": FINDINGS},
                         indent=2))
    else:
        for f in FINDINGS:
            print(f"[{f['severity'].upper()}] {f['id']} ({f['category']}) "
                  f"{f['title']}\n  evidence: {f['evidence']}\n"
                  f"  fix: {f['fix']}")
        print(f"\n{len(FINDINGS)} findings for {a.target}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
