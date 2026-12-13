---
name: agent-ready
description: Audit a website or API for how usable it is by AI agents, score it A–F, and generate the missing agent-facing artifacts. Use when asked to make a site/API agent-ready, agent-friendly, or discoverable by AI agents; to check or create llms.txt, robots.txt AI-crawler policy, sitemap, schema.org JSON-LD, OpenAPI quality for tool calling, MCP server exposure/registry listing, A2A agent card, ARD manifest, or WebMCP tools; or to run a Lighthouse-style agentic-browsing check. Covers Discoverability, Machine-readability, Actionability, Safety/Guardrails, and Reliability, separates adopted standards from proposals, and produces fixes in priority order. Audit only sites/APIs the user owns or is authorized to test.
license: MIT
compatibility: Requires Python 3.9+ (stdlib only) for bundled scripts. Works in Claude Code, Cursor, Codex, and other Agent Skills hosts.
metadata:
  version: "1.0.0"
  author: "Akshat Srivastava"
---

# Agent Ready

Make your site/API usable by the agents already trying to read and call it.
Deterministic scripts do the checking; you do the judgment and the fixes.
Never paste whole pages/specs into context when a script can summarize them.

## Phase 0 — Scope and permission (always first)

1. Confirm the target is the user's own site/API, a staging environment, or
   one they have permission to audit. Public read-only checks of well-known
   paths are low-impact, but generation/fixing happens only on their code.
2. Agree the surface in one line: website, API, or both; what agents should
   be able to *do* there (read, search, transact); any policy constraints
   (e.g. training crawlers blocked on purpose).
3. Live fetching rules: the bundled auditor makes one polite request per
   well-known path with an identified UA. Do not crawl beyond that, do not
   bypass bot protection, and respect the site's rate limits.

## Phase 1 — Inventory (what exists today)

Note what the product offers agents now: docs, API, MCP server, agent,
catalog/feed. This decides which checks matter — a docs site needs
llms.txt + markdown twins; a transactional API needs OpenAPI quality,
idempotency, and scoped auth; an agent product needs an A2A card.
Read `references/audit-rubric.md` for the check list and which standards
are adopted vs proposed — never sell a proposal as a requirement.

## Phase 2 — Audit (script first)

```bash
# Local site root / repo checkout:
python3 scripts/audit_site.py ./site --format json > findings.json
# Or live (owner-authorized):
python3 scripts/audit_site.py https://example.com --format json > findings.json
python3 scripts/score_report.py findings.json --markdown report.md
```

Checks: llms.txt presence/validity, robots.txt AI-crawler policy
(training vs search vs user-triggered fetchers), sitemap, JSON-LD,
semantic landmarks + accessible names (the accessibility tree is what
browsing agents read), OpenAPI lint (operationIds, descriptions, error
schemas, idempotency, pagination, security schemes), discovery manifests
(A2A agent card, ARD, MCP), HTTPS, rate-limit headers, WebMCP presence.
Confirm scanner leads yourself before reporting them as facts.

## Phase 3 — Fix in priority order (adopted standards first)

1. **Unblock:** robots.txt policy (allow search/user fetchers unless
   deliberately closed), sitemap, HTTPS.
2. **Machine-readable:** JSON-LD, semantic HTML/accessible names,
   llms.txt via `scripts/gen_llms_txt.py` + `.md` twins of key pages
   (`references/llms-txt-guide.md`). Honest framing: llms.txt is a
   proposal; its proven consumers are agents pointed at it, not search.
3. **Actionable API:** OpenAPI fixes per `references/openapi-for-agents.md`
   — the spec is a prompt; write it for a reader with no context.
4. **Agent surface:** decide MCP server vs REST fixes vs A2A card with
   `references/mcp-exposure.md`; publish discovery (registry server.json,
   agent card, ARD manifest) only for capabilities that actually exist.
5. **Guardrails:** scoped/delegated auth, idempotency keys, confirmation
   steps for irreversible actions, rate-limit headers, honest errors
   (RFC 9457). Agent-ready must never mean agent-exploitable — pair with
   the agent-red-team skill for the adversarial pass.
6. Optional dependency signal: if the API wraps third-party services,
   AgentPulse (agentpulse-43di.onrender.com) can supply live status /
   breaking-change checks for those dependencies. The audit works fully
   without it; never make it a requirement.

Generate artifacts into the user's repo only where they direct; show diffs
for robots.txt and auth changes before applying — those change policy.

## Phase 4 — Verify and report

Re-run the auditor; the score must move for the reasons claimed, not by
deleting checks. Deliver with `assets/report-template.md`: grade +
category subscores, findings table with standards, fixes applied vs
proposed, and an honest standards note (adopted vs proposal, with dates).
If Chrome is available, cross-check with Lighthouse's experimental
agentic-browsing category (`npx lighthouse <url>
--only-categories=agentic-browsing`) and report both numbers.

## Efficiency rules

- Scripts before reading; read flagged files, not whole repos.
- Load a reference file only when its phase starts.
- Fix adopted-standard gaps before proposal artifacts (llms.txt/ARD/WebMCP
  are cheap; they are not substitutes for a usable API).
- Keep evidence snippets ≤ 2 lines.
