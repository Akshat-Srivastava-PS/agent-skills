# agent-cost

**Audit an AI agent / MCP setup's token & cost surface, score it A–F, and
cut it with measured before/after.**

Agents are your new users, your new attack surface — and your new cost
center. Tool definitions and always-loaded instructions are a fixed
prefix resent every turn: Anthropic's own docs put a typical five-server
MCP setup at ~55k definition tokens before any work happens, and tool
selection degrades beyond roughly 30–50 loaded tools. This skill measures
your actual surface — catalog size, largest tools, schema bloat,
duplicates, always-loaded prompt/skill cost, cacheability — then prices a
session with and without prompt caching and proves the cut by re-measuring.

An [Agent Skill](https://agentskills.io) (SKILL.md) for Claude Code,
Cursor, Codex, and other Agent Skills hosts. Companions:
[agent-ready](../agent-ready) opens your product to agents;
[agent-red-team](../agent-red-team) makes sure that doesn't get you owned;
agent-cost makes sure it doesn't get you billed.

## Install

```bash
# Claude Code (project or personal)
cp -r agent-cost .claude/skills/        # or ~/.claude/skills/
# Codex
cp -r agent-cost .agents/skills/        # or ~/.agents/skills/
# Cursor
cp -r agent-cost .agents/skills/        # or .cursor/skills/
```

Then ask: *"Why is my agent so expensive?"* or *"Audit my MCP setup's
token cost."*

## Use the scripts directly

```bash
python3 scripts/audit_cost.py ./mcp-config.json ./tools-list.json ./project   --context-window 200000 --format json > findings.json
python3 scripts/score_report.py findings.json --markdown report.md
python3 scripts/estimate_session.py --catalog-tokens 55000 --turns 20   --sessions-per-day 100 --pricing assets/pricing.example.json   --model example-sonnet
# After cutting:
python3 scripts/audit_cost.py <same inputs> --format json > after.json
python3 scripts/score_report.py after.json --compare findings.json   --markdown report.md
python3 evals/run_evals.py   # all cases must pass
```

Stdlib-only Python 3.9+ (uses tiktoken only if already installed).
Read-only; secret-shaped config values are reported by path, never printed.

## What it checks

Catalog (total tokens, % of window, tool count) · Schema (oversized
definitions, verbose descriptions, deep/wide schemas, giant enums) ·
Duplication (duplicate names, near-duplicate tools, repeated fragments) ·
Always-loaded (CLAUDE.md/AGENTS.md/rules, skill metadata vs body) ·
Cacheability (deferred loading, cache-stable prefix). Session estimator
models fixed-prefix resend + history growth, with/without prompt caching,
plus sensitivity by turns and cache hit rate.

## Honest limitations

- Token counts are **estimates** unless a provider tokenizer/counter
  produced them. The fallback estimator is content-aware (JSON denser
  than prose) but still roughly ±25–35%; hosts may also render tool
  definitions differently from raw `tools/list` JSON. Confirm
  billing-critical numbers with the provider's token counter and usage
  records.
- Pricing is config-driven and dated in `assets/pricing.example.json`.
  Rates change; verify current provider pricing before budgeting.
- The session model caches only the fixed prefix and bills history
  uncached — providers that cache growing history will do better, and
  real tool-result traffic can dwarf definition cost.
- Cutting definitions can hurt tool selection if descriptions lose their
  trigger/contract. Measure task success after cutting, not just tokens.

## Changelog

- **v1.0.0** (2026-12-12): initial release. Built after a deep dive of
  the top agent-skills repos found catalog token cost the #1 complaint
  against the #1 repo (REA) and token cost/slowness the live complaint
  against Superpowers — output compression exists (Caveman/Ponytail);
  catalog/context auditing did not.

## License

MIT. By Akshat Srivastava.
