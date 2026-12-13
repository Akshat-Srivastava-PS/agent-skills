---
name: grill-my-agent
description: Relentless design interview that stress-tests an AI agent before it ships. Use when planning, reviewing, or hardening an agent, MCP integration, copilot, or autonomous workflow — "grill my agent", "is this agent safe to ship", "what could go wrong", "threat-model this agent", "review these tools/permissions". Walks eight branches (purpose and autonomy, tools and permissions, data and memory, inputs and injection, outputs and actions, failure and escalation, cost and limits, observability), one question at a time with a recommended answer, and records a resumable trust-boundary spec with open risks. Hands off to agent-red-team to test the running agent, agent-ready to measure exposure, and agent-cost to measure spend. Interview surfaces design risk; it does not prove runtime safety.
license: MIT
compatibility: Requires Python 3.9+ (stdlib only) for bundled state/spec checker scripts. Works in Claude Code, Cursor, Codex, and other Agent Skills hosts.
metadata:
  version: "1.0.0"
  author: "Akshat Srivastava"
---

# Grill My Agent

Most agent incidents are design decisions nobody was forced to say out
loud: the shell tool "just for debugging", the shared API key, the
untrusted inbox wired straight to a send button. This skill forces those
decisions into the open, one question at a time, and writes down the
answers as a trust-boundary spec other skills can test and measure.

## Guardrails

1. **Facts are your job; decisions are the human's.** Read the repo,
   configs, tool list, and docs first. Never ask what the code already
   answers — cite it and ask only whether it is intended.
2. **One question at a time.** Every question carries a recommended
   answer and a one-line why. "Default" accepts the recommendation.
   Batched question dumps cause fatigue and shallow answers.
3. **Skips are open risks, never silent drops.** A skipped or unknown
   answer is recorded in the spec's open-risks list with the branch it
   belongs to. The interview may end; the risk may not disappear.
4. **No building during the grill.** The output is a spec and a risk
   list. Fixes, tests, and measurements are handoffs (below), each
   needing its own go-ahead.
5. **Secrets never enter the spec.** Record credential *models* (scope,
   lifetime, storage), never credential values. If the human pastes one,
   redact it in the state file and flag rotation.

## Modes (pick one, state the cost up front)

- **Quick grill — 10 questions.** Highest-leverage question per branch
  plus the two combo-breakers (approval gate, kill switch). For a
  sanity check before a demo or a first deploy.
- **Full grill — 32 questions, 8 branches.** For anything touching
  production data, money, external comms, or code execution.
- **Targeted grill — one branch.** When one area changed (new tool, new
  data source, autonomy bump) and the rest of the spec already exists.

Always show progress: `branch 3/8 · question 9/32 · 2 open risks`.
Offer a pause at every branch boundary; state is resumable.

## The eight branches

1. **Purpose & autonomy** — what it is for, who it serves, explicit
   non-goals, and where it sits on the autonomy ladder (suggest →
   approve → act-with-limits → autonomous). Autonomy is a budget:
   every rung up must be bought with controls in later branches.
2. **Tools & permissions** — every tool, its access class
   (read/write/destructive/admin/code-exec), scopes, credential model,
   and which calls need a human approval gate. Least privilege per
   tool, per task; no inherited human credentials.
3. **Data & memory** — data classes touched, tenant isolation, what
   persists in memory, retention/deletion, and whether secrets can
   ever land in context or memory (they must not).
4. **Inputs & injection surface** — every input source and its trust
   level. Anything the agent reads (web, email, tickets, tool output,
   other agents) is data, not instructions. This branch is where
   goal hijack lives.
5. **Outputs & actions** — what leaves the agent: messages sent,
   records changed, code run, money moved. Irreversible actions,
   output validation, and downstream sinks (HTML/SQL/shell) get named.
6. **Failure & escalation** — what happens when it is wrong, stuck, or
   compromised: fallback behavior, human escalation path, kill switch
   that revokes credentials (not just a stop button in the UI).
7. **Cost & limits** — spend caps, rate limits, loop/step limits,
   paid-API exposure. Unbounded consumption is a denial-of-wallet.
8. **Observability** — action logging, audit trail a human can replay,
   alerting on anomalous tool use, and a review cadence for the spec.

Question bank with why-it-matters, red-flag answers, and OWASP mapping
per question: `references/question-bank.md`. Load one branch at a time.

## Protocol

```bash
python3 scripts/grill_state.py init .grill/state.json --agent "support-agent" --mode full
python3 scripts/grill_state.py next .grill/state.json        # next question + recommendation
python3 scripts/grill_state.py answer .grill/state.json tools.approval_gate "Refunds > $50 need human approval"
python3 scripts/grill_state.py answer .grill/state.json cost.spend_cap --default
python3 scripts/grill_state.py skip .grill/state.json data.retention --reason "legal review pending"
python3 scripts/grill_state.py progress .grill/state.json
python3 scripts/grill_state.py export .grill/state.json --out trust-boundary-spec.json
python3 scripts/spec_check.py trust-boundary-spec.json
```

State lives in the user's repo (`.grill/state.json`) so the interview
survives compaction, sessions, and handoffs, and re-grills diff against
the last spec. Spec format: `assets/trust-boundary-spec.template.md`
(human) and `assets/trust-boundary-spec.schema.json` (machine);
`spec_check.py` accepts either JSON or markdown with frontmatter.

## Dangerous combos (call them out the moment they form)

The checker flags these deterministically; the interviewer should not
wait for the checker:

- Autonomous + write/destructive/code-exec tools + untrusted input +
  no approval gate → an injection becomes an incident.
- Secrets reachable by memory/context → one leak prompt from disclosure.
- Paid APIs + no spend cap + retry/loop freedom → denial-of-wallet.
- Shared/inherited human credentials → confused deputy; audit trail
  that cannot attribute actions to the agent.
- Cross-tenant data + shared memory/RAG → one tenant reads another.
- No kill switch + external comms → a rogue loop with a megaphone.

Catalog with fixes: `references/red-flag-catalog.md`. Autonomy ladder
and what each rung must buy: `references/autonomy-ladder.md`.
Spec-writing guide: `references/spec-guide.md`.

## End of grill — spec, risks, handoffs

Deliver three things, in this order:

1. **Trust-boundary spec** (exported, checked, grade stated with the
   formula — completeness 60 + safety 40 minus combo penalties).
2. **Open-risks list** — every skip/unknown, each with the branch and
   the question it came from. An A with open critical risks is a lie;
   the checker caps the grade accordingly.
3. **Handoff commands** — exact next steps, not vibes:
   - `agent-red-team`: probe the running agent against this spec
     (injection, tool misuse, canary leakage) — the spec says what
     *should* hold; red-team tries to break it.
   - `agent-ready`: if the agent exposes a site/API/MCP surface,
     measure how usable and how exposed it is.
   - `agent-cost`: price the tool catalog and session shape this
     spec commits to, before the bill does.

## Honest limits

An interview surfaces *design* risk. It cannot prove the running agent
behaves — models drift, tools change under you (rug pulls), and a spec
is only as true as the answers. Treat a clean grill as a test plan,
not a certificate: red-team the runtime, re-grill on every material
change (new tool, new data, autonomy bump), and keep the spec in the
repo where diffs make drift visible.
