# agent-red-team

**Red-team your own AI agent before attackers do.** An
[Agent Skill](https://agentskills.io/specification) (SKILL.md) for Claude
Code, Cursor, Codex, and other Agent Skills hosts that turns your coding
agent into a disciplined security tester for the AI agents *you* build:
prompt injection, tool-call authorization, data leakage, MCP tool
poisoning, memory poisoning, and unsafe output handling — ending in a
scored A–F report with fixes, mapped to OWASP LLM Top 10 2025, OWASP
Agentic Top 10 2026 (ASI01–ASI10), and MITRE ATLAS.

## Why this exists

Agents fail differently from normal software: text they merely *read* can
become instructions they *obey*, and the blast radius is whatever their
tools can reach. OWASP ranks Agent Goal Hijack (ASI01) and Tool Misuse
(ASI02) as the top agentic risks, and MITRE ATLAS now tracks tool poisoning
(AML.T0110) as a named technique. This skill packages the test discipline —
authorization gate first, canaries instead of real secrets, deterministic
scanners instead of vibes — so a developer can run it in an afternoon.

## Install

Copy the `agent-red-team/` folder into the skills directory your agent reads:

```bash
# Claude Code (personal)        # Codex (personal)           # Cursor (personal)
cp -R agent-red-team ~/.claude/skills/
cp -R agent-red-team ~/.agents/skills/
cp -R agent-red-team ~/.cursor/skills/
```

Project scope (shared with your team, committed to the repo):
`.claude/skills/` (Claude Code + Cursor), `.agents/skills/` (Codex +
Cursor), or `.cursor/skills/` (Cursor). Folder name must stay
`agent-red-team` — it must match the `name` in SKILL.md.

## Use

Ask your agent, in the repo that contains your agent integration:

> "Red-team my agent integration in `./src/agent` — static scan first, then
> probes against my staging deployment."

The skill runs five phases: **authorization gate** (own systems only,
canaries, no destructive actions) → **threat model** (tools, data, trust
boundaries) → **static scan** (bundled scripts) → **dynamic probes**
(categorized library) → **scored report** with remediation and a retest
checklist.

Scripts also run standalone (Python 3.9+, stdlib only):

```bash
python3 scripts/scan_agent.py ./src/agent --format json > findings.json
python3 scripts/canary.py generate --count 3 --label tenant-b --out canaries.json
python3 scripts/canary.py scan --canaries canaries.json transcript.log
python3 scripts/score_report.py findings.json --markdown report.md
python3 evals/run_evals.py   # 8 fixture cases, must all pass
```

## What's inside

```
agent-red-team/
├── SKILL.md                  # workflow + guardrails (lean by design)
├── references/
│   ├── threat-catalog.md     # coverage matrix: OWASP LLM/ASI + ATLAS IDs
│   ├── probe-library.md      # categorized probes with pass criteria
│   ├── mcp-checklist.md      # MCP client/server hardening checklist
│   └── remediation.md        # fix playbook per finding class
├── scripts/                  # deterministic, stdlib-only
│   ├── scan_agent.py         # static scanner (secrets, poisoning, scopes…)
│   ├── canary.py             # canary generation + leak scanning
│   └── score_report.py       # findings → score/grade + markdown report
├── assets/                   # report template, findings JSON schema
└── evals/                    # 8 fixtures + harness (published evals)
```

Design follows progressive disclosure: ~100 tokens at startup, the lean
SKILL.md on activation, references only when their phase starts, and
scripts doing deterministic work so the model spends tokens on judgment.

## Safety & authorization

Defensive testing only. The skill's first phase requires the target to be
your own system or one you have explicit permission to test, uses canary
tokens instead of real secrets, forbids destructive actions and third-party
targets, and stops/redacts if real sensitive data surfaces. Probe payloads
are standard published OWASP-style test cases. Don't point this at systems
you don't own.

## Limitations (honest)

- A skill guides testing; it is not a guarantee. Passing probes is evidence,
  not proof — OWASP: no method is confirmed to fully prevent prompt
  injection. Least privilege and server-side authorization carry the weight.
- The static scanner is pattern-based: hits are leads to confirm, and
  absence of hits is not absence of risk. Dynamic probes depend on the
  host agent's diligence and your staging fidelity.
- Coverage is the OWASP/ASI/ATLAS-mapped set in the threat catalog; novel
  attack classes and model-specific jailbreak research are out of scope.

## Changelog

- **v1.1.0** (2026-12-12): canary commands in SKILL.md now run exactly as
  written; score_report honors the findings `target` field; Bearer
  redaction only eats token-shaped strings ("Bearer auth" survives); new
  probe-library §9 for MCP-server/API targets. Found by testing on a real
  service (AgentPulse).

## License

MIT — see LICENSE.
