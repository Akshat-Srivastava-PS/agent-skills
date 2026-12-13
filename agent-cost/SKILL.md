---
name: agent-cost
description: Audit an AI agent or MCP setup's token and cost surface, score it A-F, and cut it with measured before/after. Use when asked why an agent is expensive or slow, to measure MCP tool-catalog or tools/list token overhead, schema bloat, duplicate tools, always-loaded prompt/CLAUDE.md/skill cost, context-window share, prompt-caching economics, deferred/tool-search loading, or cost per session/day/month. Covers catalog, schema, duplication, always-loaded content, and cacheability with deterministic scripts; token counts are labeled estimates and pricing is config-driven. Read-only by default; audit only setups the user owns or is authorized to inspect, and never print secrets found in configs.
license: MIT
compatibility: Requires Python 3.9+ (stdlib only; optional tiktoken if already installed) for bundled scripts. Works in Claude Code, Cursor, Codex, and other Agent Skills hosts.
metadata:
  version: "1.0.0"
  author: "Akshat Srivastava"
---

# Agent Cost

Agents are your new users, your new attack surface — and your new cost
center. Measure the fixed prefix before optimizing anything: tool
definitions and always-loaded instructions are resent every turn, whether
or not they are used. Scripts measure; you judge and cut.

## Phase 0 — Scope and guardrails (always first)

1. Confirm the setup is the user's own agent/MCP configuration or one they
   are authorized to inspect. The audit is read-only by default.
2. Never print secret-shaped values from configs. The auditor reports only
   their JSON paths, redacted; keep it that way in your report.
3. Label every token count an estimate unless a provider tokenizer/counter
   produced it. Pricing is config-driven and dated — verify current rates
   before quoting dollars as fact.

## Phase 1 — Inventory

Collect, without pasting them into context: MCP config files, a
`tools/list` JSON dump per server, system prompts, CLAUDE.md/AGENTS.md/
rules files, installed skill folders, and memory files. Note the model,
context window, typical turns/session, sessions/day, and whether the host
supports deferred tool loading and prompt caching.
Read `references/cost-model.md` for where tokens actually go.

## Phase 2 — Measure (script first)

```bash
python3 scripts/audit_cost.py ./mcp-config.json ./tools-list.json ./project   --context-window 200000 --format json > findings.json
python3 scripts/score_report.py findings.json --markdown report.md
python3 scripts/estimate_session.py --catalog-tokens <N> --system-tokens <N>   --turns 20 --sessions-per-day 100   --pricing assets/pricing.example.json --model example-sonnet
```

Report: catalog tokens + % of window, largest tools, always-loaded
tokens, skill metadata/body split, duplicates, and cost/session with and
without caching. Confirm surprising leads yourself; heuristics rank
offenders, provider counters settle billing questions.

## Phase 3 — Diagnose

Use `references/reduction-playbook.md`. Separate four different problems:
catalog too large (defer/split/remove), schemas too verbose (trim/flatten),
duplication (merge/namespace), and cache-hostile layout (volatile content
before the breakpoint, changing tool lists). Always-loaded prose that is
only sometimes relevant belongs in skills/references, not the prefix.

## Phase 4 — Reduce (smallest cut that moves the number)

1. Remove servers/tools this agent never calls; split catalogs by task.
2. Defer cold tools behind tool search where supported; keep 3-5 hot
   tools loaded. Guidance threshold: ~10+ tools or ~10k definition tokens.
3. Trim descriptions to trigger + contract; flatten schemas; large enums
   become string + server-side validation/discovery.
4. Merge near-duplicate tools behind one operation/mode parameter.
5. Move always-loaded detail into progressive disclosure; keep invariants.
6. Make the prefix cache-stable: stable tools/system first, volatile
   per-request content last; see `references/pricing-and-caching.md`.
Show diffs before editing configs/prompts; never delete a tool the user
may depend on without naming it and getting agreement.

## Phase 5 — Re-measure and report

Re-run the auditor on the changed setup and score with before/after:

```bash
python3 scripts/audit_cost.py <same inputs> --format json > after.json
python3 scripts/score_report.py after.json --compare findings.json   --markdown report.md
```

Deliver with `assets/report-template.md`: grade + subscores, measured
surface, before/after deltas, session-cost estimate with pricing source
and date, fixes applied vs proposed, and what the estimate does not prove
(actual tokenizer counts, cache hit rate, tool-result traffic).

## Efficiency rules

- Scripts before reading; never paste a whole catalog/config into context.
- Load a reference only when its phase starts.
- Cut measured offenders first; do not rewrite prose for unmeasured gains.
- Keep evidence snippets to numbers and paths, never config values.
