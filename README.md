# agent-skills

Agent Skills for the agent era — by [Akshat Srivastava](https://github.com/Akshat-Srivastava-PS).

Three skills, one theme: **agents are your new users, your new attack surface — and your new cost center.**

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

## Install

Each skill follows the [Agent Skills spec](https://agentskills.io) and works across harnesses. Copy a skill folder into your project's skills directory:

- **Claude Code:** `.claude/skills/<skill-name>/`
- **Cursor:** `.agents/skills/<skill-name>/` (or `.cursor/skills/`)
- **Codex:** `.agents/skills/<skill-name>/`

Then ask your agent to use it — e.g. "red-team my agent integration", "audit my API for agent readiness", or "why is my agent so expensive?".

## Design principles

- **Executable over prose** — deterministic scripts do the checking; the model does the judging.
- **Progressive disclosure** — lean SKILL.md, references loaded per phase, token-efficient by design.
- **Evals included** — every skill ships fixtures proving it catches what it claims, including a clean case that must stay clean.
- **Honest limits** — a skill guides testing; passing probes is evidence, not a guarantee.

## License

MIT
