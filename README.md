# agent-skills

Agent Skills for the agent era — by [Akshat Srivastava](https://github.com/Akshat-Srivastava-PS).

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Six skills, one theme: **agents are your new users, your new attack surface, your new cost center — and your 3 a.m. page.**

## Skills

### [agent-red-team](agent-red-team/)
*Red-team your own AI agent before attackers do.*

An authorization-first security testing workflow for AI agent integrations: threat-model your agent's tools, data and trust boundaries, run a static scan (secrets in prompts, poisoned tool descriptions, wildcard scopes, dangerous tool combos), fire dynamic probes (direct/indirect prompt injection, tool misuse, memory poisoning, MCP tool poisoning, canary leakage), and get a scored A–F report with per-finding fixes. Mapped to OWASP LLM Top 10 (2025), OWASP Agentic Top 10 (2026) and MITRE ATLAS. Ships with deterministic stdlib-only checker scripts and an 8-case eval suite.

### [agent-ready](agent-ready/)
*Make any website or API usable by AI agents.*

Audit a site/API for agent usability and score it A–F across Discoverability, Machine-readability, Actionability, Safety/Guardrails and Reliability — llms.txt, robots.txt AI-crawler policy, structured data, OpenAPI quality for agents, MCP/A2A manifests, rate-limit signals — then generate what's missing. Standards are honestly labeled adopted vs proposal vs emerging; no traffic promises. Ships with an auditor, an llms.txt generator, a scorer, and an 8-case eval suite.

### [agent-cost](agent-cost/)
*See what your agent actually spends.*

Audit an AI agent / MCP setup's token and cost surface — tool-catalog size, schema bloat, duplicate tools, always-loaded prompt/skill cost, cacheability — score it A–F, price a session with and without prompt caching, and cut it with measured before/after. Deterministic stdlib-only scripts, config-driven dated pricing, token counts honestly labeled as estimates, and a 7-case eval suite. Built because catalog token cost is the #1 complaint against the biggest skills repo on GitHub, and output compression doesn't touch it.

### [incident-commander](incident-commander/)
*L3 production incident triage: evidence first, ranked hypotheses, mitigation behind an approval gate.*

When production breaks: declare severity and impact, gather evidence in parallel (dependency status, recent changes, error digest, merged timeline), rank root-cause hypotheses with evidence for/against and a discriminating test each, propose mitigations with blast radius and reversibility, and write the postmortem-ready report while it happens. Deterministic stdlib-only scripts (timeline merger, error-signature digest, hypothesis scorer, dependency-status checker), secrets redacted everywhere, mitigation never executed without an explicit human yes, and a 5-case eval suite. Ops/SRE was absent from every top-10 skills repo; this is the playbook from leading L3 production support for a major e-commerce client.

### [frontend-proof](frontend-proof/)
*Deterministic proof gates before an agent claims a UI change is done.*

Baseline first, then four measured gates — Core Web Vitals budgets (LCP/INP/CLS), static WCAG accessibility checks, bundle size raw+gzip with before/after diff, pixel-level visual regression — combined into a graded A–F proof report with deltas. Unmeasured gates earn zero, so skipping a gate can never earn an A; lab vs field, static-subset, and visual-intent limits stated in every report. Deterministic stdlib-only scripts (including a pure-Python PNG decoder), CI exit codes, and a 13-check eval suite. Design skills do aesthetics; this does proof.

### [grill-my-agent](grill-my-agent/)
*A relentless interview that stress-tests your agent's design before it ships.*

One question at a time, each with a recommended answer, across eight branches — purpose and autonomy, tools and permissions, data and memory, inputs and injection, outputs and actions, failure and escalation, cost and limits, observability. Quick (10 questions), full (32), or targeted (one branch) modes; state lives in your repo and resumes across sessions; skipped questions become open risks, never silent drops. Output is a graded trust-boundary spec that agent-red-team can test against, agent-ready can measure, and agent-cost can price. Deterministic stdlib-only state/spec-checker scripts and a 14-check eval suite.

## Install

Each skill follows the [Agent Skills spec](https://agentskills.io) and works across harnesses.

**Any harness (skills.sh CLI):**

```bash
npx skills add Akshat-Srivastava-PS/agent-skills
```

Add `-g` for a global install, or `--skill agent-red-team` for a single skill. The CLI detects your installed agents (Claude Code, Cursor, Codex, OpenCode, and more).

**Claude Code plugin marketplace:**

```
/plugin marketplace add Akshat-Srivastava-PS/agent-skills
/plugin install akshat-agent-skills@akshat-skills
```

**Manual copy:** copy a skill folder into your project's skills directory:

- **Claude Code:** `.claude/skills/<skill-name>/`
- **Cursor:** `.agents/skills/<skill-name>/` (or `.cursor/skills/`)
- **Codex:** `.agents/skills/<skill-name>/`

Then ask your agent to use it — e.g. "red-team my agent integration", "audit my API for agent readiness", "why is my agent so expensive?", or "checkout is throwing 5xx, triage it", "prove this UI change", or "grill my agent".

## Design principles

- **Executable over prose** — deterministic scripts do the checking; the model does the judging.
- **Progressive disclosure** — lean SKILL.md, references loaded per phase, token-efficient by design.
- **Evals included** — every skill ships fixtures proving it catches what it claims, including a clean case that must stay clean.
- **Honest limits** — a skill guides testing; passing probes is evidence, not a guarantee.

## License

MIT
