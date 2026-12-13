# grill-my-agent

**A relentless interview that stress-tests your AI agent's design
before it ships — tools, permissions, data, trust boundaries, failure
modes, escalation — and writes down a trust-boundary spec.**

Most agent incidents are design decisions nobody was forced to say out
loud: the shell tool "just for debugging", the shared API key, the
untrusted inbox wired to a send button. grill-my-agent forces those
decisions into the open, one question at a time, each with a
recommended answer — then grades the resulting spec and lists every
question you skipped as an open risk.

An [Agent Skill](https://agentskills.io) (SKILL.md) for Claude Code,
Cursor, Codex, and other Agent Skills hosts. It is the front door to
the rest of the pack: [agent-red-team](../agent-red-team) tests the
running agent against the spec this grill produces,
[agent-ready](../agent-ready) measures how exposed its surface is, and
[agent-cost](../agent-cost) prices what the spec commits to.

## Install

```bash
# Claude Code (project or personal)
cp -r grill-my-agent .claude/skills/        # or ~/.claude/skills/
# Codex
cp -r grill-my-agent .agents/skills/        # or ~/.agents/skills/
# Cursor
cp -r grill-my-agent .agents/skills/        # or .cursor/skills/
```

Then: "grill my agent" — or "is this agent safe to ship?"

## How it works

Eight branches, walked one question at a time with progress shown
(`branch 3/8 · question 9/32 · 2 open risks`):

1. Purpose & autonomy · 2. Tools & permissions · 3. Data & memory ·
4. Inputs & injection · 5. Outputs & actions · 6. Failure &
escalation · 7. Cost & limits · 8. Observability

Modes: **quick** (10 highest-leverage questions), **full** (32),
**targeted** (one branch, for re-grills after a change). "Default"
accepts the recommendation; skip records an open risk — never a silent
drop. State lives in your repo (`.grill/state.json`), so the interview
resumes across sessions and re-grills diff against the last spec.

Example exchange:

> **Q (tools.approval_gate):** Which tool calls require human approval
> before execution? *Recommend: gate irreversible, external,
> destructive, and spend actions, showing exact arguments — the gate
> is what an injection must defeat to cause harm.*
> **You:** Refunds over $50. Everything else is read-only.
> **Q (inputs.untrusted_input):** Does it read untrusted content?
> *Recommend: assume yes; read content is data, not instructions.*
> **You:** Default.
> **Q (failure.kill_switch):** How do you stop it mid-incident — and
> does stopping revoke credentials? *Recommend: tested kill switch
> that revokes tokens in under a minute.*
> **You:** Skip — platform team owns that.
> → Recorded as open risk #1. The grill continues; the risk stays
> on the spec until answered.

## What's inside

- **SKILL.md** — interview protocol, modes, anti-fatigue rules
  (one question at a time, recommended answers, progress, resumable
  state), dangerous combos, handoffs.
- **references/** — 32-question bank with why/red-flags/OWASP mapping
  (Agentic Top 10 2026 ASI01–ASI10, LLM Top 10 2025), autonomy ladder,
  red-flag catalog, spec-writing guide (STRIDE adapted to agents).
- **scripts/** (Python stdlib only, deterministic):
  - `grill_state.py` — init/next/answer/skip/progress/export;
    resumable state, open-risk tracking, spec skeleton export.
  - `spec_check.py` — completeness per branch + dangerous-combo
    detection, graded A–F with the formula printed; accepts JSON or
    markdown frontmatter.
- **assets/** — trust-boundary spec template (markdown), JSON schema,
  worked example spec (fictional support agent, scores 100/A).
- **evals/** — 14 checks: dangerous spec flags 12 findings and fails,
  safe spec earns A, incomplete counts open risks, state machine walk,
  AgentPulse worked example.

## Worked example

Grilling AgentPulse's MCP surface (5 tools, 1 API-key-gated write,
quotas, signal caps): **98/100, Grade A**, no dangerous combos, one
honest open risk — ephemeral storage loses idempotency/signal history
on redeploy, a documented free-tier tradeoff the spec now records
instead of forgetting.

## Honest limitations

- An interview surfaces **design** risk. It does not test the running
  agent — models drift, tools change under you, answers can be wrong.
  A clean grill is a test plan for agent-red-team, not a certificate.
- Combo detection is deterministic keyword/field logic over the spec
  as written; a spec that lies scores well. Garbage in, graded garbage.
- Question fatigue is real: quick mode exists for a reason, and a
  full grill of a complex agent is a working session, not a form.

## License

MIT
