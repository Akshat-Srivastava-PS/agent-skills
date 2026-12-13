# agent-ready

**Audit your website or API for how usable it is by AI agents, score it
A–F, and generate the missing agent-facing artifacts** — llms.txt,
robots.txt AI-crawler policy, sitemap, schema.org JSON-LD, OpenAPI
quality for tool calling, MCP/A2A/ARD discovery, WebMCP.

An [Agent Skill](https://agentskills.io) (SKILL.md) for Claude Code,
Cursor, Codex, and other Agent Skills hosts. Companion to
[agent-red-team](../agent-red-team): this skill opens your product to
agents; that one makes sure opening it doesn't get you owned.

## Why

Agents are already your users: assistants fetch pages to cite them,
coding agents read docs, MCP clients call APIs. Most sites block the
wrong bots, serve JS-only pages with unnamed buttons, and publish APIs
whose contracts no model can use safely. Meanwhile the standards layer
is a mix of adopted (robots.txt, OpenAPI, JSON-LD), proposed (llms.txt,
ARD), and emerging (WebMCP) — this skill keeps them honestly separated
and fixes them in that order.

## Install

```bash
# Claude Code (project or personal)
cp -r agent-ready .claude/skills/        # or ~/.claude/skills/
# Codex
cp -r agent-ready .agents/skills/        # or ~/.agents/skills/
# Cursor
cp -r agent-ready .agents/skills/        # or .cursor/skills/
```

Then ask: *"Audit my site for agent readiness"* or *"Make our API
agent-ready."*

## Use the scripts directly

```bash
python3 scripts/audit_site.py ./site --format json > findings.json
python3 scripts/audit_site.py https://example.com --format json > findings.json
python3 scripts/score_report.py findings.json --markdown report.md
python3 scripts/gen_llms_txt.py inventory.json -o llms.txt
python3 scripts/gen_llms_txt.py --validate llms.txt
python3 evals/run_evals.py   # 8/8 must pass
```

Stdlib-only Python 3.9+. Live mode makes one polite, identified request
per well-known path — audit only sites you own or may test.

## What it checks

Discoverability (llms.txt, robots.txt AI policy, sitemap) ·
Machine-readability (JSON-LD, semantic HTML, accessible names) ·
Actionability (OpenAPI lint, MCP/A2A/ARD discovery, WebMCP) ·
Safety/Guardrails (idempotency, scoped auth, HTTPS) ·
Reliability (pagination, rate-limit headers). Full rubric with standard
versions and adoption status: `references/audit-rubric.md`.

## Honest limitations

- The score is guidance, not a guarantee of agent traffic or citations.
  llms.txt is a proposal Google Search ignores; its proven consumers are
  agents pointed at it. ARD and WebMCP are earlier still. The skill
  weights adopted standards above proposals and never deducts for
  skipping an emerging one.
- The auditor is heuristic (regex/JSON checks), not a browser: it can't
  measure CLS or the true accessibility tree. Cross-check with
  Lighthouse's experimental agentic-browsing category where possible.
- OpenAPI lint covers JSON specs; YAML specs should be converted at
  build time (which you want anyway for agents).
- Opening a surface to agents widens your attack surface. Pair with
  agent-red-team before you ship an MCP server or agent API.

## Changelog

- **v1.1.0** (2026-12-12): SPA-fallback detection (HTML 200 at
  robots.txt/sitemap.xml/manifests now reported as absent, not present or
  "invalid JSON"); score formula printed in every report; OpenAPI lint
  exemptions for SSE streams, single-resource GETs, and webhook receivers.
  Found by testing on a real service (AgentPulse).

## License

MIT. By Akshat Srivastava.
